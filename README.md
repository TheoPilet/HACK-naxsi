# Lab NAXSI + nginx

Environnement de test pour **NAXSI**, le WAF (pare-feu applicatif) qui s'intègre
à nginx sous forme de module. Le module n'existe pas dans l'image officielle
nginx : le `Dockerfile` le compile depuis les sources, à la même version que
l'image de base, puis le charge dynamiquement.

## Architecture

```
curl ──> waf (nginx + NAXSI, :8080) ──> backend (http-echo)
```

Le backend renvoie en JSON tout ce qu'il reçoit. Si une requête apparaît dans sa
réponse, c'est qu'elle a traversé le WAF ; sinon NAXSI l'a arrêtée (403).

## Démarrage

```bash
docker compose up --build -d   # la compilation prend 1-3 min la 1re fois
./test.sh                      # batterie de requêtes légitimes + attaques
```

## Vérifier les blocages

```bash
# Requête légitime
curl -i 'http://localhost:8080/?q=hello'

# SQLi -> 403
curl -i 'http://localhost:8080/?id=1+UNION+SELECT+1,2,3--'

# Alertes détaillées (score, règle déclenchée, zone)
docker compose logs waf | grep NAXSI_FMT
```

Une ligne d'alerte ressemble à :

```
NAXSI_FMT: ip=172.18.0.1&server=localhost&uri=/login&config=block
&rid=48cd5830...&cscore0=$SQL&score0=8&cscore1=$XSS&score1=8
&zone0=BODY&id0=1007&var_name0=user&zone1=BODY&id1=1013&var_name1=user
```

- `id0`, `id1`… : identifiants des signatures déclenchées
- `cscore0` / `score0` : catégorie et score cumulé
- `zone0` / `var_name0` : où le motif a été trouvé (ici le champ POST `user`)
- `config=block` : la requête a été bloquée (`learning` en mode apprentissage)

Ces trois informations sont exactement ce qu'il faut pour écrire une whitelist.

## Fichiers

| Chemin | Rôle |
|---|---|
| `nginx/Dockerfile` | compile `ngx_http_naxsi_module.so` |
| `nginx/nginx.conf` | charge le module + inclut les règles (bloc `http`) |
| `nginx/conf.d/default.conf` | active NAXSI et fixe les seuils (bloc `location`) |
| `nginx/rules/custom.rules` | whitelists et règles maison |
| `logs/` | `access.log` et `error.log` montés sur l'hôte |

## Régler les seuils

Dans `nginx/conf.d/default.conf`, chaque `CheckRule` associe un score à une
action. Baisser le seuil rend le WAF plus strict (et plus bavard en faux
positifs) :

```nginx
CheckRule "$SQL >= 8" BLOCK;   # défaut
CheckRule "$SQL >= 4" BLOCK;   # plus strict
CheckRule "$SQL >= 8" LOG;     # journalise sans bloquer
```

## Mode apprentissage

Avant de mettre en place un WAF sur une vraie application, on le passe en
observation pour repérer les faux positifs :

1. décommenter `LearningMode;` dans `nginx/conf.d/default.conf`
2. `docker compose restart waf`
3. utiliser l'application normalement
4. lire les `NAXSI_FMT` dans `logs/error.log`
5. écrire les whitelists correspondantes dans `nginx/rules/custom.rules` :
   `BasicRule wl:1001 "mz:$URL:/search|$ARGS_VAR:id";`
   (une `BasicRule` doit tenir sur **une seule ligne**)
6. retirer `LearningMode` et redémarrer

## Changer de version

```bash
docker compose build --build-arg NGINX_VERSION=1.29.0 --build-arg NAXSI_VERSION=1.6
```

La version nginx doit rester identique entre l'étape de compilation et l'image
finale, sinon le chargement du module échoue (`module ... is not binary
compatible`).

## État vérifié

`docker compose up --build -d && ./test.sh` → 3 requêtes légitimes en 200,
9 attaques en 403 (SQLi en query et en body, XSS, traversal, RFI, et le XSS en
header couvert par la règle maison `id:10001`).

