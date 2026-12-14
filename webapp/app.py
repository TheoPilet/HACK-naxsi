"""
Petit site VOLONTAIREMENT vulnérable aux injections SQL, pour lab sqlmap.
NE JAMAIS déployer ce code ailleurs que dans ce lab local.

Deux points d'entrée injectables :
  GET  /product?id=1        -> concaténation de chaîne dans un WHERE numérique
  POST /login (user, pass)  -> concaténation dans un WHERE sur deux champs
"""
import os
import time
import pymysql
from flask import Flask, request, Response

app = Flask(__name__)

DB = dict(
    host=os.environ.get("DB_HOST", "db"),
    port=int(os.environ.get("DB_PORT", 3306)),
    user=os.environ.get("DB_USER", "appuser"),
    password=os.environ.get("DB_PASS", "apppass"),
    database=os.environ.get("DB_NAME", "shop"),
)

# Interrupteur du lab :
#   VULNERABLE=1 -> ancien code (concaténation de chaînes) : sqlmap réussit.
#   VULNERABLE=0 -> code corrigé (requêtes paramétrées) : sqlmap échoue.
# Par défaut on est en version CORRIGÉE.
VULNERABLE = os.environ.get("VULNERABLE", "0") == "1"


def connect(retries=30):
    """Attend que MariaDB soit prête au démarrage."""
    last = None
    for _ in range(retries):
        try:
            return pymysql.connect(**DB, cursorclass=pymysql.cursors.DictCursor)
        except pymysql.err.OperationalError as e:
            last = e
            time.sleep(1)
    raise last


PAGE = """<!doctype html><html lang="fr"><head><meta charset="utf-8">
<title>Boutique (lab)</title>
<style>
 body{{font-family:system-ui,sans-serif;max-width:680px;margin:40px auto;padding:0 16px;color:#1a1a1a}}
 h1{{font-size:1.4rem}} a{{color:#0066cc}}
 .card{{border:1px solid #ddd;border-radius:8px;padding:16px;margin:12px 0}}
 input{{padding:6px;margin:4px 0;width:100%;box-sizing:border-box}}
 button{{padding:8px 14px;cursor:pointer}} code{{background:#f3f3f3;padding:1px 4px;border-radius:3px}}
 .warn{{background:#fff4e5;border:1px solid #f0c36d;padding:8px 12px;border-radius:6px;font-size:.9rem}}
</style></head><body>
<h1>🛒 Boutique de démonstration</h1>
<p class="warn">Lab de sécurité — application volontairement vulnérable aux injections SQL.</p>
{body}
</body></html>"""


@app.get("/")
def index():
    body = """
    <div class="card">
      <h2>Fiche produit</h2>
      <p>Exemple : <a href="/product?id=1">/product?id=1</a></p>
      <form action="/product" method="get">
        <input name="id" placeholder="id produit" value="1">
        <button>Voir</button>
      </form>
    </div>
    <div class="card">
      <h2>Connexion</h2>
      <form action="/login" method="post">
        <input name="user" placeholder="utilisateur" value="alice">
        <input name="pass" type="password" placeholder="mot de passe">
        <button>Se connecter</button>
      </form>
    </div>
    """
    return Response(PAGE.format(body=body), mimetype="text/html")


@app.get("/product")
def product():
    pid = request.args.get("id", "1")
    conn = connect()
    try:
        with conn.cursor() as cur:
            if VULNERABLE:
                # VULNÉRABLE : concaténation directe de l'entrée utilisateur.
                sql = "SELECT id, name, price FROM products WHERE id = " + pid
                cur.execute(sql)
            else:
                # CORRIGÉ : requête paramétrée (%s = placeholder, jamais du code).
                # On valide aussi que l'id est bien un entier.
                try:
                    pid_int = int(pid)
                except ValueError:
                    return Response(PAGE.format(
                        body='<div class="card"><h2>Erreur</h2>'
                             '<p>Identifiant invalide.</p>'
                             '<p><a href="/">← retour</a></p></div>'),
                        mimetype="text/html", status=400)
                cur.execute(
                    "SELECT id, name, price FROM products WHERE id = %s",
                    (pid_int,),
                )
            rows = cur.fetchall()
    finally:
        conn.close()

    items = "".join(
        f"<li>#{r['id']} — {r['name']} — {r['price']} CHF</li>" for r in rows
    ) or "<li>aucun produit</li>"
    body = f'<div class="card"><h2>Résultat</h2><ul>{items}</ul>' \
           f'<p><a href="/">← retour</a></p></div>'
    return Response(PAGE.format(body=body), mimetype="text/html")


@app.post("/login")
def login():
    user = request.form.get("user", "")
    pwd = request.form.get("pass", "")
    conn = connect()
    try:
        with conn.cursor() as cur:
            if VULNERABLE:
                # VULNÉRABLE : concaténation directe des deux champs.
                sql = ("SELECT id, username FROM users "
                       f"WHERE username = '{user}' AND password = '{pwd}'")
                cur.execute(sql)
            else:
                # CORRIGÉ : les deux valeurs passent en paramètres liés.
                cur.execute(
                    "SELECT id, username FROM users "
                    "WHERE username = %s AND password = %s",
                    (user, pwd),
                )
            row = cur.fetchone()
    finally:
        conn.close()

    if row:
        body = f'<div class="card"><h2>Bienvenue {row["username"]}</h2>' \
               f'<p>Connexion réussie (id {row["id"]}).</p>' \
               f'<p><a href="/">← retour</a></p></div>'
    else:
        body = '<div class="card"><h2>Échec</h2><p>Identifiants invalides.</p>' \
               '<p><a href="/">← retour</a></p></div>'
    return Response(PAGE.format(body=body), mimetype="text/html")


@app.get("/healthz")
def healthz():
    return "ok"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
