PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS cafes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  city TEXT,
  address TEXT,
  plan TEXT NOT NULL DEFAULT 'Basic',
  status TEXT NOT NULL DEFAULT 'Aktif',
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS categories (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL UNIQUE,
  sort_order INTEGER NOT NULL DEFAULT 0,
  is_visible INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS menu_items (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  cafe_id INTEGER REFERENCES cafes(id) ON DELETE CASCADE,
  name TEXT NOT NULL,
  description TEXT,
  category_id INTEGER REFERENCES categories(id) ON DELETE SET NULL,
  price INTEGER NOT NULL CHECK (price >= 0),
  is_available INTEGER NOT NULL DEFAULT 1,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS orders (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  cafe_id INTEGER REFERENCES cafes(id) ON DELETE SET NULL,
  order_no TEXT NOT NULL UNIQUE,
  table_no TEXT NOT NULL,
  total INTEGER NOT NULL CHECK (total >= 0),
  status TEXT NOT NULL DEFAULT 'baru' CHECK (status IN ('baru','diproses','siap','selesai','ditolak')),
  payment_status TEXT NOT NULL DEFAULT 'pending' CHECK (payment_status IN ('pending','paid','failed')),
  payment_method TEXT NOT NULL DEFAULT 'qris' CHECK (payment_method IN ('qris','cash')),
  idempotency_key TEXT UNIQUE,
  items_json TEXT NOT NULL DEFAULT '[]',
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_menu_cafe ON menu_items(cafe_id);
CREATE INDEX IF NOT EXISTS idx_orders_cafe_status ON orders(cafe_id,status);
CREATE INDEX IF NOT EXISTS idx_orders_created ON orders(created_at);

INSERT OR IGNORE INTO cafes(id,name,city,address,plan,status)
VALUES (1,'Kafe Kopi 7','Yogyakarta','Jl. Kaliurang KM 5','Pro','Aktif');

INSERT OR IGNORE INTO cafes(id,name,city,address,plan,status)
VALUES (2,'Warung Senja','Sleman','Jl. Gejayan','Basic','Aktif');

INSERT OR IGNORE INTO categories(id,name,sort_order) VALUES
  (1,'Kopi',1),
  (2,'Makanan',2),
  (3,'Snack',3);

INSERT OR IGNORE INTO menu_items(cafe_id,name,description,category_id,price,is_available)
VALUES
  (1,'Kopi Susu Gula Aren','Espresso, susu, gula aren',1,18000,1),
  (1,'Nasi Goreng Kampung','Nasi goreng dengan telur',2,22000,1),
  (1,'Pisang Keju','Pisang goreng, keju, susu',3,16000,1);
