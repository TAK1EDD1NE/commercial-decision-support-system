# Système d'aide à la décision commerciale — GICA / SCHB

Ce projet a été développé dans le cadre d'un **stage effectué au sein du groupe
GICA — Société des Ciments de Hammam Bouziane (SCHB)**. L'objectif du stage
était de concevoir et de mettre en production un pipeline d'apprentissage
automatique exploitant les données commerciales de l'entreprise : prévision des
revenus, segmentation de la clientèle et recommandations de remises, le tout
restitué dans un tableau de bord web à destination du service commercial.

---

## Guide — Modifier le tableau de bord, construire son image Docker et déployer sur une VM

> Ce guide couvre trois sujets complémentaires :
>
> 1. **Modifier le code source du tableau de bord** (Partie 1) ;
> 2. **Construire l'image Docker du tableau de bord depuis zéro** (Partie 2) ;
> 3. **Déployer tout le système dans une VM** qui possède déjà **Docker, git et un accès Internet** (Partie 3).
>
> Il complète les documents déjà présents dans le dépôt :
> `ml_pipeline/DEPLOY.md` (déploiement initial d'un nouveau serveur) et
> `Deploiement_VM_Docker.txt` (descriptif détaillé de la stack). Les commandes
> ci-dessous supposent un serveur Linux (Debian/Ubuntu) — les mêmes commandes
> fonctionnent sur toute machine où Docker est installé.

---

## Partie 1 — Modifier le code source du tableau de bord

### 1.1. Où se trouve le code

Le tableau de bord est une application **Streamlit**. Tout son code vit dans le
dossier `ml_pipeline/dashboard/` :

```
ml_pipeline/
├── dashboard/
│   ├── app.py                  # Point d'entrée : navigation + page d'accueil
│   └── pages/
│       ├── forecast.py         # Page « Prévision des revenus »
│       ├── segments.py         # Page « Segments clients »
│       └── discounts.py        # Page « Recommandations de remises »
├── .streamlit/
│   └── config.toml             # Configuration Streamlit (masque la navigation auto)
└── outputs/                    # Résultats produits par le pipeline (lus par le dashboard)
    ├── forecasts/              #   → page Prévision des revenus
    ├── segments/               #   → page Segments clients
    └── discounts/              #   → page Recommandations de remises
```

**Point important.** Streamlit affiche normalement automatiquement une barre
latérale de navigation générée à partir du dossier `pages/`. Ici, cette
navigation automatique est **désactivée** dans `.streamlit/config.toml`
(`showSidebarNavigation = false`). La navigation est gérée **manuellement** dans
`app.py` par un bouton radio. Conséquence pratique : créer un fichier dans
`pages/` ne suffit pas à faire apparaître une page — il faut aussi la brancher
dans `app.py` (voir § 1.4).

### 1.2. Comment fonctionne le code

**`app.py` (le point d'entrée).** Il configure la page (`st.set_page_config`),
puis affiche dans la barre latérale un bouton radio avec les quatre pages :

```python
page = st.sidebar.radio(
    "Navigation",
    ["Vue d'ensemble", "Prévision des revenus", "Segments clients", "Recommandations de remises"],
)
```

Selon la valeur choisie, il importe *lazily* la page correspondante et appelle
sa fonction `show()` :

```python
elif page == "Prévision des revenus":
    import dashboard.pages.forecast as forecast_page
    forecast_page.show()
```

**Chaque page.** Chaque fichier `dashboard/pages/*.py` définit une unique
fonction `show()` qui dessine la page. Les trois pages suivent le même modèle :

1. lecture d'un fichier CSV de résultats produit par le pipeline ;
2. affichage de graphiques **Plotly** (`st.plotly_chart`) et de widgets
   **Streamlit** ;
3. bouton de téléchargement du CSV.

**D'où viennent les données ?** Les pages lisent les résultats dans
`outputs/`, via un chemin calculé par rapport au fichier source :

```python
OUTPUTS_DIR = Path(__file__).resolve().parents[2] / "outputs" / "forecasts"
```

`parents[2]` remonte de `dashboard/pages/` → `dashboard/` → la racine du projet
(`ml_pipeline/` en local, `/app` dans le conteneur). Le tableau de bord ne fait
**jamais** de calcul : il lit les fichiers écrits par le pipeline à sa dernière
exécution.

**Fichiers et colonnes attendues :**

| Page | Fichier lu (`outputs/…`) | Colonnes principales |
|---|---|---|
| Prévision des revenus | `forecasts/revenue_forecast_latest.csv` (+ `forecast_sac_revenue.csv`, `forecast_vrac_revenue.csv`, `forecast_clinker_revenue.csv`) | `month`, `actual_revenue` (optionnel), `ensemble_forecast`, `upper_bound`, `lower_bound` |
| Segments clients | `segments/client_segments_latest.csv` | `client_id`, `value_tier`, `behavioral_cluster`, `rfm_score`, `recency_score`, `frequency_score`, `monetary_score`, `revenue_level`, `total_revenue`, `total_volume`, `invoice_count` |
| Recommandations de remises | `discounts/discount_recs_latest.csv` | `client_id`, `value_tier`, `recommended_discount_pct`, `min_discount`, `max_discount` |

Les pages sont déjà **défensives** vis-à-vis de ces colonnes : par exemple,
`discounts.py` bascule de `recommended_discount_pct` vers `recommended_discount`
si la première est absente, et `segments.py` n'affiche que les colonnes qui
existent. Suivez ce même esprit quand vous modifiez les pages.

### 1.3. Modifier une page existante

1. Ouvrez le fichier de la page concernée : `ml_pipeline/dashboard/pages/*.py`.
2. Modifiez la fonction `show()`. Les briques déjà utilisées dans le projet :
   - textes : `st.title("…")`, `st.subheader("…")`, `st.caption("…")` ;
   - indicateurs : `st.metric("Libellé", valeur)` (les cartes KPI) ;
   - tableaux : `st.dataframe(df, use_container_width=True)` ;
   - graphiques Plotly : `px.line(...)`, `px.bar(...)`, `px.pie(...)`,
     `px.histogram(...)`, `px.box(...)`, puis `st.plotly_chart(fig, use_container_width=True)` ;
   - widgets : `st.selectbox(...)`, `st.tabs([...])`, `st.expander("…")`,
     `st.form(...)` / `st.form_submit_button(...)`, `st.download_button(...)` ;
   - messages : `st.info("…")`, `st.warning("…")`, `st.success("…")`.
3. Si la page lit des **nouvelles colonnes** dans le CSV, vérifiez qu'elles
   existent (`if "col" in df.columns`) avant de les utiliser.
4. Reconstruisez l'image et redéployez (voir § 2.3 et § 3.6).

### 1.4. Ajouter une nouvelle page

1. Créez le fichier `ml_pipeline/dashboard/pages/<ma_page>.py` avec une
   fonction `show()` (recopiez le modèle d'une page existante).
2. Dans `app.py`, ajoutez le nom de la page dans le `radio` :
   ```python
   page = st.sidebar.radio("Navigation",
       ["Vue d'ensemble", "Prévision des revenus", "Segments clients",
        "Recommandations de remises", "Ma nouvelle page"])
   ```
3. Dans `app.py`, ajoutez la branche d'import :
   ```python
   elif page == "Ma nouvelle page":
       import dashboard.pages.my_page as my_page
       my_page.show()
   ```
4. Reconstruisez et redéployez.

> ⚠️ Ne pas oublier l'étape 2 : sans l'entrée dans le `radio`, la page n'est
> pas accessible (la navigation automatique de Streamlit est désactivée).

### 1.5. Renommer, réorganiser, changer les textes

- **Libellé d'une page** : modifiez-le à la fois dans le `radio` de `app.py`
  et dans le titre de la fonction `show()` de la page.
- **Ordre des pages** : réordonnez les éléments de la liste dans le `radio`.
- **Textes affichés** : les contenus français sont en dur dans les fichiers —
  éditez-les directement. (La traduction complète de l'interface en français a
  déjà été faite dans le dernier commit `i18n(dashboard)`.)

### 1.6. Tester localement avant de redéployer

Le dashboard n'ayant besoin que des `outputs/`, vous pouvez le lancer en local
sans la base Oracle ni Docker :

```bash
# Depuis le dossier ml_pipeline/ (Python 3.11)
pip install -r requirements.txt
streamlit run dashboard/app.py
```

Ouvrez http://localhost:8501. Les pages affichent les derniers résultats
présents dans `ml_pipeline/outputs/`. Pour réinitialiser la démo, supprimez
`outputs/` et relancez le pipeline (`python run.py`) ou rechargez des résultats
depuis une autre source.

---

## Partie 2 — Construire l'image Docker du dashboard depuis zéro

### 2.1. Prérequis

- **Docker Engine** installé (vérifiez : `docker version`).
- **Accès Internet** : `pip install` télécharge les paquets depuis PyPI pendant
  la construction.
- **Le code source** : le dossier `ml_pipeline/` (obtenu par `git clone` ou
  copie locale).
- Aucun outil de compilation n'est nécessaire : contrairement à l'image du
  pipeline, `Dockerfile.dashboard` n'installe **pas** `build-essential`. Toutes
  les dépendances disposent de *wheels* Linux précompilées pour Python 3.11.

### 2.2. Le Dockerfile, ligne par ligne

Fichier : `ml_pipeline/Dockerfile.dashboard`

```dockerfile
FROM python:3.11-slim          # 1. Base légère : Python 3.11

WORKDIR /app                   # 2. Dossier de travail dans le conteneur

COPY requirements.txt .        # 3. Copie de la liste des dépendances
RUN pip install --no-cache-dir -r requirements.txt   # 4. Installation

COPY dashboard/ dashboard/     # 5. Code du tableau de bord
COPY ml_pipeline/ ml_pipeline/ # 6. Package de configuration du pipeline
COPY .streamlit/ .streamlit/   # 7. Configuration Streamlit

ENV PYTHONPATH=/app            # 8. Import des packages depuis /app
EXPOSE 8501                    # 9. Port documenté de l'application

CMD ["streamlit", "run", "dashboard/app.py",
     "--server.port=8501", "--server.address=0.0.0.0"]   # 10. Démarrage
```

Explications :

1. **`python:3.11-slim`** — image officielle, légère, qui contient Python 3.11.
2. **`WORKDIR /app`** — tous les chemins relatifs partent de `/app`.
3. **`COPY requirements.txt` avant le code** — ordre volontaire : Docker cache
   la couche d'installation des dépendances. Tant que `requirements.txt` ne
   change pas, un rebuild réutilise cette couche sans la refaire → rebuilds
   très rapides.
4. **`pip install`** — installe `streamlit`, `pandas`, `plotly`, etc.
5. **`COPY dashboard/`** — le code de l'application (objet de ce guide).
6. **`COPY ml_pipeline/`** — le package de configuration/utilitaires, importé
   par le dashboard.
7. **`COPY .streamlit/`** — la config qui désactive la navigation automatique.
8. **`PYTHONPATH=/app`** — permet les imports `dashboard.*` et `ml_pipeline.*`.
9. **`EXPOSE 8501`** — simple documentation du port (la publication du port se
   fait au lancement).
10. **`CMD`** — lance le serveur Streamlit en écoute sur **0.0.0.0** pour
    qu'il soit joignable depuis le réseau (obligatoire pour un accès via la VM).

Le fichier **`.dockerignore`** (dans `ml_pipeline/`) exclut du contexte de
build le code inutile ou sensible : `.git`, `__pycache__/`, `.env`,
`tests/`, `feature_store/`, `outputs/`, `models_saved/`, `*.parquet`, `*.pkl`.
L'image reste donc petite et ne contient jamais vos secrets.

### 2.3. Construire l'image

Depuis le dossier `ml_pipeline/` :

```bash
# Méthode recommandée : via Docker Compose (utilise docker-compose.yml)
docker compose build dashboard

# Méthode alternative : Docker directement
docker build -f Dockerfile.dashboard -t gica-ml-dashboard:latest .
```

> **Nom de l'image.** Avec Docker Compose, l'image construite est étiquetée
> `<projet>-<service>:latest`, soit `ml_pipeline-dashboard:latest` (le projet
> porte le nom du dossier `ml_pipeline`). Avec `docker build`, c'est le tag
> `-t` que vous choisissez (ex. `gica-ml-dashboard:latest`). Les deux sont
> équivalents ; utilisez le même tag dans les commandes `docker run`.

Vérification :

```bash
docker images | grep dashboard        # l'image doit apparaître
```

### 2.4. Rebuild après une modification du code

```bash
docker compose build dashboard
docker compose up -d --no-deps dashboard
```

Le rebuild est rapide tant que `requirements.txt` n'a pas changé (cache des
couches conservé). Si vous modifiez `requirements.txt`, le rebuild réinstalle
les dépendances — prévoyez quelques minutes.

En cas de doute (cache corrompu, dépendance cassée), reconstruction complète :

```bash
docker compose build --no-cache dashboard
```

### 2.5. Tester l'image en local

```bash
docker run --rm -p 8501:8501 \
  -v "$(pwd)/outputs:/app/outputs:ro" \
  gica-ml-dashboard:latest
```

- `-p 8501:8501` publie le port du conteneur sur la machine hôte ;
- `-v "$(pwd)/outputs:/app/outputs:ro"` monte vos résultats locaux en lecture
  seule, comme en production ;
- ouvrez http://localhost:8501.

---

## Partie 3 — Déployer tout le système dans une VM

La VM cible possède déjà **Docker, git et un accès Internet**. L'architecture
déployée est composée de trois services décrits dans
`ml_pipeline/docker-compose.yml` :

| Service | Image | Rôle | Redémarrage |
|---|---|---|---|
| `pipeline` | `gica-ml-pipeline:latest` | exécute `run.py` (entraînement + sorties) | non (une exécution) |
| `scheduler` | `gica-ml-scheduler:latest` | démon cron qui déclenche l'extraction Oracle + pipeline chaque mois | `unless-stopped` |
| `dashboard` | `ml_pipeline-dashboard:latest` | sert le tableau de bord web sur le port 8501 | non |

Les conteneurs échangent les données via des **volumes (bind mounts)** partagés
avec la VM : `./data`, `./outputs`, `./models_saved`, `./feature_store`
(et `./logs` pour le scheduler). Le dashboard monte `./outputs` **en lecture
seule**.

### 3.1. Prérequis sur la VM

- **Docker Engine + plugin Compose** :
  ```bash
  docker version        # Engine présent ?
  docker compose version   # plugin Compose présent ?
  ```
- **git** : `git --version`.
- **Internet** : nécessaire pour `git clone` et pour `pip install` pendant les
  builds.
- **Port 8501 ouvert** dans le pare-feu / groupe de sécurité de la VM, pour
  rendre le tableau de bord accessible aux utilisateurs.
- Si vous activez l'**extraction Oracle** (recommandé), la VM doit joindre la
  base VENTEPROD sur `ORACLE_PORT` (défaut 1521) — l'adresse peut différer de
  votre poste de développement.

### 3.2. Récupérer le code sur la VM

```bash
# Premier clonage
git clone <url-du-dépôt> && cd <dépôt>/ml_pipeline

# Mises à jour ultérieures
git pull
```

> Le contexte Docker Compose est le dossier `ml_pipeline/` (c'est là que vivent
> `docker-compose.yml`, les `Dockerfile*` et `.env`). Toutes les commandes des
> § 3.3 à 3.7 s'exécutent depuis ce dossier.

### 3.3. Configurer la connexion Oracle (.env)

L'extraction des données Oracle nécessite des identifiants, portés par un
fichier `.env` **non versionné** (il est dans `.gitignore`, les secrets ne
quittent jamais la VM) :

```bash
cp .env.example .env
# Éditez .env et renseignez :
#   ORACLE_HOST     adresse de la base vue depuis la VM
#   ORACLE_PORT=1521
#   ORACLE_SERVICE
#   ORACLE_USER / ORACLE_PASSWORD
#   CRON_SCHEDULE    (défaut « 30 2 * * * » → 02h30 chaque nuit)
```

Si vous ne déployez que le **dashboard** (sans extraction Oracle), `.env` n'est
pas nécessaire — seule la présence de `outputs/` rempli l'est.

### 3.4. Construire les images

```bash
# 1) Pipeline, puis scheduler (le scheduler hérite de l'image du pipeline :
#    l'ordre est obligatoire)
docker compose build pipeline scheduler

# 2) Dashboard (indépendant)
docker compose build dashboard
```

Chaque build a besoin d'Internet pour télécharger les paquets PyPI. Au
premier build, l'installation des dépendances prend quelques minutes.

### 3.5. Première mise en service

Deux options. La **première (script) est recommandée** : elle crée les
répertoires de montage avec les bons droits, vérifie `.env`, démarre le
scheduler puis déclenche une fois l'extraction initiale (qui récupère tout
l'historique depuis 2016 jusqu'au 1er du mois en cours, entraîne les modèles et
pose le marqueur `outputs/.last_extract`).

**Option A — script automatisé :**

```bash
./scripts/deploy_first_run.sh
```

**Option B — pas à pas manuel (équivalent) :**

```bash
# 1) Répertoires de montage (créés à l'avance pour éviter des droits root)
mkdir -p data outputs models_saved feature_store logs

# 2) Démarre le scheduler seul (sans le service pipeline)
docker compose up -d --no-deps scheduler

# 3) Première exécution forcée : extraction + entraînement + marqueur
docker exec gica-ml-scheduler python /app/scripts/monthly_job.py --force

# 4) Démarre le tableau de bord
docker compose up -d dashboard --build
```

À l'issue, le système est opérationnel : modèles entraînés, résultats dans
`outputs/`, tableau de bord accessible.

### 3.6. Vérifier le déploiement

```bash
# État des conteneurs
docker compose ps

# Logs du scheduler (extraction initiale, cron)
docker logs gica-ml-scheduler
cat logs/monthly.log

# Résultats produits
ls outputs/forecasts/
cat outputs/.last_extract        # date de la dernière exécution réussie

# Tableau de bord — dans un navigateur :
#   http://<adresse-de-la-vm>:8501
```

### 3.7. Opérations courantes

**Après un redémarrage de la VM.** Le scheduler redémarre seul
(`restart: unless-stopped`). Pour relancer le tableau de bord :

```bash
docker compose up -d dashboard
```

**Mettre à jour le code** (après `git pull`) :

```bash
docker compose build pipeline scheduler
docker compose up -d --no-deps scheduler
docker compose build dashboard
docker compose up -d dashboard
```

**Lancer une exécution manuelle** (extraction + pipeline) :

```bash
docker exec gica-ml-scheduler python /app/scripts/monthly_job.py --force
```

**Inspecter une exécution du pipeline :**

```bash
docker logs gica-ml-pipeline
```

**Arrêter la stack** (les données des volumes restent sur la VM) :

```bash
docker compose down
```

### 3.8. Dépannage

| Symptôme | Cause probable | Correctif |
|---|---|---|
| Le build échoue au `pip install` | Pas d'accès Internet sur la VM | Vérifier la connectivité / le proxy ; sinon construire les images ailleurs et les charger avec `docker load` (cf. `DEPLOY.md`) |
| « ORA-12170 » / échec de connexion Oracle | `.env` faux ou réseau coupé vers la base | Vérifier `ORACLE_HOST`/`PORT` depuis la VM (`telnet <host> 1521`) |
| `ERROR: .env missing` au script | `.env` absent | `cp .env.example .env` puis renseigner `ORACLE_*` |
| « permission denied » en écrivant dans un volume | Répertoire créé root par Docker | `mkdir -p data outputs models_saved feature_store logs` avant `up` (fait par `deploy_first_run.sh`) |
| Le dashboard affiche « Aucune donnée » | `outputs/` vide (pipeline jamais exécuté) | Lancer `monthly_job.py --force` puis redémarrer le dashboard |
| `http://<vm>:8501` ne répond pas | Pare-feu / groupe de sécurité | Ouvrir le port 8501 |
| « docker compose » commande introuvable | Plugin Compose non installé | Installer le plugin Docker Compose |

### 3.9. Rappels d'architecture utiles

- **Le dashboard ne calcule rien** : il lit `outputs/` (monté en lecture
  seule) et affiche les résultats de la **dernière** exécution du pipeline.
  Une modification du dashboard n'affecte que l'affichage ; les modèles et les
  sorties sont produits par `pipeline`/`scheduler`.
- **Le scheduler est auto-cicatrisant** : la garde cron vérifie chaque nuit si
  une exécution mensuelle est due ; en cas d'échec, elle retente le lendemain.
- **Les données survivent aux conteneurs** : volumes bind mounts sur la VM.
  Supprimer les conteneurs (`docker compose down`) ne supprime pas `data/`,
  `outputs/`, `models_saved/` ni `feature_store/`.
