# 🍽️ YONIK KITCHEN – Restaurant Management System

A full-stack web application built with **Python Flask**, **SQLite**, **HTML/CSS/Bootstrap 5**.
Developed as per the SRS by 6th Sem BCA 'C' Section, National Degree College Basavanagudi.

---

## 🚀 Quick Start

### 1. Prerequisites
- Python 3.8+
- pip

### 2. Setup

```bash
cd yonik_kitchen
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Run

```bash
python app.py
```

Open your browser at: **http://localhost:5000**

---

## 🔑 Demo Login Credentials

| Role    | Email                         | Password   |
|---------|-------------------------------|------------|
| Admin   | admin@yonikkitchen.com        | admin123   |
| Staff   | staff@yonikkitchen.com        | staff123   |
| Customer| Register a new account        | —          |

---

## 📁 Project Structure

```
yonik_kitchen/
├── app.py                   # Main Flask application
├── requirements.txt
├── instance/
│   └── yonik_kitchen.db     # SQLite database (auto-created)
├── static/
│   ├── css/style.css
│   ├── js/main.js
│   └── images/logo.svg
└── templates/
    ├── base.html            # Base layout
    ├── index.html           # Landing page
    ├── menu.html            # Menu browse page
    ├── register.html
    ├── customer_login.html
    ├── customer_dashboard.html
    ├── cart.html
    ├── order_detail.html
    ├── staff_login.html
    ├── staff_dashboard.html
    ├── staff_order_detail.html
    ├── admin_dashboard.html
    ├── admin_menu.html
    ├── admin_menu_form.html
    ├── admin_orders.html
    ├── admin_staff.html
    ├── admin_staff_form.html
    └── admin_customers.html
```

---

## ✅ Features Implemented (per SRS)

### Customer Module
- [x] Registration (Name, Email, Phone, Password)
- [x] Login / Logout (session-based)
- [x] Browse menu by category
- [x] Add to cart / Update cart / Remove from cart
- [x] Place order with table number
- [x] View order history & status tracking

### Staff Module
- [x] Staff login
- [x] View active orders
- [x] Update order status (Pending → Preparing → Ready → Delivered)
- [x] Mark order as Paid / manage billing
- [x] View individual order detail

### Admin Module
- [x] Admin dashboard with stats (revenue, orders, customers)
- [x] Add / Edit / Delete menu items
- [x] Manage staff accounts
- [x] Monitor all orders
- [x] View customer list

### Security (per SRS §5.2)
- [x] Password hashing via Werkzeug
- [x] Session-based auth with role guards
- [x] SQL injection prevention via parameterized queries
- [x] Decorator-based route protection

---

## 🗄️ Database Schema

| Table         | Key Fields                                          |
|---------------|-----------------------------------------------------|
| customers     | customer_id, name, email, phone, password           |
| staff         | staff_id, name, email, role, password               |
| menu          | menu_id, item_name, category, price, status         |
| orders        | order_id, customer_id, total_amount, status         |
| order_items   | order_item_id, order_id, menu_id, quantity          |

---

## 🔮 Future Enhancements (per SRS §7)
- Online payment integration (Razorpay)
- Table reservation system
- Customer feedback & ratings
- Inventory management
- REST API for mobile apps
- Cloud deployment (Railway / AWS)
