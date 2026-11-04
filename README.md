# Ingeco Docker Images (Front, Back & DB)

Ce dépôt (`ingeco-images`) fournit les configurations Docker et l'orchestration Docker Compose pour le projet **Ingeco** :
- **Front-end** (`ingeco-front`) : React 19 + TypeScript + Vite (avec serveur de développement et Hot Module Replacement / HMR).
- **Back-end** (`ingeco-back`) : FastAPI + Python 3.12 (avec serveur Uvicorn en mode `--reload`).
- **Base de données** (`ingeco-db`) : MySQL 8.0 avec initialisation automatique du schéma (`init.sql`).

Les images clonent directement les dépôts privés GitHub au moment du build à l'aide de secrets sécurisés (Docker BuildKit / PAT GitHub) et sont configurées pour le développement local avec rechargement à chaud (Hot Reload).

---

## 📁 Structure

```
images/
├── docker-compose.yml       # Orchestration des conteneurs (db, back, front)
├── .env.example             # Modèle de variables d'environnement & secrets
├── .gitignore
├── front/
│   ├── Dockerfile           # Image Dev Node 22 + clone ingeco-front + Vite HMR
│   ├── entrypoint.sh        # Script d'entrée (gestion volumes montés & proxy API)
│   └── .dockerignore
├── back/
│   ├── Dockerfile           # Image Dev Python 3.12 + clone ingeco-back + Uvicorn reload
│   ├── entrypoint.sh        # Script d'entrée (restauration template & démarrage)
│   └── .dockerignore
├── db/
│   ├── Dockerfile           # Image MySQL 8.0 + clone ingeco-db + init.sql
│   └── .dockerignore
└── README.md
```

---

## 🔑 Gestion des secrets et clonage

Les dépôts de l'organisation `Anolteam` sont privés. Les Dockerfiles utilisent le mécanisme **Docker BuildKit Secret Mount** (`RUN --mount=type=secret,id=...`) ainsi qu'un fallback sur build arguments (`ARG GITHUB_TOKEN`).

### 1. Prérequis : Générer un token GitHub (PAT)

Créez un Personal Access Token GitHub (Classic ou Fine-grained) avec la permission suivante :
- **Contents : Read** sur les dépôts de l'organisation `Anolteam` (`ingeco-front`, `ingeco-back`, `ingeco-db`).

### 2. Configuration du fichier `.env`

Dans le dossier `images/`, copiez le fichier d'exemple :

```bash
cp .env.example .env
```

Puis renseignez votre token dans `.env` :

```env
GITHUB_TOKEN=ghp_votretokentreslongici
```

Vous pouvez également définir des tokens distincts par dépôt (`FRONT_REPO_TOKEN`, `BACK_REPO_TOKEN`, `DB_REPO_TOKEN`) ou changer la branche ciblée (`FRONT_REPO_REF=dev`, etc.).

---

## 🚀 Démarrage rapide (Docker Compose)

### 1. Construire les images

Activez Docker BuildKit (recommandé pour la sécurité des secrets) et lancez le build :

```bash
# PowerShell
$env:DOCKER_BUILDKIT=1; docker compose build

# Linux / macOS / Bash
DOCKER_BUILDKIT=1 docker compose build
```

### 2. Démarrer l'ensemble des services

```bash
docker compose up -d
```

### 3. Vérifier les accès

| Service | URL | Description |
|---|---|---|
| **Front** | [http://localhost:5173](http://localhost:5173) | Application React + Vite (HMR actif) |
| **Back** | [http://localhost:8000/docs](http://localhost:8000/docs) | Swagger OpenAPI FastAPI |
| **API Back** | [http://localhost:8000/api/v1/projects](http://localhost:8000/api/v1/projects) | Endpoint projets |
| **MySQL DB** | `localhost:3306` | Base MySQL `ingeco_db` |

---

## 🔥 Fonctionnement du Hot Reload (Dev)

Dans `docker-compose.yml`, les dossiers locaux frères (`../front` et `../back`) sont montés en volumes dans les conteneurs :

```yaml
# Front
volumes:
  - ../front:/app
  - /app/node_modules # Protège les binaires Linux de node_modules

# Back
volumes:
  - ../back:/app
```

1. **Front-end** :
   - Vite écoute sur `0.0.0.0:5173`.
   - `CHOKIDAR_USEPOLLING=true` et `WATCHPACK_POLLING=true` sont activés pour garantir la détection immédiate des modifications de fichiers hôte (y compris sous Windows / WSL2).
   - Les modifications effectuées sur `front/src/...` sont appliquées instantanément par HMR dans le navigateur sans recharger la page.
   - Les requêtes `/api/*` sont relayées automatiquement vers le backend via le proxy Vite (`http://back:8000`).

2. **Back-end** :
   - Uvicorn tourne avec l'option `--reload` sur `0.0.0.0:8000`.
   - Toute modification sur `back/app/...` déclenche un rechargement automatique du serveur Python.

3. **Base de données** :
   - Le script `init.sql` (schéma initial) est extrait lors du build depuis `ingeco-db`.
   - Les données persistantes sont stockées dans le volume Docker nommé `ingeco_db_data`.
   - Le fichier `../db/init.sql` est également monté en lecture seule pour permettre de tester facilement des modifications du schéma sans devoir reconstruire l'image.

---

## 🛠️ Construction individuelle des images (Standalone)

Si vous souhaitez construire ou exécuter une image individuellement :

### Front :
```bash
# Avec BuildKit secret mount (recommandé)
docker build --secret id=github_token,env=GITHUB_TOKEN -t ingeco-front:dev ./front

# Ou avec build-arg :
docker build --build-arg GITHUB_TOKEN=$GITHUB_TOKEN -t ingeco-front:dev ./front

# Lancement autonome :
docker run -p 5173:5173 ingeco-front:dev
```

### Back :
```bash
docker build --secret id=github_token,env=GITHUB_TOKEN -t ingeco-back:dev ./back
docker run -p 8000:8000 ingeco-back:dev
```

### DB :
```bash
docker build --secret id=github_token,env=GITHUB_TOKEN -t ingeco-db:dev ./db
docker run -p 3306:3306 -e MYSQL_ROOT_PASSWORD=rootpassword -e MYSQL_DATABASE=ingeco_db ingeco-db:dev
```

---

## 📋 Commandes utiles

```bash
# Consulter les logs en temps réel
docker compose logs -f

# Consulter les logs d'un service spécifique
docker compose logs -f front
docker compose logs -f back
docker compose logs -f db

# Arrêter les conteneurs
docker compose stop

# Arrêter et supprimer conteneurs et réseau
docker compose down

# Réinitialiser complètement la base de données (supprimer les volumes)
docker compose down -v
```
