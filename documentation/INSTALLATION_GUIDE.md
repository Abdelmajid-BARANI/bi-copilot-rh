# 🚀 Guide Installation & Déploiement - BI RH

## 📋 Table des Matières

1. [Prérequis](#prérequis)
2. [Installation Base Données](#installation-base-données)
3. [Création Tables & Vues](#création-tables--vues)
4. [Vérification Intégrité](#vérification-intégrité)
5. [Déploiement Dashboard](#déploiement-dashboard)
6. [Troubleshooting](#troubleshooting)

---

## ✅ Prérequis

### Système
- **OS:** Windows 10/11, macOS, ou Linux
- **Espace disque:** 5 GB minimum
- **RAM:** 4 GB minimum

### Logiciels Requis

```bash
# PostgreSQL 12+
# Installation: https://www.postgresql.org/download/

# Python 3.9+
# Installation: https://www.python.org/

# Git (optionnel)
# Installation: https://git-scm.com/
```

### Vérifier Installations

```bash
# PostgreSQL
psql --version
# Output: psql (PostgreSQL) 14.5

# Python
python --version
# Output: Python 3.11.0

# pip
pip --version
# Output: pip 23.0 from ...
```

---

## 🗄️ Installation Base Données

### Étape 1: Créer Base PostgreSQL

```bash
# Connexion à PostgreSQL
psql -U postgres

# Créer base
CREATE DATABASE recruitment_db
  WITH
    ENCODING = 'UTF8'
    LOCALE = 'en_US.UTF-8'
    TEMPLATE = template0;

# Créer utilisateur (optionnel)
CREATE USER bi_user WITH ENCRYPTED PASSWORD 'secure_password';
GRANT ALL PRIVILEGES ON DATABASE recruitment_db TO bi_user;

# Vérifier
\l
```

### Étape 2: Paramètres PostgreSQL Recommandés

```ini
# fichier: postgresql.conf

# Performance
max_connections = 100
shared_buffers = 256MB
effective_cache_size = 1GB
work_mem = 4MB

# Logging
log_statement = 'all'
log_duration = true
log_min_duration_statement = 1000
```

Redémarrer PostgreSQL après modification:

```bash
# Windows
net stop postgresql-14
net start postgresql-14

# macOS/Linux
brew services restart postgresql
# ou
sudo systemctl restart postgresql
```

---

## 📊 Création Tables & Vues

### Structure des Fichiers

```
bi_rh_project/
├── sql_facts_dimensions/
│   ├── dim_time.sql
│   ├── dim_candidate.sql
│   ├── dim_hr.sql
│   ├── dim_job_offer.sql
│   ├── dim_skill.sql
│   ├── fact_candidature.sql
│   └── fact_interview.sql
├── sql_views/
│   ├── v_kpi_candidates_per_offer.sql
│   ├── v_kpi_acceptance_rejection_rate.sql
│   ├── v_kpi_recruitment_lead_time.sql
│   ├── v_kpi_interviews_per_hr.sql
│   ├── v_kpi_top_skills_demanded.sql
│   └── v_kpi_cv_by_domain_and_skill.sql
└── dashboard/
    └── dashboard_rh.py
```

### Étape 3: Créer Dimensions (Ordre Important)

```bash
# 1. Dimension temporelle (indépendante)
psql -U postgres -d recruitment_db -f sql_facts_dimensions/dim_time.sql

# 2. Dimensions sans FK
psql -U postgres -d recruitment_db -f sql_facts_dimensions/dim_candidate.sql
psql -U postgres -d recruitment_db -f sql_facts_dimensions/dim_hr.sql
psql -U postgres -d recruitment_db -f sql_facts_dimensions/dim_job_offer.sql
psql -U postgres -d recruitment_db -f sql_facts_dimensions/dim_skill.sql
```

### Étape 4: Créer Fact Tables

```bash
# 3. Fact tables (dépendent des dimensions)
psql -U postgres -d recruitment_db -f sql_facts_dimensions/fact_candidature.sql
psql -U postgres -d recruitment_db -f sql_facts_dimensions/fact_interview.sql
```

### Étape 5: Créer Vues KPI

```bash
# 4. Vues analytiques
psql -U postgres -d recruitment_db -f sql_views/v_kpi_candidates_per_offer.sql
psql -U postgres -d recruitment_db -f sql_views/v_kpi_acceptance_rejection_rate.sql
psql -U postgres -d recruitment_db -f sql_views/v_kpi_recruitment_lead_time.sql
psql -U postgres -d recruitment_db -f sql_views/v_kpi_interviews_per_hr.sql
psql -U postgres -d recruitment_db -f sql_views/v_kpi_top_skills_demanded.sql
psql -U postgres -d recruitment_db -f sql_views/v_kpi_cv_by_domain_and_skill.sql
```

### Alternative: Script d'Installation Automatique

Créer fichier `install_bi_rh.sh`:

```bash
#!/bin/bash

DB_HOST=${1:-localhost}
DB_PORT=${2:-5432}
DB_USER=${3:-postgres}
DB_NAME=${4:-recruitment_db}

echo "🚀 Installation BI RH..."

# Vérifier connexion
psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -c "SELECT 1" > /dev/null 2>&1
if [ $? -ne 0 ]; then
  echo "❌ Erreur: Impossible de se connecter à PostgreSQL"
  exit 1
fi

# Installation séquentielle
for file in \
  sql_facts_dimensions/dim_time.sql \
  sql_facts_dimensions/dim_candidate.sql \
  sql_facts_dimensions/dim_hr.sql \
  sql_facts_dimensions/dim_job_offer.sql \
  sql_facts_dimensions/dim_skill.sql \
  sql_facts_dimensions/fact_candidature.sql \
  sql_facts_dimensions/fact_interview.sql \
  sql_views/v_kpi_candidates_per_offer.sql \
  sql_views/v_kpi_acceptance_rejection_rate.sql \
  sql_views/v_kpi_recruitment_lead_time.sql \
  sql_views/v_kpi_interviews_per_hr.sql \
  sql_views/v_kpi_top_skills_demanded.sql \
  sql_views/v_kpi_cv_by_domain_and_skill.sql
do
  echo "📦 Installant: $file"
  psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -f "$file"
  if [ $? -ne 0 ]; then
    echo "❌ Erreur lors de l'exécution: $file"
    exit 1
  fi
done

echo "✅ Installation complétée avec succès!"
```

Utilisation:

```bash
chmod +x install_bi_rh.sh
./install_bi_rh.sh localhost 5432 postgres recruitment_db
```

---

## ✅ Vérification Intégrité

### Étape 6: Vérifier Création Tables

```bash
psql -U postgres -d recruitment_db
```

```sql
-- Vérifier dimensions
\dt dim_*
\dt fact_*

-- Vérifier vues
\dv v_kpi_*

-- Compter lignes
SELECT 'dim_time' as table_name, COUNT(*) as count FROM dim_time
UNION ALL
SELECT 'dim_candidate', COUNT(*) FROM dim_candidate
UNION ALL
SELECT 'dim_hr', COUNT(*) FROM dim_hr
UNION ALL
SELECT 'dim_job_offer', COUNT(*) FROM dim_job_offer
UNION ALL
SELECT 'dim_skill', COUNT(*) FROM dim_skill
UNION ALL
SELECT 'fact_candidature', COUNT(*) FROM fact_candidature
UNION ALL
SELECT 'fact_interview', COUNT(*) FROM fact_interview
ORDER BY table_name;
```

### Étape 7: Tests Intégrité Référentielle

```sql
-- Test 1: FKs dans fact_candidature
SELECT COUNT(*) as orphan_records
FROM fact_candidature
WHERE job_offer_id NOT IN (SELECT job_offer_id FROM dim_job_offer)
  OR candidate_id NOT IN (SELECT candidate_id FROM dim_candidate);

-- Test 2: Dates cohérentes
SELECT COUNT(*) as invalid_dates
FROM fact_candidature
WHERE decision_date_id < application_date_id;

-- Test 3: Vérifier vues
SELECT COUNT(*) FROM v_kpi_candidates_per_offer;
SELECT COUNT(*) FROM v_kpi_acceptance_rejection_rate;
SELECT COUNT(*) FROM v_kpi_recruitment_lead_time;
SELECT COUNT(*) FROM v_kpi_interviews_per_hr;
SELECT COUNT(*) FROM v_kpi_top_skills_demanded;
SELECT COUNT(*) FROM v_kpi_cv_by_domain_and_skill;

-- Résultat attendu: aucune erreur
```

---

## 🎨 Déploiement Dashboard

### Étape 8: Installation Environnement Python

```bash
cd dashboard

# Créer virtualenv (recommandé)
python -m venv venv

# Activer virtualenv
# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

# Installer requirements
pip install -r requirements.txt
```

### Étape 9: Configurer Base Données

Éditer `dashboard/.env`:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=recruitment_db
DB_USER=postgres
DB_PASSWORD=password
```

### Étape 10: Lancer Dashboard

```bash
# Windows
streamlit run dashboard_rh.py

# macOS/Linux
streamlit run dashboard_rh.py
```

**Output attendu:**
```
  You can now view your Streamlit app in your browser.

  URL: http://localhost:8501
```

Ouvrir navigateur: **http://localhost:8501**

---

## 🔧 Troubleshooting

### ❌ Problème: "FATAL: Ident authentication failed"

**Solution:**
```bash
# Vérifier pg_hba.conf
# Changer "ident" en "md5" ou "scram-sha-256"

# Windows (trouver postgresql.conf)
C:\Program Files\PostgreSQL\14\data\pg_hba.conf

# Éditer ligne:
# local   all             all                                     md5
```

### ❌ Problème: "database does not exist"

**Solution:**
```bash
# Vérifier base existe
psql -U postgres -l | grep recruitment_db

# Créer base si absent
psql -U postgres -c "CREATE DATABASE recruitment_db;"
```

### ❌ Problème: "Permission denied" sur fichiers .sql

**Solution:**
```bash
# Windows (PowerShell)
icacls sql_facts_dimensions /grant Everyone:F

# Linux
chmod 755 sql_facts_dimensions/*
chmod 644 sql_facts_dimensions/*.sql
```

### ❌ Problème: Dashboard ne se connecte pas

**Symptôme:**
```
streamlit run dashboard_rh.py
Error: Erreur de connexion DB: ...
```

**Solution:**
```bash
# 1. Vérifier PostgreSQL est lancé
psql -U postgres -c "SELECT 1;"

# 2. Tester connexion Python
python -c "
import psycopg2
conn = psycopg2.connect(
    host='localhost',
    database='recruitment_db',
    user='postgres',
    password='password'
)
print('✅ Connexion OK')
"

# 3. Vérifier .env
cat dashboard/.env
```

### ❌ Problème: "pip: command not found"

**Solution:**
```bash
# Windows
python -m pip install -r requirements.txt

# macOS/Linux
python3 -m pip install -r requirements.txt
```

---

## 📊 Checkliste Déploiement

```
☐ PostgreSQL 12+ installé
☐ Python 3.9+ installé
☐ Base recruitment_db créée
☐ Dimensions créées (dim_*)
☐ Facts créées (fact_*)
☐ Vues KPI créées (v_kpi_*)
☐ Tests intégrité réussis (0 erreurs)
☐ Virtualenv créé et activé
☐ requirements.txt installé
☐ .env configuré
☐ Dashboard lancé (http://localhost:8501)
☐ Dashboard affiche données (KPIs visibles)
```

---

## 🔄 Maintenance Régulière

### Backup Base Données

```bash
# Full backup
pg_dump -U postgres -d recruitment_db > backup_$(date +%Y%m%d_%H%M%S).sql

# Restore
psql -U postgres -d recruitment_db < backup_20250116_120000.sql
```

### Vérifier Performance

```bash
# Top requêtes lentes
SELECT query, mean_exec_time, calls
FROM pg_stat_statements
ORDER BY mean_exec_time DESC
LIMIT 10;

# Index usage
SELECT schemaname, tablename, indexname, idx_scan
FROM pg_stat_user_indexes
WHERE idx_scan = 0;
```

### Mettre à Jour Vues

```bash
# Quand données sources changent
REFRESH MATERIALIZED VIEW v_kpi_top_skills_demanded;
```

---

## 📞 Support

**Issues communes:** Voir section Troubleshooting ci-dessus

**Email:** bi-rh@company.com

**Slack:** #bi-rh-support

---

**Version:** 1.0  
**Last Update:** 2025-01-16  
**Status:** Production Ready
