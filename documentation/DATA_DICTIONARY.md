# 📚 Dictionnaire de Données - BI RH

## Vue Globale

```
SOURCES OPÉRATIONNELLES                DONNÉES ANALYTIQUES
├── candidate.table          ──→       ├── dim_candidate
├── hr.table                 ──→       ├── dim_hr
├── joboffer.table           ──→       ├── dim_job_offer
├── jobofferapplication      ──→       ├── fact_candidature
├── interview                ──→       ├── fact_interview
├── skill.table              ──→       ├── dim_skill
└── domain.table             ──→       └── dim_time
```

---

## FACT TABLES (Métriques)

### 📋 fact_candidature

| Colonne | Type | Longueur | Nullable | Clé | Description |
|---------|------|----------|----------|-----|-------------|
| candidature_id | BIGSERIAL | 8 | NON | PK | Identifiant unique candidature |
| job_offer_id | INTEGER | 4 | NON | FK | Référence offre d'emploi |
| candidate_id | INTEGER | 4 | NON | FK | Référence candidat |
| hr_id | INTEGER | 4 | OUI | FK | Référence RH assigné |
| application_date_id | VARCHAR | 10 | OUI | FK | Référence date application |
| decision_date_id | VARCHAR | 10 | OUI | FK | Référence date décision |
| status | VARCHAR | 50 | OUI | - | Statut: applied, interview, accepted, rejected |
| application_source | VARCHAR | 100 | OUI | - | Source: LinkedIn, Website, Referral |
| cv_match_score | NUMERIC | 5,2 | OUI | - | Score matching 0-100 |
| interview_passed | BOOLEAN | 1 | OUI | - | Résultat entretien |
| created_at | TIMESTAMP | - | NON | - | Date création ligne |
| updated_at | TIMESTAMP | - | NON | - | Date dernière mise à jour |

**Grain:** 1 ligne = 1 candidature à 1 offre

**Primary Key:** `candidature_id`

**Foreign Keys:**
- `job_offer_id` → `dim_job_offer.job_offer_id`
- `candidate_id` → `dim_candidate.candidate_id`
- `hr_id` → `dim_hr.hr_id`
- `application_date_id` → `dim_time.date_key`
- `decision_date_id` → `dim_time.date_key`

**Indexes:**
- `idx_fact_candidature_job_offer (job_offer_id)`
- `idx_fact_candidature_candidate (candidate_id)`
- `idx_fact_candidature_application_date (application_date_id)`
- `idx_fact_candidature_status (status)`

**Statistiques:**
- Volumétrie estimée: 10,000 - 50,000 lignes/mois
- Growth rate: +5-10% mensuel
- Partitioning: Optional par date application

---

### 🎤 fact_interview

| Colonne | Type | Longueur | Nullable | Clé | Description |
|---------|------|----------|----------|-----|-------------|
| interview_fact_id | BIGSERIAL | 8 | NON | PK | Identifiant unique entretien |
| interview_id | INTEGER | 4 | OUI | - | ID source entretien |
| candidate_id | INTEGER | 4 | NON | FK | Référence candidat |
| hr_id | INTEGER | 4 | OUI | FK | RH ayant conduit entretien |
| job_offer_id | INTEGER | 4 | OUI | FK | Offre pour laquelle entretien |
| interview_date_id | VARCHAR | 10 | OUI | FK | Date entretien |
| interview_type | VARCHAR | 100 | OUI | - | Type: Technical, HR, Final, Phone |
| interview_result | VARCHAR | 50 | OUI | - | Résultat: passed, failed, pending |
| interviewer_feedback_score | NUMERIC | 3,1 | OUI | - | Score feedback 0-10 |
| interview_duration_minutes | INTEGER | 4 | OUI | - | Durée en minutes |
| scheduled_at | TIMESTAMP | - | OUI | - | Date/heure planifiée |
| completed_at | TIMESTAMP | - | OUI | - | Date/heure complétée |
| created_at | TIMESTAMP | - | NON | - | Date création |

**Grain:** 1 ligne = 1 entretien

**Primary Key:** `interview_fact_id`

**Foreign Keys:**
- `candidate_id` → `dim_candidate.candidate_id`
- `hr_id` → `dim_hr.hr_id`
- `job_offer_id` → `dim_job_offer.job_offer_id`
- `interview_date_id` → `dim_time.date_key`

**Indexes:**
- `idx_fact_interview_date (interview_date_id)`
- `idx_fact_interview_hr (hr_id)`
- `idx_fact_interview_candidate (candidate_id)`

---

## DIMENSION TABLES (Attributes)

### 👤 dim_candidate

| Colonne | Type | Longueur | Nullable | Clé | Description |
|---------|------|----------|----------|-----|-------------|
| candidate_id | INTEGER | 4 | NON | PK | Identifiant candidat |
| candidate_name | VARCHAR | 255 | OUI | - | Nom complet candidat |
| email | VARCHAR | 255 | OUI | - | Email candidat |
| phone | VARCHAR | 20 | OUI | - | Téléphone candidat |
| top_domain | VARCHAR | 100 | OUI | - | Domaine principal |
| years_experience | INTEGER | 4 | OUI | - | Années expérience totales |
| total_skills | INTEGER | 4 | OUI | - | Nombre skills déclarées |
| candidate_status | VARCHAR | 50 | OUI | - | active, inactive, hired, rejected |
| created_at | TIMESTAMP | - | NON | - | Date création profil |
| updated_at | TIMESTAMP | - | NON | - | Date dernière MAJ |

**Grain:** 1 ligne = 1 candidat unique

**Primary Key:** `candidate_id`

**SCD Type:** Type 1 (mise à jour directe)

**Source:** `candidate` table opérationnelle

---

### 👔 dim_hr

| Colonne | Type | Longueur | Nullable | Clé | Description |
|---------|------|----------|----------|-----|-------------|
| hr_id | INTEGER | 4 | NON | PK | Identifiant HR |
| hr_name | VARCHAR | 255 | OUI | - | Nom complet HR |
| email | VARCHAR | 255 | OUI | - | Email HR |
| department | VARCHAR | 100 | NON | - | Département: HR, Recruiting, etc |
| role | VARCHAR | 100 | OUI | - | Rôle: Recruiter, Manager, Director |
| is_active | BOOLEAN | 1 | NON | - | TRUE si actif |
| created_at | TIMESTAMP | - | NON | - | Date création |
| updated_at | TIMESTAMP | - | NON | - | Date dernière MAJ |

**Grain:** 1 ligne = 1 RH unique

**Primary Key:** `hr_id`

**SCD Type:** Type 1

---

### 📢 dim_job_offer

| Colonne | Type | Longueur | Nullable | Clé | Description |
|---------|------|----------|----------|-----|-------------|
| job_offer_id | INTEGER | 4 | NON | PK | Identifiant offre |
| job_title | VARCHAR | 255 | NON | - | Titre du poste |
| job_position | VARCHAR | 255 | OUI | - | Position organisationnelle |
| job_description | TEXT | - | OUI | - | Description complète |
| required_skills | TEXT[] | - | OUI | - | Array skill IDs requis |
| primary_domain | VARCHAR | 100 | OUI | - | Domaine principal |
| salary_range | VARCHAR | 100 | OUI | - | Plage salariale |
| location | VARCHAR | 255 | OUI | - | Localisation géographique |
| job_status | VARCHAR | 50 | NON | - | open, closed, filled, archived |
| experience_level | VARCHAR | 50 | OUI | - | junior, mid, senior, expert |
| created_at | TIMESTAMP | - | NON | - | Date publication |
| closed_at | TIMESTAMP | - | OUI | - | Date fermeture |
| updated_at | TIMESTAMP | - | NON | - | Date dernière MAJ |

**Grain:** 1 ligne = 1 offre unique

**Primary Key:** `job_offer_id`

**Indexes:**
- `idx_dim_job_offer_status`
- `idx_dim_job_offer_created`

---

### 🛠️ dim_skill

| Colonne | Type | Longueur | Nullable | Clé | Description |
|---------|------|----------|----------|-----|-------------|
| skill_id | INTEGER | 4 | NON | PK | Identifiant compétence |
| skill_name | VARCHAR | 255 | NON | - | Nom compétence |
| domain_id | INTEGER | 4 | OUI | FK | Domaine parent |
| domain_name | VARCHAR | 255 | OUI | - | Nom domaine (dénormalisé) |
| skill_category | VARCHAR | 100 | OUI | - | Technical, Soft, Language |
| is_active | BOOLEAN | 1 | NON | - | TRUE si active |
| created_at | TIMESTAMP | - | NON | - | Date création |

**Grain:** 1 ligne = 1 compétence unique

**Primary Key:** `skill_id`

**SCD Type:** Type 0 (immutable)

**Indexes:**
- `idx_dim_skill_domain`
- `idx_dim_skill_category`

---

### 📅 dim_time

| Colonne | Type | Longueur | Nullable | Clé | Description |
|---------|------|----------|----------|-----|-------------|
| date_key | VARCHAR | 10 | NON | PK | Format YYYY-MM-DD |
| date_day | DATE | - | NON | - | Date complète |
| year | INTEGER | 4 | NON | - | Année (YYYY) |
| month | INTEGER | 4 | NON | - | Mois (1-12) |
| day | INTEGER | 4 | NON | - | Jour du mois (1-31) |
| quarter | INTEGER | 4 | NON | - | Trimestre (1-4) |
| week | INTEGER | 4 | NON | - | Semaine de l'année (1-52) |
| day_of_week | INTEGER | 4 | NON | - | Jour de la semaine (0=Sun, 6=Sat) |
| day_name | VARCHAR | 20 | NON | - | Nom jour (Monday, Tuesday...) |
| month_name | VARCHAR | 20 | NON | - | Nom mois (January, February...) |
| quarter_name | VARCHAR | 3 | NON | - | Q1, Q2, Q3, Q4 |
| is_weekend | BOOLEAN | 1 | NON | - | TRUE si samedi/dimanche |
| is_holiday | BOOLEAN | 1 | NON | - | TRUE si jour férié (France) |
| season | VARCHAR | 20 | OUI | - | Winter, Spring, Summer, Fall |
| created_at | TIMESTAMP | - | NON | - | Date création |

**Grain:** 1 ligne = 1 jour

**Primary Key:** `date_key`

**Coverage:** 2023-01-01 à 2025-12-31

**SCD Type:** Type 0 (immutable)

**Size:** ~1095 rows (3 ans)

---

## VUES KPI

### v_kpi_candidates_per_offer

**Type:** Agrégation de faits

**Grain:** Offre × Statut

**Colonnes clés:**
- `job_offer_id`: Offre
- `total_applications`: COUNT(joa.id)
- `unique_candidates`: COUNT(DISTINCT joa.candidate_id)
- `acceptance_rate`: COUNT(*) FILTER (status='accepted') / total

**Utilisation:** Dashboard - Top offres

---

### v_kpi_acceptance_rejection_rate

**Type:** KPI avec calculs

**Grain:** Offre

**Formules:**
```
acceptance_rate = (accepted / total) * 100
rejection_rate = (rejected / total) * 100
pending_rate = (pending / total) * 100
```

**Target:** acceptance_rate > 50%

---

### v_kpi_recruitment_lead_time

**Type:** Métrique temporelle

**Grain:** Offre × Statut

**Formule:**
```
lead_time_days = EXTRACT(DAY FROM (max(updated_at) - created_at))
```

**SLA:** < 30 jours

---

### v_kpi_interviews_per_hr

**Type:** Charge de travail

**Grain:** RH × Date × Type

**Agrégations:**
- `total_interviews`: COUNT(i.id)
- `avg_interviews_per_day`: AVG par RH
- `interview_month`: Agrégation mensuelle

---

### v_kpi_top_skills_demanded

**Type:** Market intelligence

**Grain:** Skill × Domain

**Mesures:**
- `job_offers_count`: Offres demandant
- `candidates_with_skill`: CV possédant
- `acceptance_rate_for_skill`: Taux de matching

---

### v_kpi_cv_by_domain_and_skill

**Type:** Matrice sourcing

**Grain:** Domain × Skill

**Usage:** Identifier pénuries/surplus compétences

---

## CONVENTIONS & STANDARDS

### Naming

```
Tables de faits:     fact_{business_object}
Tables dimensions:   dim_{business_object}
Vues KPI:           v_kpi_{metric_name}
Foreign Keys:       {table_name}_id
Indexes:            idx_{table}_{column}
```

### Types de Données

```
IDs:                INTEGER (32-bit) ou BIGSERIAL
Dates:              DATE ou VARCHAR(YYYY-MM-DD) pour dim_time
Timestamps:         TIMESTAMP
Scores/Percentages: NUMERIC(5,2)
Booléens:           BOOLEAN
Textes:             VARCHAR(n) avec limite sensible
```

### Performance

**Indexes critiques:**
- FKs dans fact tables
- Colonnes de filtrage fréquentes (status, date)
- Colonnes d'agrégation (COUNT, SUM)

**Partitioning (futur):**
- fact_candidature par date_application (mensuellement)
- fact_interview par interview_date_id (trimestriellement)

---

## QUALITÉ DONNÉES

### Contrôles à Implémenter

```sql
-- Unicité clés
SELECT COUNT(*) - COUNT(DISTINCT candidate_id) AS duplicates
FROM dim_candidate;

-- Intégrité référentielle
SELECT COUNT(*) FROM fact_candidature
WHERE job_offer_id NOT IN (SELECT job_offer_id FROM dim_job_offer);

-- Complétude
SELECT COUNT(*) FROM fact_candidature WHERE status IS NULL;

-- Cohérence
SELECT COUNT(*) FROM fact_candidature
WHERE decision_date_id < application_date_id;
```

---

**Version:** 1.0  
**Last Update:** 2025-01-16  
**Reviewer:** BI Engineer RH
