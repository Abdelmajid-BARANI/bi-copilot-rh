# 📊 BI RH - Phase 1 Documentation

## 📋 Table des Matières

1. [Vue d'ensemble](#vue-densemble)
2. [Architecture & Schéma BI](#architecture--schéma-bi)
3. [Vues SQL KPI](#vues-sql-kpi)
4. [Schéma en Étoile](#schéma-en-étoile)
5. [KPI Définitions](#kpi-définitions)
6. [Dashboard Streamlit](#dashboard-streamlit)
7. [Guide de déploiement](#guide-de-déploiement)

---

## Vue d'ensemble

**Objectif:** Mettre en place une Business Intelligence RH classique basée sur SQL pour suivre les performances du recrutement et l'activité RH.

**Périmètre:**
- ✅ 6 Vues SQL KPI documentées
- ✅ Schéma en étoile avec 3 fact tables + 5 dimensions
- ✅ Dashboard Streamlit interactif
- ✅ Dictionnaire de données complet

**Données sources:**
- Tables RH existantes: `joboffer`, `jobofferapplication`, `interview`, `candidateinterview`, `candidate`, `hr`, `skill`, `domain`, `cv`, `profile*`

---

## Architecture & Schéma BI

### 🌟 Modèle en Étoile (Star Schema)

```
                        ┌─────────────────┐
                        │    DIM_TIME     │
                        │   (Date Dim)    │
                        └────────┬────────┘
                                 │
        ┌────────────────────────┼────────────────────────┐
        │                        │                        │
   ┌────▼──────────┐    ┌────────▼────────┐    ┌─────────▼──────┐
   │ FACT_CANDIDATURE │ │ FACT_INTERVIEW  │    │ FACT_ACTIVITY  │
   │   (Candidatures) │ │  (Entretiens)   │    │  (Logs/Actions)│
   └────┬──────────┘    └────────┬────────┘    └────────────────┘
        │                        │
   ┌────┴────────────┬───────────┴─────────┬──────────────┬──────────────┐
   │                 │                     │              │              │
┌──▼──────┐  ┌───────▼──────┐  ┌──────────▼───┐  ┌───────▼───┐  ┌──────▼────┐
│DIM_CANDIDATE│DIM_JOB_OFFER│  │DIM_HR        │  │DIM_SKILL  │  │DIM_DOMAIN │
│(Candidats)  │(Offres)     │  │(Recruteurs)  │  │(Compétence)   │(Domaines) │
└─────────────┘─────────────┘  └──────────────┘  └───────────┘  └───────────┘
```

### Grain (Granularité)

| Table | Grain | Exemple |
|-------|-------|---------|
| **fact_candidature** | Candidat × Offre | 1 ligne = 1 candidature |
| **fact_interview** | Entretien unique | 1 ligne = 1 entretien réalisé |
| **fact_activity** | Action × Timestamp | 1 ligne = 1 log action |

### Justification du Schéma en Étoile

✅ **Avantages:**
- **Performance:** Requêtes analytiques rapides (jointures simples)
- **Maintenance:** Dimensions stables, faciles à mettre à jour
- **Compréhension:** Modèle intuitif pour les utilisateurs métier
- **Scalabilité:** Faits et dimensions découplés

❌ **Inconvénients:**
- Dénormalisation partielle (redondance acceptable)
- Plus d'espace disque vs base opérationnelle

---

## Vues SQL KPI

### 1. `v_kpi_candidates_per_offer`

**Objectif:** Nombre de candidats par offre avec statuts.

**Grain:** Offre × Statut candidature

**SQL Location:** `sql_views/v_kpi_candidates_per_offer.sql`

**Colonnes clés:**
```
job_offer_id         : Identifiant unique offre
job_title            : Titre du poste
total_applications   : Total candidatures (tous statuts)
unique_candidates    : Nombre candidats distincts
acceptance_rate      : % acceptés
```

**Cas d'usage:**
- Identifier les offres populaires
- Analyser l'attractivité par poste
- Comparer volume candidatures vs budget

**Exemple requête:**
```sql
SELECT job_title, total_applications, unique_candidates
FROM v_kpi_candidates_per_offer
WHERE total_applications > 10
ORDER BY total_applications DESC;
```

---

### 2. `v_kpi_acceptance_rejection_rate`

**Objectif:** Taux acceptation/rejet par offre.

**Grain:** Offre

**SQL Location:** `sql_views/v_kpi_acceptance_rejection_rate.sql`

**KPI Definitions:**
- **Acceptance Rate** = (Accepted / Total) × 100
- **Rejection Rate** = (Rejected / Total) × 100
- **Pending Rate** = (Pending / Total) × 100

**Interprétation:**
- 🟢 Acceptance Rate > 60% : Excellent
- 🟡 40-60% : Bon
- 🔴 < 40% : À investiguer

**Cas d'usage:**
- Mesurer performance recrutement
- Identifier offres avec faible conversion
- Benchmark inter-équipes

---

### 3. `v_kpi_recruitment_lead_time`

**Objectif:** Délai moyen de recrutement (création offre → décision).

**Grain:** Offre × Statut

**SQL Location:** `sql_views/v_kpi_recruitment_lead_time.sql`

**Formule:**
```
Lead Time (jours) = DATE(last_decision) - DATE(offer_created)
Avg Lead Time = AVG(Lead Time) par offre ou par statut
```

**SLA Cible:**
- ✅ < 30 jours : Excellent
- ⚠️ 30-45 jours : Acceptable
- ❌ > 45 jours : Amélioration requise

**Cas d'usage:**
- Identifier goulots d'étranglement
- Mesurer efficacité process recrutement
- Projections time-to-fill

---

### 4. `v_kpi_interviews_per_hr`

**Objectif:** Charge de travail RH (entretiens par RH).

**Grain:** RH × Date × Type entretien

**SQL Location:** `sql_views/v_kpi_interviews_per_hr.sql`

**Colonnes:**
```
hr_id                    : Identifiant RH
hr_name                  : Nom complet
interview_date           : Date entretien
total_interviews         : Nombre ce jour
interview_type           : Entretien technique/RH/etc
avg_interviews_per_day   : Moyenne par jour
```

**Alertes:**
- 🔴 > 10 entretiens/jour = Surcharge
- 🟡 8-10 = Normal
- 🟢 < 8 = Sous-utilisé

**Cas d'usage:**
- Équilibrer charge RH
- Identifier blocages
- Planifier ressources

---

### 5. `v_kpi_top_skills_demanded`

**Objectif:** Compétences les plus demandées (market intelligence).

**Grain:** Skill × Domain

**SQL Location:** `sql_views/v_kpi_top_skills_demanded.sql`

**Colonnes:**
```
skill_name              : Nom compétence
job_offers_count        : Nombre offres demandant
candidates_with_skill   : Nombre CV avec skill
acceptance_rate_by_skill : Taux acceptation candidats
```

**Business Value:**
- 📊 Stratégie sourcing/reskilling
- 💼 Orientation formation équipe
- 📈 Pricing/positioning marché

---

### 6. `v_kpi_cv_by_domain_and_skill`

**Objectif:** Offre de candidats par domaine et compétence.

**Grain:** Domain × Skill

**SQL Location:** `sql_views/v_kpi_cv_by_domain_and_skill.sql`

**Matrice Sourcing:**
```
            Python  Java  Docker  Kubernetes
Finance       12     8      2        1
Tech         150    145    120      110
HR            3      0      0        0
```

**Cas d'usage:**
- Identifier pénuries compétences
- Ajuster sourcing par domaine
- Analyser complémentarité CV

---

## Schéma en Étoile

### Fact Tables

#### `fact_candidature`

```sql
CREATE TABLE fact_candidature (
    candidature_id BIGSERIAL PRIMARY KEY,
    job_offer_id INTEGER NOT NULL,        -- FK → dim_job_offer
    candidate_id INTEGER NOT NULL,         -- FK → dim_candidate
    hr_id INTEGER,                         -- FK → dim_hr
    application_date_id VARCHAR(10),       -- FK → dim_time
    decision_date_id VARCHAR(10),          -- FK → dim_time
    status VARCHAR(50),                    -- applied|interview|accepted|rejected
    application_source VARCHAR(100),
    cv_match_score NUMERIC(5,2),          -- 0-100 score
    interview_passed BOOLEAN,
    created_at TIMESTAMP DEFAULT NOW()
);
```

**Grain:** Une ligne par candidature = candidat + offre

#### `fact_interview`

```sql
CREATE TABLE fact_interview (
    interview_fact_id BIGSERIAL PRIMARY KEY,
    interview_id INTEGER,                  -- ID source
    candidate_id INTEGER NOT NULL,         -- FK → dim_candidate
    hr_id INTEGER,                         -- FK → dim_hr
    job_offer_id INTEGER,                  -- FK → dim_job_offer
    interview_date_id VARCHAR(10),         -- FK → dim_time
    interview_type VARCHAR(100),           -- Technical|HR|Final
    interview_result VARCHAR(50),          -- passed|failed|pending
    interviewer_feedback_score NUMERIC(3,1), -- 0-10
    interview_duration_minutes INTEGER,
    created_at TIMESTAMP DEFAULT NOW()
);
```

**Grain:** Une ligne par entretien

### Dimension Tables

#### `dim_time` (Date Dimension)

```sql
date_key          VARCHAR(10) PRIMARY KEY    -- YYYY-MM-DD
date_day          DATE
year              INTEGER
month             INTEGER
day               INTEGER
quarter           INTEGER
week              INTEGER
day_of_week       INTEGER
is_weekend        BOOLEAN
is_holiday        BOOLEAN
season            VARCHAR(20)                -- Winter|Spring|Summer|Fall
```

**Couverture:** 2023-01-01 à 2025-12-31 (1095 jours)

#### `dim_candidate`

```sql
candidate_id      INTEGER PRIMARY KEY        -- Source candidate.id
candidate_name    VARCHAR(255)
email             VARCHAR(255)
phone             VARCHAR(20)
top_domain        VARCHAR(100)
years_experience  INTEGER
total_skills      INTEGER
candidate_status  VARCHAR(50)
created_at        TIMESTAMP
```

#### `dim_hr`

```sql
hr_id             INTEGER PRIMARY KEY
hr_name           VARCHAR(255)
email             VARCHAR(255)
department        VARCHAR(100)
role              VARCHAR(100)               -- Recruiter|Manager|Director
is_active         BOOLEAN DEFAULT TRUE
```

#### `dim_job_offer`

```sql
job_offer_id      INTEGER PRIMARY KEY
job_title         VARCHAR(255)
job_position      VARCHAR(255)
required_skills   TEXT[]                     -- Array de skill IDs
primary_domain    VARCHAR(100)
salary_range      VARCHAR(100)
location          VARCHAR(255)
job_status        VARCHAR(50)                -- open|closed|filled
experience_level  VARCHAR(50)
created_at        TIMESTAMP
closed_at         TIMESTAMP
```

#### `dim_skill`

```sql
skill_id          INTEGER PRIMARY KEY
skill_name        VARCHAR(255)
domain_id         INTEGER                    -- FK → domain
domain_name       VARCHAR(255)
skill_category    VARCHAR(100)               -- Technical|Soft|Language
is_active         BOOLEAN DEFAULT TRUE
```

---

## KPI Définitions

| KPI | Formule | Target | Fréquence |
|-----|---------|--------|-----------|
| **Candidates/Offer** | COUNT(DISTINCT candidate) | 15-50 | Mensuel |
| **Acceptance Rate** | (Accepted/Total) × 100 | > 50% | Hebdo |
| **Lead Time** | Days(decision - creation) | < 30j | Mensuel |
| **Interviews/HR** | COUNT(interview) per HR | 5-8/day | Quotidien |
| **Top Skills** | COUNT(offer) by skill | - | Mensuel |
| **CV/Domain** | COUNT(cv) by domain | - | Mensuel |

---

## Dashboard Streamlit

### Installation

```bash
cd dashboard
pip install -r requirements.txt
```

### Configuration

Éditer `.env`:
```
DB_HOST=localhost
DB_PORT=5432
DB_NAME=recruitment_db
DB_USER=postgres
DB_PASSWORD=password
```

### Lancement

```bash
streamlit run dashboard_rh.py
```

### Sections Dashboard

1. **🎯 KPIs Globaux** (4 cards)
   - Total Candidats
   - Offres Ouvertes
   - Taux Acceptation Moyen
   - Délai Moyen

2. **📈 Pipeline Recrutement** (2 charts)
   - Top 10 Offres
   - Acceptation vs Rejet

3. **👥 Charge RH** (2 charts)
   - Entretiens par RH
   - Distribution Délais

4. **🛠️ Compétences** (2 charts)
   - Top 15 Skills
   - CV par Domaine

5. **📋 Data Tables** (4 tabs)
   - Offres
   - Candidats
   - Entretiens
   - Compétences

---

## Guide de Déploiement

### 1️⃣ Préparation Base Données

```bash
# Créer base et schémas
psql -U postgres -d recruitment_db -f sql_facts_dimensions/dim_time.sql
psql -U postgres -d recruitment_db -f sql_facts_dimensions/dim_candidate.sql
psql -U postgres -d recruitment_db -f sql_facts_dimensions/dim_hr.sql
psql -U postgres -d recruitment_db -f sql_facts_dimensions/dim_job_offer.sql
psql -U postgres -d recruitment_db -f sql_facts_dimensions/dim_skill.sql
psql -U postgres -d recruitment_db -f sql_facts_dimensions/fact_candidature.sql
psql -U postgres -d recruitment_db -f sql_facts_dimensions/fact_interview.sql

# Créer vues KPI
psql -U postgres -d recruitment_db -f sql_views/v_kpi_candidates_per_offer.sql
psql -U postgres -d recruitment_db -f sql_views/v_kpi_acceptance_rejection_rate.sql
psql -U postgres -d recruitment_db -f sql_views/v_kpi_recruitment_lead_time.sql
psql -U postgres -d recruitment_db -f sql_views/v_kpi_interviews_per_hr.sql
psql -U postgres -d recruitment_db -f sql_views/v_kpi_top_skills_demanded.sql
psql -U postgres -d recruitment_db -f sql_views/v_kpi_cv_by_domain_and_skill.sql
```

### 2️⃣ Vérifier Intégrité Données

```sql
-- Vérifier vues
SELECT * FROM v_kpi_candidates_per_offer LIMIT 10;
SELECT * FROM v_kpi_acceptance_rejection_rate LIMIT 10;

-- Vérifier dimensions
SELECT COUNT(*) as dim_time_count FROM dim_time;
SELECT COUNT(*) as candidates_count FROM dim_candidate;
SELECT COUNT(*) as skills_count FROM dim_skill;

-- Vérifier facts
SELECT COUNT(*) as candidatures_count FROM fact_candidature;
SELECT COUNT(*) as interviews_count FROM fact_interview;
```

### 3️⃣ Déployer Dashboard

```bash
cd dashboard
streamlit run dashboard_rh.py --server.port 8501
```

### 4️⃣ Accès Dashboard

```
http://localhost:8501
```

---

## Bonnes Pratiques SQL

### ✅ Standards Respectés

1. **Naming Convention:**
   - Tables: `fact_*`, `dim_*`
   - Vues: `v_kpi_*`
   - FKs: `*_id`

2. **Commentaires:**
   - Header avec description
   - Grain clairement défini
   - Cas d'usage documentés

3. **Performance:**
   - Indexes sur FKs
   - Agrégations optimisées
   - LIMIT sur vues volumineuses

4. **Maintenabilité:**
   - Code formaté
   - Logique métier explicite
   - Agrégations testées

---

## Dictionnaire de Données Complet

### Faits (Measures)

| Colonne | Type | Description | Grain |
|---------|------|-------------|-------|
| total_applications | INT | Nombre total candidatures | Offre |
| acceptance_rate | NUMERIC | % acceptés | Offre |
| lead_time_days | INT | Jours création → décision | Offre |
| total_interviews | INT | Nombre entretiens | RH × Date |
| job_offers_count | INT | Nombre offres | Skill |
| cv_match_score | NUMERIC | Score matching CV 0-100 | Candidature |

### Dimensions (Attributes)

| Colonne | Table | Description |
|---------|-------|-------------|
| job_title | dim_job_offer | Titre poste |
| hr_name | dim_hr | Nom recruteur |
| skill_name | dim_skill | Nom compétence |
| interview_type | fact_interview | Type entretien |
| candidate_status | dim_candidate | Statut candidat |

---

## Support & Maintenance

- **Questions:** Contactez bi-rh@company.com
- **Bugs:** Créez issue en incluant logs/queries
- **Améliorations:** Proposez via pull request

---

**Last Update:** 2025-01-16  
**Version:** 1.0  
**Status:** Production Ready
