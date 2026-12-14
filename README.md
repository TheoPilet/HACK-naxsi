# Lab NAXSI + sqlmap

Lab de sécurité local : un **site volontairement vulnérable** aux injections SQL,
une base **MariaDB**, et le WAF **NAXSI** (module nginx). Le même site est exposé
de deux façons pour comparer :

```
                 ┌─ :5000  en direct ────────────┐
sqlmap ──────────┤                               ├──► webapp (Flask) ──► db (MariaDB)
                 └─ :8080  via NAXSI (nginx) ─────┘
```

- **:5000** — site nu : l'injection fonctionne, sqlmap réussit et dumpe la base.
- **:8080** — même site derrière NAXSI : le WAF bloque les payloads de sqlmap.

> ⚠️ `webapp/app.py` concatène l'entrée utilisateur dans ses requêtes SQL **exprès**.
> Ce code n'a de sens que dans ce lab local.

## Démarrage

```bash
docker compose up --build -d     # db + webapp + waf (1re fois : compile NAXSI, ~2 min)
./test.sh                        # montre injection OK en direct, bloquée via WAF
```

## Tester avec sqlmap (`uv run`)

Les dépendances (`sqlmap`, `requests`) sont dans `pyproject.toml`.

```bash
# 1) En direct — sqlmap trouve l'injection
uv run sqlmap -u "http://localhost:5000/product?id=1" --batch --dbms=mysql

# 2) Énumérer puis dumper la table des utilisateurs
uv run sqlmap -u "http://localhost:5000/product?id=1" --batch --dbms=mysql --dbs
uv run sqlmap -u "http://localhost:5000/product?id=1" --batch -D shop -T users --dump

# 3) Le formulaire de login (POST) est aussi injectable
uv run sqlmap -u "http://localhost:5000/login" --data="user=alice&pass=x" --batch

# 4) Via le WAF — sqlmap détecte NAXSI et n'y arrive plus
uv run sqlmap -u "http://localhost:8080/product?id=1" --batch

# 5) Tentative de contournement (NAXSI tient quand même par défaut)
uv run sqlmap -u "http://localhost:8080/product?id=1" --batch \
  --tamper=space2comment,charencode --random-agent --level=3 --risk=2
```

Résultat observé : en direct sqlmap sort les 3 comptes (`alice`, `bob`, `admin`
avec mots de passe en clair) ; via le WAF il affiche
*« target is protected by some kind of WAF/IPS »* et toutes les 403.

## Points injectables

| Endpoint | Paramètre | Requête vulnérable |
|---|---|---|
| `GET /product?id=` | `id` | `... WHERE id = <id>` (numérique) |
| `POST /login` | `user`, `pass` | `... WHERE username='<user>' AND password='<pass>'` |

Données de départ : 4 produits, 3 utilisateurs (voir `db/init.sql`).

## Voir ce que NAXSI bloque

```bash
docker compose logs waf | grep NAXSI_FMT | tail
```

Chaque ligne donne la signature (`id0`), la catégorie et le score (`cscore0`/`score0`)
et la zone touchée (`zone0`/`var_name0`) — de quoi écrire une whitelist dans
`nginx/rules/custom.rules` (une `BasicRule` tient sur **une seule ligne**).

## Fichiers

| Chemin | Rôle |
|---|---|
| `docker-compose.yml` | db + webapp + waf |
| `webapp/app.py` | site Flask vulnérable (cible) |
| `db/init.sql` | schéma + données de démonstration |
| `nginx/Dockerfile` | compile `ngx_http_naxsi_module.so` |
| `nginx/conf.d/default.conf` | active NAXSI et fixe les seuils |
| `nginx/rules/custom.rules` | whitelists + règles maison |
| `test.sh` | démonstration rapide |
| `pyproject.toml` | dépendances `uv` (sqlmap) |

## Arrêt

```bash
docker compose down         # garde les données
docker compose down -v      # supprime aussi le volume MariaDB
```
