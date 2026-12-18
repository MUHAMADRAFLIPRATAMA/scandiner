# ScanDine

MVP website + API + SQLite database. UI follows Kafe Kopi 7 design: warm cafe palette, owner dashboard, menu, order list, kitchen display, multi-tenant cafe list.

## Run Docker
```bash
docker compose up -d --build
```
Open http://localhost:8000
Health: http://localhost:8000/api/health

## API
- GET `/api/menu`, `/api/categories`, `/api/cafes`, `/api/orders`, `/api/stats`
- POST `/api/orders` JSON `{ "table_no":"7", "items":[{"price":18000,"qty":1}] }`
- POST `/api/menu` JSON `{ "name":"Es Teh", "price":5000, "category_id":1 }`

Payment QRIS, real auth/roles, webhook gateway, RLS, image upload, and production secrets remain next phase. Current order POST marks payment `paid` as local MVP seed; do not use for live payment.
