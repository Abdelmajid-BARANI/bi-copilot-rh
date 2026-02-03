# 🤖 BI Copilot RH - Assistant Décisionnel Intelligent

> Système d'aide à la décision RH combinant **LLM (Ollama)**, **PostgreSQL**, **RAG** et **Visualisation Interactive**

![Version](https://img.shields.io/badge/version-2.0-blue)
![Python](https://img.shields.io/badge/python-3.10+-green)
![LLM](https://img.shields.io/badge/LLM-Ollama%20llama3.1:8b-orange)
![Database](https://img.shields.io/badge/DB-PostgreSQL-blue)

---

## 📋 Table des Matières

- [Architecture Globale](#-architecture-globale)
- [Technologies Utilisées](#-technologies-utilisées)
- [Structure du Projet](#-structure-du-projet)
- [Composants Principaux](#-composants-principaux)
- [Schéma de la Base de Données](#-schéma-de-la-base-de-données)
- [Installation](#-installation)
- [Utilisation](#-utilisation)
- [Exemples de Questions](#-exemples-de-questions)

---

## 🏗 Architecture Globale

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         INTERFACE UTILISATEUR                            │
│                      (Streamlit - app_copilot.py)                        │
└─────────────────────────────────┬───────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         BI COPILOT ENGINE                                │
│                        (bi_copilot_rh.py)                                │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │
│  │   Question   │  │     RAG      │  │     SQL      │  │   Results    │ │
│  │Classification│→ │  Glossary    │→ │  Generation  │→ │  Processing  │ │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘ │
└────────┬────────────────────┬────────────────────┬──────────────────────┘
         │                    │                    │
         ▼                    ▼                    ▼
┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐
│   OLLAMA LLM    │  │   HR GLOSSARY   │  │   POSTGRESQL    │
│  (llama3.1:8b)  │  │     (YAML)      │  │   (bi_rh_db)    │
│                 │  │                 │  │                 │
│ • Classification│  │ • 12 KPIs RH    │  │ • Dimensions    │
│ • SQL Generation│  │ • Définitions   │  │ • Facts         │
│ • Analysis      │  │ • Formules      │  │ • Views KPI     │
└─────────────────┘  └─────────────────┘  └─────────────────┘
```

### Flux de Traitement d'une Question

```
Question Utilisateur
        │
        ▼
┌───────────────────┐
│ 1. Classification │ ──→ LLM Ollama (ou règles si indisponible)
│    du type        │     Types: comparison, trend, ranking, 
└───────┬───────────┘           distribution, aggregation, detail
        │
        ▼
┌───────────────────┐
│ 2. Récupération   │ ──→ RAG sur hr_business_glossary.yaml
│    Contexte RAG   │     Termes métier, définitions, formules
└───────┬───────────┘
        │
        ▼
┌───────────────────┐
│ 3. Génération SQL │ ──→ LLM avec contexte schéma + glossaire
│                   │     (ou templates SQL si LLM indisponible)
└───────┬───────────┘
        │
        ▼
┌───────────────────┐
│ 4. Validation     │ ──→ SecurityValidator (injection SQL)
│    Sécurité       │     SELECT uniquement, mots-clés interdits
└───────┬───────────┘
        │
        ▼
┌───────────────────┐
│ 5. Exécution      │ ──→ PostgreSQL (ou données mock si indispo)
│    Requête        │     Conversion types (Decimal → float)
└───────┬───────────┘
        │
        ▼
┌───────────────────┐
│ 6. Visualisation  │ ──→ ChartRecommender + Plotly
│    & Analyse      │     AnalysisGenerator
└───────────────────┘
```

---

## 🛠 Technologies Utilisées

| Composant | Technologie | Description |
|-----------|-------------|-------------|
| **LLM** | Ollama (llama3.1:8b) | Modèle de langage local pour NLP |
| **Base de données** | PostgreSQL 16 | Stockage données RH (star schema) |
| **Interface** | Streamlit | Application web interactive |
| **Visualisation** | Plotly | Graphiques interactifs |
| **RAG** | YAML + Fuzzy Matching | Glossaire métier RH |
| **Backend** | Python 3.10+ | Logique applicative |

---

## 📁 Structure du Projet

```
bi_rh_project/
│
├── 🔧 Configuration
│   ├── .env                      # Variables d'environnement
│   └── config.py                 # Gestion centralisée config
│
├── 🤖 Couche LLM
│   └── llm_client.py             # Client Ollama API
│       ├── is_available()        # Vérifier disponibilité
│       ├── classify_question()   # Classifier type question
│       ├── generate_sql()        # Générer requête SQL
│       └── generate_analysis()   # Générer analyse textuelle
│
├── 🗄️ Couche Base de Données
│   ├── database_client.py        # Client PostgreSQL
│   │   ├── execute_query()       # Exécution sécurisée
│   │   ├── get_schema_info()     # Métadonnées schéma
│   │   └── _convert_row()        # Conversion types JSON
│   └── setup_database.py         # Script initialisation DB
│
├── 🧠 Moteur BI Copilot
│   ├── bi_copilot_rh.py          # Orchestrateur principal
│   │   ├── process_question()    # Pipeline complet
│   │   ├── get_llm_status()      # État LLM
│   │   └── get_db_status()       # État DB
│   │
│   ├── rag_glossary_retriever.py # Récupération contexte RAG
│   ├── security_validator.py     # Validation sécurité SQL
│   └── business_error_manager.py # Gestion erreurs métier
│
├── 📊 Couche Présentation
│   ├── app_copilot.py            # Interface Streamlit
│   ├── chart_recommender.py      # Recommandation graphiques
│   ├── analysis_generator.py     # Génération analyses auto
│   └── conversation_history.py   # Historique conversations
│
├── 📚 Données & Documentation
│   ├── hr_business_glossary.yaml # Glossaire KPIs RH (RAG)
│   ├── bi_copilot_history.db     # SQLite historique
│   ├── requirements_phase3.txt   # Dépendances Python
│   └── documentation/            # Documentation technique
│
└── 📖 README.md                  # Ce fichier
```

---

## 🔧 Composants Principaux

### 1. `config.py` - Configuration Centralisée

```python
# Charge les variables depuis .env
config.db.host       # localhost
config.db.database   # bi_rh_db
config.ollama.model  # llama3.1:8b
config.ollama.base_url  # http://localhost:11434
```

### 2. `llm_client.py` - Client Ollama

```python
from llm_client import ollama_client

# Vérifier disponibilité
if ollama_client.is_available():
    # Classifier une question
    question_type = ollama_client.classify_question("Combien de candidatures?")
    # → "aggregation"
    
    # Générer du SQL
    sql = ollama_client.generate_sql(question, schema, glossary)
    # → "SELECT COUNT(*) FROM fact_candidature"
```

### 3. `database_client.py` - Client PostgreSQL

```python
from database_client import db_client

# Exécuter une requête sécurisée
result = db_client.execute_query("SELECT * FROM v_kpi_candidates_per_offer")
print(result.rows)      # Liste de dicts
print(result.row_count) # Nombre de lignes
```

### 4. `bi_copilot_rh.py` - Moteur Principal

```python
from bi_copilot_rh import BICopilotRH

copilot = BICopilotRH()
response = copilot.process_question("Quel est le taux d'acceptation?")

print(response.question_type)     # QuestionType.AGGREGATION
print(response.sql_generated)     # SQL généré
print(response.results)           # Données
print(response.llm_used)          # True/False
print(response.db_used)           # True/False
```

### 5. `hr_business_glossary.yaml` - Glossaire RAG

```yaml
glossary:
  - id: taux_acceptation
    term: "Taux d'acceptation"
    category: "KPI Recrutement"
    definition: "Pourcentage de candidatures acceptées"
    formula: "(Candidatures acceptées / Total candidatures) × 100"
    sql_pattern: "SELECT ... FROM v_kpi_acceptance_rejection_rate"
```

---

## 🗃 Schéma de la Base de Données

### Modèle en Étoile (Star Schema)

```
                    ┌─────────────────┐
                    │    dim_time     │
                    │─────────────────│
                    │ date_key (PK)   │
                    │ full_date       │
                    │ year, month     │
                    └────────┬────────┘
                             │
┌─────────────────┐          │          ┌─────────────────┐
│  dim_candidate  │          │          │  dim_job_offer  │
│─────────────────│          │          │─────────────────│
│ candidate_id(PK)│          │          │ job_offer_id(PK)│
│ name, email     │          │          │ title, domain   │
│ experience_years│          │          │ salary_min/max  │
│ skills          │          │          │ location        │
└────────┬────────┘          │          └────────┬────────┘
         │                   │                   │
         │    ┌──────────────┴──────────────┐    │
         │    │      fact_candidature       │    │
         │    │─────────────────────────────│    │
         └────│ candidate_id (FK)           │────┘
              │ job_offer_id (FK)           │
              │ application_date_id (FK)    │────┐
              │ status, cv_score, source    │    │
              └──────────────┬──────────────┘    │
                             │                   │
              ┌──────────────┴──────────────┐    │
              │       fact_interview        │    │
              │─────────────────────────────│    │
              │ candidature_id (FK)         │    │
              │ hr_id (FK) ─────────────────│──┐ │
              │ interview_date_id (FK) ─────│──│─┘
              │ type, duration, score       │  │
              └─────────────────────────────┘  │
                                               │
                             ┌─────────────────┴─┐
                             │      dim_hr       │
                             │───────────────────│
                             │ hr_id (PK)        │
                             │ name, department  │
                             │ role              │
                             └───────────────────┘
```

### Vues KPI Disponibles

| Vue | Description |
|-----|-------------|
| `v_kpi_candidates_per_offer` | Nombre de candidats par offre |
| `v_kpi_acceptance_rejection_rate` | Taux d'acceptation/rejet par domaine |
| `v_kpi_recruitment_lead_time` | Délai de recrutement |
| `v_kpi_interviews_per_hr` | Entretiens par recruteur |
| `v_kpi_top_skills_demanded` | Compétences les plus demandées |
| `v_kpi_cv_by_domain_and_skill` | Score CV par domaine |

---

## 🚀 Installation

### Prérequis

- Python 3.10+
- PostgreSQL 16+
- Ollama avec modèle `llama3.1:8b`

### 1. Cloner et configurer l'environnement

```bash
cd bi_rh_project
pip install -r requirements_phase3.txt
```

### 2. Configurer les variables d'environnement

Éditer `.env` :

```env
# PostgreSQL
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=bi_rh_db
POSTGRES_USER=postgres
POSTGRES_PASSWORD=votre_mot_de_passe

# Ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b
```

### 3. Démarrer Ollama

```bash
ollama serve
# Dans un autre terminal:
ollama pull llama3.1:8b
```

### 4. Initialiser la base de données

```bash
python setup_database.py
```

### 5. Lancer l'application

```bash
streamlit run app_copilot.py
```

Ouvrir http://localhost:8501

---

## 💬 Exemples de Questions

### Candidatures

- "Combien de candidatures par offre d'emploi ?"
- "Quelles offres ont le plus de candidats ?"
- "Montre-moi les candidatures en attente"

### Performance

- "Quel est le taux d'acceptation par domaine ?"
- "Compare les taux de rejet entre Paris et Lyon"
- "Score CV moyen par domaine"

### Entretiens

- "Combien d'entretiens par recruteur ?"
- "Durée moyenne des entretiens techniques"
- "Qui a fait le plus d'entretiens ce mois ?"

### Compétences

- "Quelles sont les compétences les plus demandées ?"
- "Top 5 des skills en Data Science"

---

## � dbt (Data Build Tool)

Le projet inclut une couche de transformation dbt complète :

### Structure dbt

```
dbt_project/
├── dbt_project.yml          # Configuration principale
├── profiles.yml             # Connexion PostgreSQL
├── packages.yml             # dbt_utils, codegen
│
├── models/
│   ├── staging/             # Couche staging (sources)
│   │   ├── _sources.yml     # Définition des sources
│   │   ├── stg_candidates.sql
│   │   ├── stg_job_offers.sql
│   │   ├── stg_hr_staff.sql
│   │   ├── stg_candidatures.sql
│   │   └── stg_interviews.sql
│   │
│   ├── marts/               # Modèles métier
│   │   ├── dim_candidates.sql
│   │   ├── dim_job_offers.sql
│   │   ├── dim_hr_staff.sql
│   │   ├── fact_candidatures.sql
│   │   └── fact_interviews.sql
│   │
│   └── kpis/                # KPIs calculés
│       ├── kpi_candidates_per_offer.sql
│       ├── kpi_acceptance_rejection_rate.sql
│       ├── kpi_recruitment_lead_time.sql
│       ├── kpi_interviews_per_hr.sql
│       ├── kpi_top_skills_demanded.sql
│       └── kpi_monthly_trends.sql
│
└── tests/                   # Tests d'intégrité
    ├── test_candidatures_not_empty.sql
    ├── test_no_orphan_candidatures.sql
    └── test_cv_score_valid_range.sql
```

### Commandes dbt

```bash
cd bi_rh_project/dbt_project

# Installer les dépendances
dbt deps

# Exécuter tous les modèles
dbt run

# Exécuter les tests
dbt test

# Générer la documentation
dbt docs generate
dbt docs serve
```

---

## 🔍 FAISS - Recherche Sémantique

Le système utilise FAISS pour la recherche sémantique dans le glossaire RH :

```python
from faiss_indexer import get_rag_context

# Rechercher les KPIs pertinents
context = get_rag_context("taux d'acceptation des candidatures")
print(context)
# → Retourne les définitions, formules et exemples SQL
```

### Fonctionnalités FAISS

- **Embeddings** : sentence-transformers (all-MiniLM-L6-v2)
- **Index** : FAISS IndexFlatL2 pour recherche vectorielle
- **Fallback** : Fuzzy matching si FAISS non disponible
- **Cache** : Index persisté pour chargement rapide

---

## 🧪 Tests

### Exécuter les tests

```bash
cd bi_rh_project

# Tests unitaires
pytest tests/ -v

# Tests avec couverture
pytest tests/ --cov=. --cov-report=html
```

### Gold Queries

Le fichier `gold_queries.py` contient des requêtes de référence pour valider la génération SQL :

```python
from gold_queries import GOLD_QUERIES, run_gold_tests

# Afficher le résumé
from gold_queries import get_test_summary
print(get_test_summary())
```

---

## 🔄 Mode Fallback

Le système fonctionne en **mode dégradé** si un service est indisponible :

| Service | Disponible | Fallback |
|---------|------------|----------|
| Ollama LLM | ✅ | Règles de classification + Templates SQL |
| PostgreSQL | ✅ | Données mock |
| FAISS | ✅ | Fuzzy matching sur le glossaire |

L'interface affiche le statut des services dans la sidebar.

---

## 📄 Licence

Projet académique - ENSA IDSCC5 - Intelligence Artificielle

---

## 👥 Auteur

Développé dans le cadre du cours d'Intelligence Artificielle - 2025
