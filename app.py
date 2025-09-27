from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from datetime import datetime, timedelta
from flask_login import (
    LoginManager, UserMixin, login_user, logout_user,
    login_required, current_user
)
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "change_this_to_a_real_secret_key"

# --- Flask-Login config ---
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"  # si accès non autorisé → /login

# --- Connexion sqlite3 brut ---
def get_db_connection():
    conn = sqlite3.connect("instance/local.sqlite")
    conn.row_factory = sqlite3.Row
    return conn

# --- Helpers sûrs pour lire des colonnes optionnelles ---
def row_get(row, key, default=None):
    # sqlite3.Row expose row.keys()
    return row[key] if key in row.keys() else default

# --- User class (Flask-Login) ---
class User(UserMixin):
    def __init__(self, id, username, password_hash, role, client_id):
        self.id = id
        self.username = username
        self.password_hash = password_hash
        self.role = role
        self.client_id = client_id

def _row_to_user(row):
    if not row:
        return None
    # role / client_id → défauts si les colonnes n’existent pas (ancienne DB)
    role = row_get(row, "role", "admin")
    client_id = row_get(row, "client_id", None)
    return User(row["id"], row["username"], row["password_hash"], role, client_id)

def get_user_by_id(user_id):
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return _row_to_user(row)

def get_user_by_username(username):
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    return _row_to_user(row)

@login_manager.user_loader
def load_user(user_id):
    return get_user_by_id(user_id)

# ============================
#   ROUTES AUTHENTIFICATION
# ============================

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"].strip()
        user = get_user_by_username(username)
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            # on affiche le toast de bienvenue dans dashboard.html via ?welcome=1
            return redirect(url_for("dashboard", welcome=1))
        else:
            flash("Nom d'utilisateur ou mot de passe incorrect ❌", "danger")
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Vous êtes déconnecté ✅", "info")
    return redirect(url_for("login"))

@app.route("/whoami")
@login_required
def whoami():
    return f"Utilisateur connecté : {current_user.username} | rôle = {getattr(current_user, 'role', 'admin')} | client_id = {getattr(current_user, 'client_id', None)}"

# ============================
#   CONTEXT PROCESSOR
# ============================

@app.context_processor
def inject_now():
    return {'current_year': datetime.now().year}

@app.context_processor
def inject_client_name():
    client_name = None
    # si la DB users n’a pas la colonne role → on considère admin par défaut
    role = getattr(current_user, "role", "admin") if current_user.is_authenticated else "admin"
    if current_user.is_authenticated and role == "client":
        conn = get_db_connection()
        row = conn.execute(
            "SELECT Entreprise FROM client WHERE N = ?", (getattr(current_user, "client_id", -1),)
        ).fetchone()
        conn.close()
        if row:
            client_name = row["Entreprise"]
    return dict(client_name=client_name)

# ============================
#   ROUTES PRINCIPALES
# ============================

# ---- Dashboard (nom d’endpoint aligné avec base.html) ----
@app.route("/")
@login_required
def dashboard():
    conn = get_db_connection()

    role = getattr(current_user, "role", "admin")
    if role == "admin":
        total_clients = conn.execute("SELECT COUNT(*) FROM client").fetchone()[0]
        total_orders = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        orders_livree = conn.execute("SELECT COUNT(*) FROM orders WHERE situation = 'LIVREE'").fetchone()[0]
        orders_encours = conn.execute("SELECT COUNT(*) FROM orders WHERE situation = 'EN COURS'").fetchone()[0]
        orders_livraison = conn.execute("SELECT COUNT(*) FROM orders WHERE situation = 'LIVRAISON'").fetchone()[0]
        total_delivery = conn.execute("SELECT COUNT(*) FROM delivery").fetchone()[0]
    else:
        client_row = conn.execute(
            "SELECT Entreprise FROM client WHERE N = ?", (getattr(current_user, "client_id", -1),)
        ).fetchone()

        if client_row:
            client_name = client_row["Entreprise"]
            total_clients = 1
            total_orders = conn.execute("SELECT COUNT(*) FROM orders WHERE client = ?", (client_name,)).fetchone()[0]
            orders_livree = conn.execute("SELECT COUNT(*) FROM orders WHERE client = ? AND situation = 'LIVREE'", (client_name,)).fetchone()[0]
            orders_encours = conn.execute("SELECT COUNT(*) FROM orders WHERE client = ? AND situation = 'EN COURS'", (client_name,)).fetchone()[0]
            orders_livraison = conn.execute("SELECT COUNT(*) FROM orders WHERE client = ? AND situation = 'LIVRAISON'", (client_name,)).fetchone()[0]
            total_delivery = conn.execute("SELECT COUNT(*) FROM delivery WHERE client = ?", (client_name,)).fetchone()[0]
        else:
            total_clients = total_orders = orders_livree = orders_encours = orders_livraison = total_delivery = 0

    conn.close()

    # dashboard.html (design Spike) + charts via charts.js
    # (si tu veux des vraies séries, on les passera ici)
    return render_template(
        "dashboard.html",
        total_clients=total_clients,
        total_orders=total_orders,
        total_delivery=total_delivery,
        orders_livree=orders_livree,
        orders_encours=orders_encours,
        orders_livraison=orders_livraison
    )

# ---- Clients (endpoint aligné avec base.html → clients_page) ----
@app.route("/clients")
@login_required
def clients_page():
    conn = get_db_connection()
    clients_list = conn.execute("""
        SELECT N AS id, Entreprise AS name, Email, Contact, Tel
        FROM client
        ORDER BY N ASC
    """).fetchall()
    conn.close()
    # template design conservé
    return render_template("clients.html", clients=clients_list)

# ---- Orders (endpoint aligné avec base.html → orders_page) ----
@app.route("/orders")
@login_required
def orders_page():
    conn = get_db_connection()
    rows = conn.execute("""
        SELECT num_reservation, client, date_reservation, situation, reste, total_livre
        FROM orders
        ORDER BY date_reservation DESC
        LIMIT 200
    """).fetchall()
    orders = []
    for r in rows:
        total = (r["reste"] or 0) + (r["total_livre"] or 0)
        orders.append({
            "id": r["num_reservation"],
            "client": r["client"],
            "date": r["date_reservation"],
            "status": r["situation"],
            "total": float(total)
        })
    conn.close()
    return render_template("orders.html", orders=orders)

# ---- Deliveries (endpoint aligné avec base.html → deliveries_page) ----
@app.route("/deliveries")
@login_required
def deliveries_page():
    conn = get_db_connection()
    rows = conn.execute("""
        SELECT nl, num_reservation, client, date_livraison, montant, observation
        FROM delivery
        ORDER BY date_livraison DESC
        LIMIT 200
    """).fetchall()
    deliveries = []
    for r in rows:
        # statut dérivé (si tu as une règle précise, on l’encode ici)
        status = "Livrée" if (r["montant"] or 0) > 0 or (row_get(r, "observation", "") or "").upper() == "LIVREE" else "En transit"
        deliveries.append({
            "id": r["nl"],
            "order_id": r["num_reservation"],
            "client": r["client"],
            "date": r["date_livraison"],
            "status": status
        })
    conn.close()
    return render_template("deliveries.html", deliveries=deliveries)

# ============================
#   ADMIN (identiques à l’ancien)
# ============================

@app.route("/admin/create_user", methods=["GET", "POST"])
@login_required
def create_user():
    role = getattr(current_user, "role", "admin")
    if role != "admin":
        flash("Accès refusé : réservé aux administrateurs ❌", "danger")
        return redirect(url_for("dashboard"))

    conn = get_db_connection()
    clients = conn.execute("SELECT N AS id, Entreprise AS company_name FROM client").fetchall()

    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"].strip()
        client_id = request.form["client_id"]

        exists = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
        if exists:
            flash("❌ Ce nom d'utilisateur existe déjà", "danger")
            conn.close()
            return redirect(url_for("create_user"))

        password_hash = generate_password_hash(password)
        # si la table n’a pas role/client_id, l’INSERT ci-dessous plantera → d’où le patch DB conseillé plus bas
        try:
            conn.execute(
                "INSERT INTO users (username, password_hash, role, client_id) VALUES (?, ?, ?, ?)",
                (username, password_hash, "client", client_id)
            )
        except sqlite3.OperationalError:
            # fallback si ancienne table sans colonnes nouvelles
            conn.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, password_hash)
            )
        conn.commit()
        conn.close()

        flash(f"✅ Compte '{username}' créé avec succès", "success")
        return redirect(url_for("clients_page"))

    conn.close()
    return render_template("create_user.html", clients=clients)

@app.route("/admin/users")
@login_required
def list_users():
    role = getattr(current_user, "role", "admin")
    if role != "admin":
        flash("Accès refusé ❌", "danger")
        return redirect(url_for("dashboard"))

    conn = get_db_connection()
    # jointure tolérante : si pas de client_id, client_name restera None
    try:
        users = conn.execute("""
            SELECT u.id, u.username, u.role, u.client_id, c.Entreprise AS client_name
            FROM users u
            LEFT JOIN client c ON u.client_id = c.N
            ORDER BY u.id ASC
        """).fetchall()
    except sqlite3.OperationalError:
        # table users sans role/client_id
        users = conn.execute("""
            SELECT id, username, NULL as role, NULL as client_id
            FROM users
            ORDER BY id ASC
        """).fetchall()
    conn.close()

    return render_template("list_users.html", users=users)

@app.route("/admin/users/delete/<int:user_id>", methods=["POST"])
@login_required
def delete_user(user_id):
    role = getattr(current_user, "role", "admin")
    if role != "admin":
        flash("Accès refusé ❌", "danger")
        return redirect(url_for("dashboard"))

    conn = get_db_connection()
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()

    flash("✅ Utilisateur supprimé avec succès", "success")
    return redirect(url_for("list_users"))

if __name__ == "__main__":
    app.run(debug=True, port=3333)
