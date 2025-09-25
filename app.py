
from flask import Flask, render_template, request, redirect, url_for, flash, make_response
from flask_login import LoginManager, login_user, login_required, logout_user, UserMixin, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3, io, os
from datetime import datetime, timedelta
from reportlab.pdfgen import canvas

DB_PATH = os.path.join(os.path.dirname(__file__), "instance", "app.db")

app = Flask(__name__)
app.secret_key = "change_this_to_a_real_secret_key"

# ---------- Login manager ----------
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    os.makedirs(os.path.join(os.path.dirname(__file__), "instance"), exist_ok=True)
    conn = get_conn()
    cur = conn.cursor()

    # Users
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        );
    """)

    # Domain tables
    cur.execute("""
        CREATE TABLE IF NOT EXISTS clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('En cours','Livraison','Livrée')),
            total REAL NOT NULL,
            FOREIGN KEY(client_id) REFERENCES clients(id)
        );
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS deliveries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            client_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('En transit','Livrée')),
            FOREIGN KEY(order_id) REFERENCES orders(id),
            FOREIGN KEY(client_id) REFERENCES clients(id)
        );
    """)
    conn.commit()

    # Seed admin user if missing
    cur.execute("SELECT COUNT(*) FROM users")
    if cur.fetchone()[0] == 0:
        cur.execute("INSERT INTO users (username, password_hash) VALUES (?,?)",
                    ("admin", generate_password_hash("admin123")))
        conn.commit()

    # Seed domain data if empty
    cur.execute("SELECT COUNT(*) FROM clients")
    if cur.fetchone()[0] == 0:
        clients = [
            ("Acme Corp", "contact@acme.example"),
            ("Globex", "sales@globex.example"),
            ("Soylent", "info@soylent.example"),
            ("Initech", "hello@initech.example"),
            ("Umbrella", "hq@umbrella.example"),
        ]
        cur.executemany("INSERT INTO clients (name, email) VALUES (?,?)", clients)
        conn.commit()

        cur.execute("SELECT id, name FROM clients")
        cmap = {row["name"]: row["id"] for row in cur.fetchall()}

        today = datetime.utcnow().date()
        seed_orders = [
            (cmap["Acme Corp"], (today - timedelta(days=6)).isoformat(), "Livrée", 320.50),
            (cmap["Globex"], (today - timedelta(days=5)).isoformat(), "Livrée", 122.90),
            (cmap["Soylent"], (today - timedelta(days=5)).isoformat(), "En cours", 89.00),
            (cmap["Initech"], (today - timedelta(days=4)).isoformat(), "Livraison", 450.00),
            (cmap["Acme Corp"], (today - timedelta(days=3)).isoformat(), "Livrée", 220.00),
            (cmap["Umbrella"], (today - timedelta(days=2)).isoformat(), "Livrée", 980.00),
            (cmap["Globex"], (today - timedelta(days=1)).isoformat(), "En cours", 150.00),
            (cmap["Acme Corp"], today.isoformat(), "Livraison", 300.00),
        ]
        cur.executemany("INSERT INTO orders (client_id,date,status,total) VALUES (?,?,?,?)", seed_orders)
        conn.commit()

        cur.execute("SELECT id, client_id, date, status FROM orders")
        for o in cur.fetchall():
            if o["status"] in ("Livraison", "Livrée"):
                dstatus = "En transit" if o["status"] == "Livraison" else "Livrée"
                cur.execute("INSERT INTO deliveries (order_id, client_id, date, status) VALUES (?,?,?,?)",
                            (o["id"], o["client_id"], o["date"], dstatus))
        conn.commit()

    conn.close()

with app.app_context():
    init_db()

# ---------- Flask-Login user class ----------
class User(UserMixin):
    def __init__(self, id, username, password_hash):
        self.id = str(id)
        self.username = username
        self.password_hash = password_hash

def load_user_from_row(row):
    if not row: return None
    return User(row["id"], row["username"], row["password_hash"])

@login_manager.user_loader
def load_user(user_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE id=?", (user_id,))
    row = cur.fetchone()
    conn.close()
    return load_user_from_row(row)

# ---------- Auth routes ----------
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username","").strip()
        password = request.form.get("password","")
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username=?", (username,))
        row = cur.fetchone()
        conn.close()
        if row and check_password_hash(row["password_hash"], password):
            user = load_user_from_row(row)
            login_user(user)
            # ✅ redirige vers dashboard avec welcome=1
            return redirect(url_for("dashboard", welcome=1))
        else:
            flash("Identifiants invalides", "danger")
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Déconnecté", "info")
    return redirect(url_for("login"))

# ---------- Helpers (charts) ----------
def last_7_days_labels():
    today = datetime.utcnow().date()
    days = [(today - timedelta(days=i)) for i in range(6,-1,-1)]
    return [d.strftime("%a") for d in days], [d.isoformat() for d in days]

def earnings_last_7_days():
    labels, dates = last_7_days_labels()
    conn = get_conn()
    cur = conn.cursor()
    vals = []
    for d in dates:
        cur.execute("SELECT COALESCE(SUM(total),0) FROM orders WHERE date=?", (d,))
        vals.append(round(cur.fetchone()[0] or 0, 2))
    conn.close()
    return labels, vals

def orders_last_7_days():
    labels, dates = last_7_days_labels()
    conn = get_conn()
    cur = conn.cursor()
    vals = []
    for d in dates:
        cur.execute("SELECT COUNT(*) FROM orders WHERE date=?", (d,))
        vals.append(cur.fetchone()[0] or 0)
    conn.close()
    return labels, vals

def profit_breakdown():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT COALESCE(SUM(total),0) FROM orders")
    total = cur.fetchone()[0] or 0
    profit = total * 0.30
    cost = total * 0.60
    fees = total * 0.10
    conn.close()
    return [round(profit,2), round(cost,2), round(fees,2)]

def customers_activity_last_7_days():
    labels, dates = last_7_days_labels()
    conn = get_conn()
    cur = conn.cursor()
    vals = []
    for d in dates:
        cur.execute("SELECT COUNT(DISTINCT client_id) FROM orders WHERE date=?", (d,))
        vals.append(cur.fetchone()[0] or 0)
    conn.close()
    return labels, vals

# ---------- Routes (protected) ----------
@app.route("/")
@login_required
def dashboard():
    e_labels, e_vals = earnings_last_7_days()
    o_labels, o_vals = orders_last_7_days()
    profit_vals = profit_breakdown()
    c_labels, c_vals = customers_activity_last_7_days()
    return render_template("dashboard.html",
                           e_labels=e_labels, e_vals=e_vals,
                           o_labels=o_labels, o_vals=o_vals,
                           profit_vals=profit_vals,
                           c_labels=c_labels, c_vals=c_vals)

@app.route("/orders")
@login_required
def orders_page():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
      SELECT o.id, c.name as client, o.date, o.status, o.total
      FROM orders o JOIN clients c ON c.id=o.client_id
      ORDER BY o.date DESC, o.id DESC
    """ )
    rows = cur.fetchall()
    conn.close()
    return render_template("orders.html", orders=rows)

@app.route("/deliveries")
@login_required
def deliveries_page():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
      SELECT d.id, d.order_id, c.name as client, d.date, d.status
      FROM deliveries d JOIN clients c ON c.id=d.client_id
      ORDER BY d.date DESC, d.id DESC
    """ )
    rows = cur.fetchall()
    conn.close()
    return render_template("deliveries.html", deliveries=rows)

@app.route("/clients")
@login_required
def clients_page():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
      SELECT c.id, c.name, c.email,
             (SELECT COUNT(*) FROM orders o WHERE o.client_id=c.id) as orders
      FROM clients c ORDER BY c.id DESC
    """ )
    rows = cur.fetchall()
    conn.close()
    return render_template("clients.html", clients=rows)

# ---- Bon de livraison (inline PDF) ----
@app.route("/deliveries/<int:delivery_id>/bon")
@login_required
def bon_livraison(delivery_id):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
      SELECT d.id as delivery_id, d.date as delivery_date, d.status as delivery_status,
             o.id as order_id, o.date as order_date, o.total,
             c.name as client, c.email
      FROM deliveries d
      JOIN orders o ON o.id = d.order_id
      JOIN clients c ON c.id = d.client_id
      WHERE d.id = ?
    """, (delivery_id,))
    data = cur.fetchone()
    conn.close()
    if not data:
        return "Delivery not found", 404

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer)
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(200, 800, "Company XYZ")
    pdf.setFont("Helvetica", 14)
    pdf.drawString(200, 780, "Bon de livraison")
    pdf.setFont("Helvetica", 12)
    y = 750
    pdf.drawString(100, y, f"Client : {data['client']}"); y -= 20
    pdf.drawString(100, y, f"Email : {data['email']}"); y -= 20
    pdf.drawString(100, y, f"Commande n° : {data['order_id']}  Date : {data['order_date']}"); y -= 20
    pdf.drawString(100, y, f"Montant total : {data['total']} €"); y -= 20
    pdf.drawString(100, y, f"Livraison n° : {data['delivery_id']}  Date : {data['delivery_date']}"); y -= 20
    pdf.drawString(100, y, f"Statut : {data['delivery_status']}"); y -= 40
    pdf.drawString(100, y, "Signature Client : _____________________"); y -= 40
    pdf.drawString(100, y, "Signature Entreprise : _________________")
    pdf.showPage()
    pdf.save()
    buffer.seek(0)

    resp = make_response(buffer.read())
    resp.headers["Content-Type"] = "application/pdf"
    resp.headers["Content-Disposition"] = "inline; filename=bon_livraison.pdf"
    return resp

if __name__ == "__main__":
    app.run(debug=True, port=3333)
