import json, os, sqlite3, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
DB=os.environ.get('DB_PATH','/data/scandiner.db'); STATIC=Path(__file__).parent/'static'

def db():
    Path(DB).parent.mkdir(parents=True,exist_ok=True); c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
    c.executescript('''CREATE TABLE IF NOT EXISTS cafes(id INTEGER PRIMARY KEY,name TEXT NOT NULL,city TEXT,address TEXT,plan TEXT DEFAULT 'Basic',status TEXT DEFAULT 'Aktif');
    CREATE TABLE IF NOT EXISTS categories(id INTEGER PRIMARY KEY,name TEXT NOT NULL,sort_order INTEGER DEFAULT 0,is_visible INTEGER DEFAULT 1);
    CREATE TABLE IF NOT EXISTS menu_items(id INTEGER PRIMARY KEY,name TEXT NOT NULL,description TEXT,category_id INTEGER,price INTEGER NOT NULL,is_available INTEGER DEFAULT 1); 
    CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY,order_no TEXT UNIQUE,table_no TEXT,total INTEGER,status TEXT,payment_status TEXT DEFAULT 'pending',payment_method TEXT DEFAULT 'qris',idempotency_key TEXT UNIQUE,items_json TEXT DEFAULT '[]',created_at TEXT DEFAULT CURRENT_TIMESTAMP);''')
    if c.execute('select count(*) n from cafes').fetchone()['n']==0: c.execute("insert into cafes(name,city,address,plan) values ('Kafe Kopi 7','Yogyakarta','Jl. Kaliurang KM 5','Pro'),('Warung Senja','Sleman','Jl. Gejayan','Basic')")
    if c.execute('select count(*) n from categories').fetchone()['n']==0:
        c.executemany('insert into categories(name,sort_order) values (?,?)',[('Kopi',1),('Makanan',2),('Snack',3)])
        c.executemany('insert into menu_items(name,description,category_id,price) values (?,?,?,?)',[('Kopi Susu Gula Aren','Espresso, susu, gula aren',1,18000),('Nasi Goreng Kampung','Nasi goreng dengan telur',2,22000),('Pisang Keju','Pisang goreng, keju, susu',3,16000)])
    for col,typ in [('payment_method',"TEXT DEFAULT 'qris'"),('idempotency_key','TEXT'),('items_json',"TEXT DEFAULT '[]'")]:
        try: c.execute(f'ALTER TABLE orders ADD COLUMN {col} {typ}')
        except sqlite3.OperationalError: pass
    c.commit(); return c

def rows(c,q,args=()): return [dict(x) for x in c.execute(q,args).fetchall()]
class H(BaseHTTPRequestHandler):
    def send(self,code,data,typ='application/json'):
        b=data if isinstance(data,bytes) else (json.dumps(data,ensure_ascii=False).encode() if typ=='application/json' else data.encode())
        self.send_response(code); self.send_header('Content-Type',typ); self.send_header('Content-Length',str(len(b))); self.send_header('Access-Control-Allow-Origin','*'); self.end_headers(); self.wfile.write(b)
    def do_OPTIONS(self): self.send(204,b'')
    def do_GET(self):
        p=urllib.parse.urlparse(self.path).path; c=db()
        if p=='/api/health': return self.send(200,{'ok':True,'service':'scandiner-api'})
        if p=='/api/menu': return self.send(200,rows(c,'select m.*, coalesce(c.name,\'Umum\') category from menu_items m left join categories c on c.id=m.category_id where m.is_available=1 order by m.id'))
        if p=='/api/categories': return self.send(200,rows(c,'select * from categories where is_visible=1 order by sort_order'))
        if p=='/api/cafes': return self.send(200,rows(c,'select * from cafes order by id'))
        if p=='/api/orders': return self.send(200,rows(c,'select * from orders order by id desc'))
        if p=='/api/stats':
            return self.send(200,{'orders':c.execute("select count(*) n from orders where payment_status='paid'").fetchone()['n'],'revenue':c.execute("select coalesce(sum(total),0) n from orders where payment_status='paid'").fetchone()['n'],'cafes':c.execute('select count(*) n from cafes').fetchone()['n'],'active':c.execute("select count(*) n from orders where status in ('baru','diproses','siap')").fetchone()['n']})
        if p.startswith('/api/') : return self.send(404,{'error':'Route not found'})
        f=STATIC/'index.html'; return self.send(200,f.read_bytes(),'text/html; charset=utf-8')
    def do_POST(self):
        p=urllib.parse.urlparse(self.path).path; c=db(); n=int(self.headers.get('Content-Length',0)); data=json.loads(self.rfile.read(n) or '{}')
        if p=='/api/orders':
            items=data.get('items',[]); key=data.get('idempotency_key')
            if key:
                old=c.execute('select * from orders where idempotency_key=?',(key,)).fetchone()
                if old: return self.send(200,dict(old))
            if not items or len(items)>50: return self.send(400,{'error':'Item pesanan tidak valid'})
            total=sum(int(x.get('price',0))*int(x.get('qty',1)) for x in items)
            if total<=0: return self.send(400,{'error':'Total pesanan tidak valid'})
            no='SD-'+str(c.execute('select coalesce(max(id),0)+1 n from orders').fetchone()['n']).zfill(4)
            payment=data.get('payment_method','qris'); paid='paid' if payment=='cash' else 'pending'
            cur=c.execute("insert into orders(order_no,table_no,total,status,payment_status,payment_method,idempotency_key,items_json) values (?,?,?,?,?,?,?,?)",(no,str(data.get('table_no','7'))[:20],total,'baru',paid,payment,key,json.dumps(items,ensure_ascii=False)))
            c.commit(); return self.send(201,{'id':cur.lastrowid,'order_no':no,'total':total,'status':'baru','payment_status':paid,'payment_method':payment})
        if p=='/api/menu':
            cur=c.execute('insert into menu_items(name,description,category_id,price) values (?,?,?,?)',(data['name'],data.get('description',''),data.get('category_id'),data['price'])); c.commit(); return self.send(201,{'id':cur.lastrowid})
        if p=='/api/cafes':
            name=str(data.get('name','')).strip()
            if not name: return self.send(400,{'error':'Nama kafe wajib diisi'})
            cur=c.execute('insert into cafes(name,city,address,plan) values (?,?,?,?)',(name,data.get('city',''),data.get('address',''),data.get('plan','Basic'))); c.commit()
            return self.send(201,{'id':cur.lastrowid,'name':name,'city':data.get('city',''),'address':data.get('address',''),'plan':data.get('plan','Basic'),'status':'Aktif'})
        return self.send(404,{'error':'Route not found'})
    def do_PUT(self):
        p=urllib.parse.urlparse(self.path).path; c=db(); data=json.loads(self.rfile.read(int(self.headers.get('Content-Length',0))) or '{}'); parts=p.split('/')
        if len(parts)==4 and parts[2]=='menu':
            c.execute('update menu_items set name=?,description=?,category_id=?,price=?,is_available=? where id=?',(data['name'],data.get('description',''),data.get('category_id'),data['price'],data.get('is_available',1),parts[3])); c.commit(); return self.send(200,{'ok':True})
        if len(parts)==4 and parts[2]=='orders':
            c.execute('update orders set status=? where id=?',(data['status'],parts[3])); c.commit(); return self.send(200,{'ok':True})
        return self.send(404,{'error':'Route not found'})
    def do_DELETE(self):
        p=self.path.split('/'); c=db()
        if len(p)==4 and p[2]=='menu': c.execute('delete from menu_items where id=?',(p[3],)); c.commit(); return self.send(200,{'ok':True})
        return self.send(404,{'error':'Route not found'})
    def log_message(self,*a): pass
if __name__=='__main__': db().close(); ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT','8000'))),H).serve_forever()
