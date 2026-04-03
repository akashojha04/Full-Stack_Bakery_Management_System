from flask import Flask, jsonify, request, render_template, g, session
import sqlite3
import os
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, 'bakery.db')

app = Flask(__name__, static_folder='static', template_folder='templates')
app.secret_key = os.environ.get('SECRET_KEY', 'super-secret-key')


def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db


@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()


def init_db():
    with app.app_context():
        db = get_db()
        cur = db.cursor()
        cur.executescript("""
            CREATE TABLE IF NOT EXISTS menu_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT,
                price REAL NOT NULL,
                image TEXT,
                available INTEGER NOT NULL DEFAULT 1
            );

            CREATE INDEX IF NOT EXISTS idx_menu_category ON menu_items(category);
            CREATE INDEX IF NOT EXISTS idx_menu_name ON menu_items(name);

            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                menu_item_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                rating INTEGER NOT NULL CHECK(rating>=1 AND rating<=5),
                comment TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY(menu_item_id) REFERENCES menu_items(id),
                FOREIGN KEY(user_id) REFERENCES users(id)
            );

            CREATE INDEX IF NOT EXISTS idx_reviews_menu ON reviews(menu_item_id);
            CREATE INDEX IF NOT EXISTS idx_reviews_user ON reviews(user_id);

            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                customer_name TEXT,
                customer_phone TEXT,
                customer_address TEXT,
                total REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'Placed',
                created_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                menu_item_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL,
                unit_price REAL NOT NULL,
                FOREIGN KEY(order_id) REFERENCES orders(id),
                FOREIGN KEY(menu_item_id) REFERENCES menu_items(id)
            );
        """)
        db.commit()

        # Ensure orders table has user_id for authenticated ordering history
        cur.execute("PRAGMA table_info(orders)")
        if 'user_id' not in [row['name'] for row in cur.fetchall()]:
            cur.execute('ALTER TABLE orders ADD COLUMN user_id INTEGER')
            db.commit()

        seed_data(db)


def seed_data(db):
    cur = db.cursor()
    cur.execute('SELECT COUNT(1) as cnt FROM menu_items')
    exists = cur.fetchone()['cnt']
    if exists:
        return

    samples = [
        ('Chocolate Cake', 'Cakes', 'Rich chocolate layer cake', 25.00, 'https://images.unsplash.com/photo-1578985545062-69928b1d9587?auto=format&fit=crop&w=800&q=80', 1),
        ('Strawberry Tart', 'Pastries', 'Fresh strawberries on crème pâtissière', 8.50, 'https://images.unsplash.com/photo-1565958011703-44f9829ba187?auto=format&fit=crop&w=800&q=80', 1),
        ('Croissant', 'Pastries', 'Buttery and flaky', 3.75, 'https://images.unsplash.com/photo-1478145046317-39f10e56b5e9?auto=format&fit=crop&w=800&q=80', 1),
        ('Margherita Pizza', 'Meals', 'Classic tomato, mozzarella and basil', 12.00, 'https://images.unsplash.com/photo-1601924638867-3ed5974de3d4?auto=format&fit=crop&w=800&q=80', 1),
        ('Grilled Chicken Salad', 'Meals', 'Healthy salad with grilled chicken', 11.50, 'https://images.unsplash.com/photo-1555939594-58d7cb561ad1?auto=format&fit=crop&w=800&q=80', 1),
        ('Latte', 'Beverages', 'Smooth espresso milk drink', 4.25, 'https://images.unsplash.com/photo-1511920170033-f8396924c348?auto=format&fit=crop&w=800&q=80', 1),
        ('Iced Tea', 'Beverages', 'Fresh brewed iced tea', 3.00, 'https://images.unsplash.com/photo-1505577058444-a3dab1c8b9cb?auto=format&fit=crop&w=800&q=80', 1),
        ('Vanilla Cheesecake', 'Cakes', 'Creamy vanilla cheesecake with berry glaze', 19.00, 'https://images.unsplash.com/photo-1589987603823-0d48aeaa4c30?auto=format&fit=crop&w=800&q=80', 1)
    ]
    cur.executemany(
        'INSERT INTO menu_items (name, category, description, price, image, available) VALUES (?,?,?,?,?,?)',
        samples
    )
    db.commit()


@app.route('/')
def home():
    return render_template('index.html')


@app.route('/admin')
def admin_dashboard():
    return render_template('admin.html')


@app.route('/login')
def login_page():
    return render_template('login.html')


@app.route('/register')
def register_page():
    return render_template('register.html')


@app.route('/contact')
def contact_page():
    return render_template('contact.html')


@app.route('/api/menu')
def get_menu():
    category = request.args.get('category')
    q = request.args.get('q')
    page = int(request.args.get('page', 1))
    per_page = min(max(int(request.args.get('per_page', 6)), 3), 50)

    sql = 'SELECT * FROM menu_items WHERE available = 1'
    params = []

    if category:
        sql += ' AND category = ?'
        params.append(category)
    if q:
        sql += ' AND (LOWER(name) LIKE ? OR LOWER(description) LIKE ?)'
        term = f'%{q.lower()}%'
        params.extend([term, term])

    min_price = request.args.get('min_price')
    max_price = request.args.get('max_price')
    min_rating = request.args.get('min_rating')

    if min_price:
        try:
            mp = float(min_price)
            sql += ' AND price >= ?'
            params.append(mp)
        except ValueError:
            pass

    if max_price:
        try:
            mp = float(max_price)
            sql += ' AND price <= ?'
            params.append(mp)
        except ValueError:
            pass

    sort = request.args.get('sort', '').strip().lower()
    if sort == 'price-asc':
        order_sql = 'price ASC'
    elif sort == 'price-desc':
        order_sql = 'price DESC'
    elif sort == 'name':
        order_sql = 'name ASC'
    else:
        order_sql = 'category ASC, name ASC'

    offset = (page - 1) * per_page
    sql += f' ORDER BY {order_sql} LIMIT ? OFFSET ?'
    params.extend([per_page, offset])

    db = get_db()
    cur = db.execute(sql, params)
    items = [dict(row) for row in cur.fetchall()]

    # if no items exist (corrupted/empty DB), seed defaults and re-query once
    if len(items) == 0:
        seed_data(db)
        cur = db.execute(sql, params)
        items = [dict(row) for row in cur.fetchall()]

    # attach review summary and force specific local images
    item_image_overrides = {
        'Chocolate Cake': 'https://images.unsplash.com/photo-1578985545062-69928b1d9587?auto=format&fit=crop&w=800&q=80',
        'Strawberry Tart': 'https://images.unsplash.com/photo-1565958011703-44f9829ba187?auto=format&fit=crop&w=800&q=80',
        'Croissant': 'https://images.unsplash.com/photo-1578985545062-69928b1d9587?auto=format&fit=crop&w=800&q=80',
        'Margherita Pizza': 'https://images.unsplash.com/photo-1601924638867-3ed5974de3d4?auto=format&fit=crop&w=800&q=80',
        'Grilled Chicken Salad': 'https://images.unsplash.com/photo-1555939594-58d7cb561ad1?auto=format&fit=crop&w=800&q=80',
        'Latte': 'https://images.unsplash.com/photo-1511920170033-f8396924c348?auto=format&fit=crop&w=800&q=80',
        'Iced Tea': 'https://images.unsplash.com/photo-1505577058444-a3dab1c8b9cb?auto=format&fit=crop&w=800&q=80'
    }

    category_map = {
        'Cakes': 'https://images.unsplash.com/photo-1542831371-d531d36971e6?auto=format&fit=crop&w=800&q=80',
        'Pastries': 'https://images.unsplash.com/photo-1519682337058-a94d519337bc?auto=format&fit=crop&w=800&q=80',
        'Meals': 'https://images.unsplash.com/photo-1543353071-087092ec3932?auto=format&fit=crop&w=800&q=80',
        'Beverages': 'https://images.unsplash.com/photo-1509042239860-f550ce710b93?auto=format&fit=crop&w=800&q=80'
    }

    for item in items:
        stats = db.execute('SELECT COUNT(1) AS count, AVG(rating) AS avg_rating FROM reviews WHERE menu_item_id = ?', (item['id'],)).fetchone()
        item['review_count'] = stats['count'] or 0
        item['average_rating'] = round(stats['avg_rating'] or 0, 1)

    for item in items:
        name = (item.get('name') or '').strip()
        image = (item.get('image') or '').strip()
        if name in item_image_overrides:
            item['image'] = item_image_overrides[name]
        elif not image or 'placeholder.com' in image:
            item['image'] = category_map.get(item.get('category'), '/static/images/fallback.svg')

    if min_rating:
        try:
            min_rating_value = float(min_rating)
            items = [item for item in items if item.get('average_rating', 0) >= min_rating_value]
        except ValueError:
            pass

    # If frontend receives zero items with no active filter, return all available items to avoid empty menu.
    if (not items) and not (category or q or min_price or max_price or min_rating):
        fallback_cur = db.execute('SELECT * FROM menu_items WHERE available = 1 ORDER BY category, name')
        items = [dict(row) for row in fallback_cur.fetchall()]

        for item in items:
            stats = db.execute('SELECT COUNT(1) AS count, AVG(rating) AS avg_rating FROM reviews WHERE menu_item_id = ?', (item['id'],)).fetchone()
            item['review_count'] = stats['count'] or 0
            item['average_rating'] = round(stats['avg_rating'] or 0, 1)

            name = (item.get('name') or '').strip()
            image = (item.get('image') or '').strip()
            if name in item_image_overrides:
                item['image'] = item_image_overrides[name]
            elif not image or 'placeholder.com' in image:
                item['image'] = category_map.get(item.get('category'), '/static/images/fallback.svg')

    all_categories = [r['category'] for r in db.execute('SELECT DISTINCT category FROM menu_items WHERE available = 1 ORDER BY category').fetchall()]
    return jsonify({'items': items, 'categories': all_categories})


@app.route('/api/reviews', methods=['GET'])
def get_reviews():
    menu_item_id = request.args.get('menu_item_id')
    if not menu_item_id:
        return jsonify({'error': 'menu_item_id is required'}), 400

    db = get_db()
    cur = db.execute('''
        SELECT r.id, r.rating, r.comment, r.created_at, u.username
        FROM reviews r
        JOIN users u ON u.id = r.user_id
        WHERE r.menu_item_id = ?
        ORDER BY r.created_at DESC
    ''', (menu_item_id,))
    reviews = [dict(row) for row in cur.fetchall()]
    return jsonify({'reviews': reviews})


@app.route('/api/reviews', methods=['POST'])
def post_review():
    if 'user_id' not in session:
        return jsonify({'error': 'authentication required'}), 401

    data = request.json or {}
    menu_item_id = data.get('menu_item_id')
    rating = int(data.get('rating', 0))
    comment = data.get('comment', '').strip()

    if not menu_item_id or rating < 1 or rating > 5:
        return jsonify({'error': 'menu_item_id and rating 1-5 required'}), 400

    db = get_db()
    db.execute('INSERT INTO reviews (menu_item_id, user_id, rating, comment, created_at) VALUES (?,?,?,?,?)',
               (menu_item_id, session['user_id'], rating, comment, datetime.utcnow().isoformat()))
    db.commit()
    return jsonify({'success': True})


@app.route('/api/auth/signup', methods=['POST'])
def signup():
    data = request.json or {}
    username = (data.get('username') or '').strip()
    password = (data.get('password') or '').strip()
    if len(username) < 3 or len(password) < 4:
        return jsonify({'error': 'username/password too short'}), 400

    db = get_db()
    cur = db.cursor()
    try:
        cur.execute('INSERT INTO users (username, password_hash, created_at) VALUES (?,?,?)',
                    (username, generate_password_hash(password), datetime.utcnow().isoformat()))
        db.commit()
    except sqlite3.IntegrityError:
        return jsonify({'error': 'username already exists'}), 400

    session['user_id'] = cur.lastrowid
    session['username'] = username
    return jsonify({'success': True, 'username': username})


@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.json or {}
    username = (data.get('username') or '').strip()
    password = (data.get('password') or '').strip()
    db = get_db()
    row = db.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
    if not row or not check_password_hash(row['password_hash'], password):
        return jsonify({'error': 'invalid credentials'}), 401

    session['user_id'] = row['id']
    session['username'] = row['username']
    return jsonify({'success': True, 'username': row['username']})


@app.route('/api/auth/logout', methods=['POST'])
def logout():
    session.pop('user_id', None)
    session.pop('username', None)
    return jsonify({'success': True})


@app.route('/api/auth/me', methods=['GET'])
def me():
    if 'user_id' not in session:
        return jsonify({'authenticated': False})
    return jsonify({'authenticated': True, 'username': session.get('username')})


@app.route('/api/order', methods=['POST'])
def create_order():
    data = request.json or {}
    customer_name = data.get('customer_name', 'Guest')
    customer_phone = data.get('customer_phone', '')
    customer_address = data.get('customer_address', '')
    cart = data.get('cart', [])

    if not cart:
        return jsonify({'error': 'Cart is empty'}), 400

    total = 0.0
    db = get_db()
    cur = db.cursor()

    for item in cart:
        total += float(item.get('price', 0)) * int(item.get('quantity', 0))

    created_at = datetime.utcnow().isoformat()
    cur.execute(
        'INSERT INTO orders (user_id, customer_name, customer_phone, customer_address, total, status, created_at) VALUES (?,?,?,?,?,?,?)',
        (session.get('user_id'), customer_name, customer_phone, customer_address, total, 'Placed', created_at)
    )
    order_id = cur.lastrowid

    for item in cart:
        cur.execute(
            'INSERT INTO order_items (order_id, menu_item_id, quantity, unit_price) VALUES (?,?,?,?)',
            (order_id, item['id'], item['quantity'], item['price'])
        )

    db.commit()

    return jsonify({'order_id': order_id, 'status': 'Placed', 'total': total})


@app.route('/api/orders')
def list_orders():
    if not session.get('user_id'):
        return jsonify({'error': 'Authentication required'}), 401

    db = get_db()
    user_id = session.get('user_id')

    # Regular users see only their own orders. Admin semantics can be added later with role field.
    cur = db.execute('SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC', (user_id,))

    orders = [dict(row) for row in cur.fetchall()]

    for order in orders:
        cur_items = db.execute('''
            SELECT oi.quantity, oi.unit_price, m.name
            FROM order_items oi
            JOIN menu_items m ON m.id = oi.menu_item_id
            WHERE oi.order_id = ?
        ''', (order['id'],))
        order['items'] = [dict(x) for x in cur_items.fetchall()]

    return jsonify({'orders': orders})


@app.route('/api/admin/items', methods=['GET'])
def admin_items():
    db = get_db()
    cur = db.execute('SELECT * FROM menu_items ORDER BY category, name')
    items = [dict(row) for row in cur.fetchall()]
    return jsonify({'items': items})


@app.route('/api/admin/item', methods=['POST'])
def create_or_update_item():
    data = request.json or {}
    item_id = data.get('id')
    name = data.get('name')
    category = data.get('category')
    description = data.get('description', '')
    price = float(data.get('price', 0))
    image = data.get('image', '')
    available = 1 if data.get('available', True) else 0

    if not name or not category or price <= 0:
        return jsonify({'error': 'Missing required fields'}), 400

    db = get_db()
    cur = db.cursor()

    if item_id:
        cur.execute('''
            UPDATE menu_items
            SET name=?, category=?, description=?, price=?, image=?, available=?
            WHERE id=?
        ''', (name, category, description, price, image, available, item_id))
    else:
        cur.execute('''
            INSERT INTO menu_items (name, category, description, price, image, available)
            VALUES (?,?,?,?,?,?)
        ''', (name, category, description, price, image, available))
        item_id = cur.lastrowid

    db.commit()
    return jsonify({'success': True, 'id': item_id})


@app.route('/api/admin/item/<int:item_id>', methods=['DELETE'])
def delete_item(item_id):
    db = get_db()
    db.execute('DELETE FROM menu_items WHERE id = ?', (item_id,))
    db.commit()
    return jsonify({'success': True})


@app.route('/api/admin/orders', methods=['GET'])
def admin_orders():
    return list_orders()


@app.route('/api/admin/order/<int:order_id>', methods=['PATCH'])
def update_order_status(order_id):
    data = request.json or {}
    new_status = data.get('status')
    if not new_status:
        return jsonify({'error': 'status required'}), 400

    db = get_db()
    db.execute('UPDATE orders SET status = ? WHERE id = ?', (new_status, order_id))
    db.commit()
    return jsonify({'success': True, 'id': order_id, 'status': new_status})


if __name__ == '__main__':
    if not os.path.exists(DATABASE):
        init_db()
    else:
        # ensure schema exists and seed if needed
        init_db()

    app.run(host='0.0.0.0', port=5000, debug=False)