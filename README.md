# Full-Stack Bakery System

A modern bakery/restaurant ordering web app with responsive frontend + Flask backend + SQLite database.

## Features
- Menu browsing (cakes, pastries, meals, beverages)
- Add to cart + quantity updates
- Checkout flow and order placement
- Order history display
- Admin panel: manage items, view orders
- Search and filter by category
- Sorting and pagination for large menus
- User login/signup authentication
- Customer review system (per item ratings/comments)
- Offline-friendly cache and skeleton loading for weak connections
- Mobile-friendly UI

## Setup
1. Create virtual environment:
   - `python -m venv venv`
   - `venv\Scripts\activate` (Windows)
2. Install dependencies:
   - `pip install -r requirements.txt`
3. Run app:
   - `python app.py`
4. Open in browser:
   - `http://127.0.0.1:5000/`
   - Admin panel: `http://127.0.0.1:5000/admin`

## Notes
- Data is stored in `bakery.db`. The first run seeds sample items.
- Modify menu through admin panel in real-time.
- The server includes secure simple JSON APIs for future SPA / mobile integration.

## Endpoints (API)
- `GET /api/menu` - returns available items
- `POST /api/order` - create new order
- `GET /api/orders` - fetch orders
- `GET /api/admin/items` - get all menu items
- `POST /api/admin/item` - add/update item
- `DELETE /api/admin/item/<id>` - remove item
- `GET /api/admin/orders` - fetch all orders
