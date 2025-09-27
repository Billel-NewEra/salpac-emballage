import os, sqlite3
from werkzeug.security import generate_password_hash

DB_PATH = os.path.join("instance", "local.sqlite")

username = "admin"
password = "admin123"  # choisis ton mot de passe

conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE,
    password_hash TEXT
)
""")

try:
    c.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)",
              (username, generate_password_hash(password)))
    conn.commit()
    print(f"✅ Utilisateur {username} créé avec succès")
except sqlite3.IntegrityError:
    print("⚠️ Utilisateur existe déjà")

conn.close()
