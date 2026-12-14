# Ingeco Connect — Stack Docker de Production (Base de données 100% fictive)

Ce dépôt (`ingeco-images`, branche `main`) fournit une stack Docker **autonome et prête pour la production** combinant :
- **Front-end** (`ingeco-front`, branche `dev`) : build statique Vite/React 19 servi par `nginxinc/nginx-unprivileged` (non-root, gzip, proxy `/api/` avec support SSE).
- **Back-end** (`ingeco-back`, branche `dev`) : FastAPI + Python 3.12 dans un venv isolé sous `tini` et un utilisateur non-root (`appuser`), 1 worker Uvicorn (préservant l'état mémoire des modules non encore migrés en SQL et le hub temps réel SSE).
- **Base de données** (`ingeco-db`, branche `main`) : MariaDB 10.11 initialisée avec le schéma complet `schema_ingeco_connect.sql` + migration de compatibilité (`CHAUFFEUR.num_carte_vtc` nullable).
- **Peuplement fictif automatique** (`db-seed`) : conteneur one-shot idempotent générant et insérant les **100 000 enregistrements 100% fictifs** au premier démarrage (sans aucune donnée réelle).

---

## 📁 Structure

```text
images/
├── docker-compose.yml         # Orchestration production (db, db-seed, back, front)
├── .env.example               # Variables d'environnement documentées
├── .gitignore
├── front/
│   ├── Dockerfile             # Multi-stage Node 22 -> Nginx unprivileged
│   ├── nginx.conf             # Config SPA + reverse proxy /api/ (SSE ready)
│   └── .dockerignore
├── back/
│   ├── Dockerfile             # Multi-stage Python 3.12 + venv + tini + non-root
│   └── .dockerignore
├── db/
│   ├── Dockerfile             # Multi-stage MariaDB 10.11 + image seeder 100k
│   ├── 02-compat-schema.sql   # Compatibilité schéma db@main <-> back@dev
│   ├── seed_entrypoint.py     # Génération/insertion idempotente + comptes démo
│   └── .dockerignore
└── README.md
```

---

## 🚀 Démarrage rapide

### 1. Authentification BuildKit pour cloner les dépôts privés

Les dépôts GitHub (`ingeco-front`, `ingeco-back`, `ingeco-db`) étant privés, Docker BuildKit utilise le secret `GITHUB_TOKEN` **uniquement pendant le build** (aucun token n'est écrit dans les couches ou l'historique des images).

#### PowerShell (Windows)
```powershell
$env:GITHUB_TOKEN = (gh auth token)
$env:DOCKER_BUILDKIT = "1"
docker compose build
docker compose up -d
```

#### Bash (Linux / macOS)
```bash
export GITHUB_TOKEN="$(gh auth token)"
export DOCKER_BUILDKIT=1
docker compose build
docker compose up -d
```

> Vous pouvez aussi copier `.env.example` vers `.env` (`cp .env.example .env`) et y renseigner `GITHUB_TOKEN=...`, personnaliser les ports/identifiants fictifs, ou définir une clé CARTO optionnelle `VITE_CARTO_API_KEY=...` (nécessite `docker compose build --no-cache front` après modification).

### 2. Accès aux services

| Service | URL / Port | Description |
|---|---|---|
| **Application Front** | [http://localhost:8080](http://localhost:8080) | Interface React servie par Nginx (+ proxy `/api/`) |
| **Healthcheck Front** | [http://localhost:8080/healthz](http://localhost:8080/healthz) | Statut Nginx (`ok`) |
| **API / Swagger** | [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) | Documentation OpenAPI FastAPI (exposé en local uniquement) |
| **Healthcheck Back** | [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health) | Vérifie la connexion MariaDB (`"database": "connected"`) |
| **MariaDB (fictive)** | `127.0.0.1:3306` | Base `ingeco_connect` (100 000 lignes fictives) |

---

## 🧪 Comptes fictifs de démonstration

Le script `db/seed_entrypoint.py` crée 3 comptes déterministes (issus du jeu fictif) avec un hash `pbkdf2_sha256` compatible avec le backend (mot de passe par défaut : `IngecoDemo2026!`, configurable via `DEMO_USER_PASSWORD`) :

| Rôle | Email | Mot de passe |
|---|---|---|
| **Usager** | `usager@ingeco-test.fr` | `IngecoDemo2026!` |
| **Chauffeur** | `chauffeur@ingeco-test.fr` | `IngecoDemo2026!` |
| **Administrateur** | `admin@ingeco-test.fr` | `IngecoDemo2026!` |

---

## 🔧 Maintenance et réinitialisation

```bash
# Consulter l'état des services et les logs d'initialisation de la base fictive
docker compose ps -a
docker compose logs -f db-seed

# Forcer un nouveau clone des branches distantes (ex. après un push sur front/dev ou back/dev)
docker compose build --no-cache --build-arg CACHE_BUST=$(date +%s)
docker compose up -d

# Réinitialiser complètement la base fictive (supprime le volume et réinjecte les 100 000 lignes)
docker compose down -v
docker compose up -d
```
