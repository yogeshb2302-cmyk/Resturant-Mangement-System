from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
from datetime import datetime
from functools import wraps

app = Flask(__name__)
app.secret_key = 'yonik_kitchen_secret_key_2025'

DB_PATH = os.path.join(os.path.dirname(__file__), 'instance', 'yonik_kitchen.db')

# ─────────────────────────────────────────────
# DATABASE HELPERS
# ─────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()

    c.executescript('''
        CREATE TABLE IF NOT EXISTS customers (
            customer_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name          TEXT NOT NULL,
            email         TEXT UNIQUE NOT NULL,
            phone         TEXT,
            password      TEXT NOT NULL,
            created_at    TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS staff (
            staff_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL,
            email      TEXT UNIQUE NOT NULL,
            phone      TEXT,
            role       TEXT DEFAULT 'staff',
            password   TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS menu (
            menu_id    INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name  TEXT NOT NULL,
            category   TEXT NOT NULL,
            price      REAL NOT NULL,
            description TEXT,
            image_url  TEXT,
            status     TEXT DEFAULT 'Available'
        );

        CREATE TABLE IF NOT EXISTS orders (
            order_id      INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id   INTEGER NOT NULL,
            order_date    TEXT DEFAULT (datetime('now')),
            total_amount  REAL DEFAULT 0,
            status        TEXT DEFAULT 'Pending',
            payment_status TEXT DEFAULT 'Unpaid',
            table_number  TEXT,
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
        );

        CREATE TABLE IF NOT EXISTS order_items (
            order_item_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id      INTEGER NOT NULL,
            menu_id       INTEGER NOT NULL,
            quantity      INTEGER NOT NULL,
            unit_price    REAL NOT NULL,
            FOREIGN KEY (order_id)  REFERENCES orders(order_id),
            FOREIGN KEY (menu_id)   REFERENCES menu(menu_id)
        );
    ''')

    # Seed admin account
    admin_pw = generate_password_hash('admin123')
    c.execute("INSERT OR IGNORE INTO staff (name, email, phone, role, password) VALUES (?, ?, ?, ?, ?)",
              ('Admin', 'admin@yonikkitchen.com', '9999999999', 'admin', admin_pw))

    # Seed a default staff member
    staff_pw = generate_password_hash('staff123')
    c.execute("INSERT OR IGNORE INTO staff (name, email, phone, role, password) VALUES (?, ?, ?, ?, ?)",
              ('Ravi Kumar', 'staff@yonikkitchen.com', '9888888888', 'staff', staff_pw))

    # Seed menu items
    menu_items = [
        ('Masala Dosa',    'South Indian', 80,  'Crispy dosa with spiced potato filling',   '🫓'),
        ('Idli Sambar',    'South Indian', 60,  'Soft idlis served with sambar and chutney','🍚'),
        ('Vada',           'South Indian', 50,  'Crispy medu vada with chutney',            '🍩'),
        ('Uttapam',        'South Indian', 90,  'Thick rice pancake with toppings',         '🥞'),
        ('Pongal',         'South Indian', 70,  'Creamy rice-lentil dish with ghee',        '🍛'),
        ('Butter Chicken', 'North Indian', 220, 'Tender chicken in creamy tomato gravy',    '🍗'),
        ('Dal Makhani',    'North Indian', 160, 'Rich slow-cooked black lentils',           '🫘'),
        ('Paneer Tikka',   'Starters',    180, 'Grilled paneer with spices',               '🧀'),
        ('Gobi Manchurian','Starters',    150, 'Crispy cauliflower in Indo-Chinese sauce', '🥦'),
        ('Veg Fried Rice', 'Chinese',     140, 'Stir-fried rice with vegetables',          '🍳'),
        ('Mango Lassi',    'Beverages',    60,  'Chilled mango yoghurt drink',              '🥭'),
        ('Filter Coffee',  'Beverages',    40,  'Traditional South Indian filter coffee',   '☕'),
        ('Gulab Jamun',    'Desserts',     80,  'Soft milk dumplings in sugar syrup',       '🍮'),
        ('Ice Cream',      'Desserts',     90,  'Vanilla / Chocolate / Strawberry',         '🍨'),
    ]
    for item in menu_items:
        c.execute("INSERT OR IGNORE INTO menu (item_name, category, price, description, image_url) VALUES (?,?,?,?,?)", item)

    conn.commit()
    conn.close()

# ─────────────────────────────────────────────
# AUTH DECORATORS
# ─────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'customer_id' not in session:
            flash('Please login to continue.', 'warning')
            return redirect(url_for('customer_login'))
        return f(*args, **kwargs)
    return decorated

def staff_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'staff_id' not in session:
            flash('Staff login required.', 'warning')
            return redirect(url_for('staff_login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'staff_id' not in session or session.get('staff_role') != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('staff_login'))
        return f(*args, **kwargs)
    return decorated

# ─────────────────────────────────────────────
# PUBLIC ROUTES
# ─────────────────────────────────────────────

@app.route('/')
def index():
    db = get_db()
    featured = db.execute("SELECT * FROM menu WHERE status='Available' LIMIT 6").fetchall()
    categories = db.execute("SELECT DISTINCT category FROM menu WHERE status='Available'").fetchall()
    db.close()
    return render_template('index.html', featured=featured, categories=categories)

@app.route('/menu')
def menu_page():
    db = get_db()
    category = request.args.get('category', '')
    if category:
        items = db.execute("SELECT * FROM menu WHERE status='Available' AND category=?", (category,)).fetchall()
    else:
        items = db.execute("SELECT * FROM menu WHERE status='Available'").fetchall()
    categories = db.execute("SELECT DISTINCT category FROM menu WHERE status='Available'").fetchall()
    db.close()
    return render_template('menu.html', items=items, categories=categories, active_cat=category)

# ─────────────────────────────────────────────
# CUSTOMER AUTH
# ─────────────────────────────────────────────

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name  = request.form['name'].strip()
        email = request.form['email'].strip().lower()
        phone = request.form['phone'].strip()
        pw    = request.form['password']
        db = get_db()
        exists = db.execute("SELECT customer_id FROM customers WHERE email=?", (email,)).fetchone()
        if exists:
            flash('Email already registered. Please login.', 'danger')
            db.close()
            return redirect(url_for('register'))
        hashed = generate_password_hash(pw)
        db.execute("INSERT INTO customers (name, email, phone, password) VALUES (?,?,?,?)",
                   (name, email, phone, hashed))
        db.commit()
        db.close()
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('customer_login'))
    return render_template('register.html')

@app.route('/login', methods=['GET','POST'])
def customer_login():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        pw    = request.form['password']
        db = get_db()
        user = db.execute("SELECT * FROM customers WHERE email=?", (email,)).fetchone()
        db.close()
        if user and check_password_hash(user['password'], pw):
            session['customer_id']   = user['customer_id']
            session['customer_name'] = user['name']
            flash(f"Welcome back, {user['name']}!", 'success')
            return redirect(url_for('customer_dashboard'))
        flash('Invalid email or password.', 'danger')
    return render_template('customer_login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

# ─────────────────────────────────────────────
# CUSTOMER DASHBOARD & ORDERS
# ─────────────────────────────────────────────

@app.route('/dashboard')
@login_required
def customer_dashboard():
    db = get_db()
    orders = db.execute(
        "SELECT * FROM orders WHERE customer_id=? ORDER BY order_date DESC",
        (session['customer_id'],)
    ).fetchall()
    db.close()
    return render_template('customer_dashboard.html', orders=orders)

@app.route('/cart')
@login_required
def cart():
    cart_items = session.get('cart', {})
    db = get_db()
    items = []
    total = 0
    for menu_id, qty in cart_items.items():
        item = db.execute("SELECT * FROM menu WHERE menu_id=?", (menu_id,)).fetchone()
        if item:
            subtotal = item['price'] * qty
            total += subtotal
            items.append({'item': item, 'qty': qty, 'subtotal': subtotal})
    db.close()
    return render_template('cart.html', items=items, total=total)

@app.route('/cart/add/<int:menu_id>', methods=['POST'])
@login_required
def add_to_cart(menu_id):
    cart = session.get('cart', {})
    key = str(menu_id)
    cart[key] = cart.get(key, 0) + 1
    session['cart'] = cart
    flash('Item added to cart!', 'success')
    return redirect(request.referrer or url_for('menu_page'))

@app.route('/cart/remove/<int:menu_id>')
@login_required
def remove_from_cart(menu_id):
    cart = session.get('cart', {})
    cart.pop(str(menu_id), None)
    session['cart'] = cart
    return redirect(url_for('cart'))

@app.route('/cart/update', methods=['POST'])
@login_required
def update_cart():
    menu_id = str(request.form['menu_id'])
    qty = int(request.form['quantity'])
    cart = session.get('cart', {})
    if qty <= 0:
        cart.pop(menu_id, None)
    else:
        cart[menu_id] = qty
    session['cart'] = cart
    return redirect(url_for('cart'))

@app.route('/place_order', methods=['POST'])
@login_required
def place_order():
    cart = session.get('cart', {})
    if not cart:
        flash('Your cart is empty!', 'warning')
        return redirect(url_for('cart'))
    table_no = request.form.get('table_number', '').strip()
    db = get_db()
    total = 0
    order_lines = []
    for menu_id, qty in cart.items():
        item = db.execute("SELECT * FROM menu WHERE menu_id=?", (menu_id,)).fetchone()
        if item:
            subtotal = item['price'] * qty
            total += subtotal
            order_lines.append((int(menu_id), qty, item['price']))

    cur = db.execute(
        "INSERT INTO orders (customer_id, total_amount, table_number) VALUES (?,?,?)",
        (session['customer_id'], total, table_no)
    )
    order_id = cur.lastrowid
    for (menu_id, qty, price) in order_lines:
        db.execute(
            "INSERT INTO order_items (order_id, menu_id, quantity, unit_price) VALUES (?,?,?,?)",
            (order_id, menu_id, qty, price)
        )
    db.commit()
    db.close()
    session['cart'] = {}
    flash(f'Order #{order_id} placed successfully!', 'success')
    return redirect(url_for('order_detail', order_id=order_id))

@app.route('/order/<int:order_id>')
@login_required
def order_detail(order_id):
    db = get_db()
    order = db.execute(
        "SELECT * FROM orders WHERE order_id=? AND customer_id=?",
        (order_id, session['customer_id'])
    ).fetchone()
    if not order:
        flash('Order not found.', 'danger')
        return redirect(url_for('customer_dashboard'))
    items = db.execute(
        """SELECT oi.*, m.item_name, m.category FROM order_items oi
           JOIN menu m ON m.menu_id = oi.menu_id
           WHERE oi.order_id=?""", (order_id,)
    ).fetchall()
    db.close()
    return render_template('order_detail.html', order=order, items=items)

@app.route('/pay_order/<int:order_id>', methods=['POST'])
@login_required
def pay_order(order_id):
    payment_method = request.form.get('payment_method', 'UPI')
    db = get_db()
    # Check if order belongs to customer
    order = db.execute("SELECT * FROM orders WHERE order_id=? AND customer_id=?", (order_id, session['customer_id'])).fetchone()
    if order:
        db.execute("UPDATE orders SET payment_status='Paid' WHERE order_id=?", (order_id,))
        db.commit()
        flash(f'Payment successful via {payment_method}!', 'success')
    else:
        flash('Invalid order.', 'danger')
    db.close()
    return redirect(url_for('order_detail', order_id=order_id))

# ─────────────────────────────────────────────
# STAFF AUTH & ROUTES
# ─────────────────────────────────────────────

@app.route('/staff/login', methods=['GET','POST'])
def staff_login():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        pw    = request.form['password']
        db = get_db()
        staff = db.execute("SELECT * FROM staff WHERE email=?", (email,)).fetchone()
        db.close()
        if staff and check_password_hash(staff['password'], pw):
            session['staff_id']   = staff['staff_id']
            session['staff_name'] = staff['name']
            session['staff_role'] = staff['role']
            flash(f"Welcome, {staff['name']}!", 'success')
            if staff['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('staff_dashboard'))
        flash('Invalid credentials.', 'danger')
    return render_template('staff_login.html')

@app.route('/staff/logout')
def staff_logout():
    session.clear()
    return redirect(url_for('staff_login'))

@app.route('/staff/dashboard')
@staff_required
def staff_dashboard():
    db = get_db()
    orders = db.execute(
        """SELECT o.*, c.name AS customer_name FROM orders o
           JOIN customers c ON c.customer_id = o.customer_id
           WHERE o.status NOT IN ('Delivered','Cancelled')
           ORDER BY o.order_date DESC"""
    ).fetchall()
    db.close()
    return render_template('staff_dashboard.html', orders=orders)

@app.route('/staff/order/<int:order_id>')
@staff_required
def staff_order_detail(order_id):
    db = get_db()
    order = db.execute(
        """SELECT o.*, c.name AS customer_name, c.phone FROM orders o
           JOIN customers c ON c.customer_id = o.customer_id
           WHERE o.order_id=?""", (order_id,)
    ).fetchone()
    items = db.execute(
        """SELECT oi.*, m.item_name FROM order_items oi
           JOIN menu m ON m.menu_id = oi.menu_id
           WHERE oi.order_id=?""", (order_id,)
    ).fetchall()
    db.close()
    return render_template('staff_order_detail.html', order=order, items=items)

@app.route('/staff/update_status/<int:order_id>', methods=['POST'])
@staff_required
def update_order_status(order_id):
    new_status = request.form['status']
    db = get_db()
    db.execute("UPDATE orders SET status=? WHERE order_id=?", (new_status, order_id))
    db.commit()
    db.close()
    flash(f'Order #{order_id} status updated to {new_status}.', 'success')
    return redirect(url_for('staff_dashboard'))

@app.route('/staff/mark_paid/<int:order_id>', methods=['POST'])
@staff_required
def mark_paid(order_id):
    db = get_db()
    db.execute("UPDATE orders SET payment_status='Paid' WHERE order_id=?", (order_id,))
    db.commit()
    db.close()
    flash(f'Order #{order_id} marked as paid.', 'success')
    return redirect(url_for('staff_order_detail', order_id=order_id))

# ─────────────────────────────────────────────
# ADMIN ROUTES
# ─────────────────────────────────────────────

@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    db = get_db()
    total_orders    = db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    total_revenue   = db.execute("SELECT COALESCE(SUM(total_amount),0) FROM orders WHERE payment_status='Paid'").fetchone()[0]
    total_customers = db.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    pending_orders  = db.execute("SELECT COUNT(*) FROM orders WHERE status='Pending'").fetchone()[0]
    recent_orders   = db.execute(
        """SELECT o.*, c.name AS customer_name FROM orders o
           JOIN customers c ON c.customer_id = o.customer_id
           ORDER BY o.order_date DESC LIMIT 10"""
    ).fetchall()
    db.close()
    return render_template('admin_dashboard.html',
                           total_orders=total_orders,
                           total_revenue=total_revenue,
                           total_customers=total_customers,
                           pending_orders=pending_orders,
                           recent_orders=recent_orders)

# Menu management
@app.route('/admin/menu')
@admin_required
def admin_menu():
    db = get_db()
    items = db.execute("SELECT * FROM menu ORDER BY category, item_name").fetchall()
    db.close()
    return render_template('admin_menu.html', items=items)

@app.route('/admin/menu/add', methods=['GET','POST'])
@admin_required
def admin_menu_add():
    if request.method == 'POST':
        name  = request.form['item_name'].strip()
        cat   = request.form['category'].strip()
        price = float(request.form['price'])
        desc  = request.form.get('description','').strip()
        img   = request.form.get('image_url','').strip()
        status= request.form.get('status','Available')
        db = get_db()
        db.execute("INSERT INTO menu (item_name, category, price, description, image_url, status) VALUES (?,?,?,?,?,?)",
                   (name, cat, price, desc, img, status))
        db.commit()
        db.close()
        flash('Menu item added!', 'success')
        return redirect(url_for('admin_menu'))
    return render_template('admin_menu_form.html', item=None, action='Add')

@app.route('/admin/menu/edit/<int:menu_id>', methods=['GET','POST'])
@admin_required
def admin_menu_edit(menu_id):
    db = get_db()
    item = db.execute("SELECT * FROM menu WHERE menu_id=?", (menu_id,)).fetchone()
    if request.method == 'POST':
        db.execute(
            "UPDATE menu SET item_name=?, category=?, price=?, description=?, image_url=?, status=? WHERE menu_id=?",
            (request.form['item_name'], request.form['category'], float(request.form['price']),
             request.form.get('description',''), request.form.get('image_url',''),
             request.form.get('status','Available'), menu_id)
        )
        db.commit()
        db.close()
        flash('Menu item updated!', 'success')
        return redirect(url_for('admin_menu'))
    db.close()
    return render_template('admin_menu_form.html', item=item, action='Edit')

@app.route('/admin/menu/delete/<int:menu_id>', methods=['POST'])
@admin_required
def admin_menu_delete(menu_id):
    db = get_db()
    db.execute("DELETE FROM menu WHERE menu_id=?", (menu_id,))
    db.commit()
    db.close()
    flash('Menu item deleted.', 'info')
    return redirect(url_for('admin_menu'))

# Staff management
@app.route('/admin/staff')
@admin_required
def admin_staff():
    db = get_db()
    staff_list = db.execute("SELECT staff_id, name, email, phone, role, created_at FROM staff").fetchall()
    db.close()
    return render_template('admin_staff.html', staff_list=staff_list)

@app.route('/admin/staff/add', methods=['GET','POST'])
@admin_required
def admin_staff_add():
    if request.method == 'POST':
        name  = request.form['name'].strip()
        email = request.form['email'].strip().lower()
        phone = request.form['phone'].strip()
        role  = request.form['role']
        pw    = generate_password_hash(request.form['password'])
        db = get_db()
        try:
            db.execute("INSERT INTO staff (name, email, phone, role, password) VALUES (?,?,?,?,?)",
                       (name, email, phone, role, pw))
            db.commit()
            flash('Staff member added!', 'success')
        except:
            flash('Email already exists.', 'danger')
        db.close()
        return redirect(url_for('admin_staff'))
    return render_template('admin_staff_form.html')

@app.route('/admin/staff/delete/<int:staff_id>', methods=['POST'])
@admin_required
def admin_staff_delete(staff_id):
    if staff_id == session['staff_id']:
        flash("You can't delete your own account.", 'danger')
        return redirect(url_for('admin_staff'))
    db = get_db()
    db.execute("DELETE FROM staff WHERE staff_id=?", (staff_id,))
    db.commit()
    db.close()
    flash('Staff member removed.', 'info')
    return redirect(url_for('admin_staff'))

@app.route('/admin/orders')
@admin_required
def admin_orders():
    db = get_db()
    orders = db.execute(
        """SELECT o.*, c.name AS customer_name FROM orders o
           JOIN customers c ON c.customer_id = o.customer_id
           ORDER BY o.order_date DESC"""
    ).fetchall()
    db.close()
    return render_template('admin_orders.html', orders=orders)

@app.route('/admin/customers')
@admin_required
def admin_customers():
    db = get_db()
    customers = db.execute("SELECT * FROM customers ORDER BY created_at DESC").fetchall()
    db.close()
    return render_template('admin_customers.html', customers=customers)

@app.route('/admin/order/<int:order_id>/whatsapp', methods=['POST'])
@admin_required
def send_order_whatsapp(order_id):
    phone = request.form.get('phone', '').strip()
    # Clean phone number: keep only digits
    clean_phone = ''.join(c for c in phone if c.isdigit())
    if len(clean_phone) == 10:
        clean_phone = '91' + clean_phone
    
    db = get_db()
    order = db.execute(
        """SELECT o.*, c.name AS customer_name FROM orders o
           JOIN customers c ON c.customer_id = o.customer_id
           WHERE o.order_id=?""", (order_id,)
    ).fetchone()
    
    if not order:
        db.close()
        flash('Order not found.', 'danger')
        return redirect(url_for('admin_orders'))
        
    items = db.execute(
        """SELECT oi.*, m.item_name FROM order_items oi
           JOIN menu m ON m.menu_id = oi.menu_id
           WHERE oi.order_id=?""", (order_id,)
    ).fetchall()
    db.close()
    
    # Construct message
    msg = f"*YONIK KITCHEN - INVOICE*\n"
    msg += f"---------------------------\n"
    msg += f"Order ID: #{order['order_id']}\n"
    msg += f"Customer: {order['customer_name']}\n"
    msg += f"Date: {order['order_date'][:16]}\n"
    if order['table_number']:
        msg += f"Table: {order['table_number']}\n"
    msg += f"---------------------------\n"
    for it in items:
        subtotal = it['unit_price'] * it['quantity']
        msg += f"• {it['item_name']} x {it['quantity']} = \u20b9{subtotal:.0f}\n"
    msg += f"---------------------------\n"
    msg += f"*Total Amount: \u20b9{order['total_amount']:.2f}*\n"
    msg += f"Payment Status: {order['payment_status']}\n"
    msg += f"---------------------------\n"
    msg += f"Thank you for dining with us! \ud83d\ude4f"
    
    import urllib.parse
    encoded_msg = urllib.parse.quote(msg)
    
    whatsapp_url = f"https://api.whatsapp.com/send?phone={clean_phone}&text={encoded_msg}"
    return redirect(whatsapp_url)

# ─────────────────────────────────────────────
# API: cart count for badge
# ─────────────────────────────────────────────

@app.route('/api/cart_count')
def cart_count():
    cart = session.get('cart', {})
    return jsonify({'count': sum(cart.values())})

# ─────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────

if __name__ == '__main__':
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    init_db()
    app.run(debug=True, port=5000)
