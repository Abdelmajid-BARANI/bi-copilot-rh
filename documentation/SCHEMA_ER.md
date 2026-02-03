# 📐 Schéma ER Logique - BI RH

## Modèle Entité-Relation Textuel

```
╔════════════════════════════════════════════════════════════════════╗
║                   SCHÉMA EN ÉTOILE - BI RH                        ║
╚════════════════════════════════════════════════════════════════════╝

                        ┌──────────────────┐
                        │    DIM_TIME      │
                        ├──────────────────┤
                        │ date_key (PK)    │
                        │ date_day         │
                        │ year, month, day │
                        │ quarter, week    │
                        │ is_weekend       │
                        │ season           │
                        └────────┬─────────┘
                                 │
         ┌───────────────────────┼───────────────────────┐
         │                       │                       │
   ┌─────▼──────────────┐   ┌────▼──────────────┐  ┌────▼───────────┐
   │ FACT_CANDIDATURE   │   │ FACT_INTERVIEW    │  │ DIM_CANDIDATE  │
   ├────────────────────┤   ├───────────────────┤  ├────────────────┤
   │ candidature_id (PK)│   │ interview_id (PK) │  │ candidate_id(PK)
   │ job_offer_id (FK)  │◄──┤ candidate_id (FK) ├─►│ candidate_name │
   │ candidate_id (FK)  ├──►├ hr_id (FK)        │  │ email          │
   │ hr_id (FK)         │   │ job_offer_id(FK)  │  │ top_domain     │
   │ application_date(FK)   │ interview_date(FK)│  │ years_exp      │
   │ decision_date (FK) │   │ interview_type    │  │ total_skills   │
   │ status             │   │ interview_result  │  └────────────────┘
   │ cv_match_score     │   │ feedback_score    │
   │ interview_passed   │   │ duration_minutes  │
   └────┬──────────────┬┘   └────┬─────────────┘
        │              │         │
   ┌────▼──────────────▼┐  ┌─────▼──────────────┐
   │  DIM_JOB_OFFER     │  │     DIM_HR         │
   ├────────────────────┤  ├────────────────────┤
   │job_offer_id (PK)   │  │ hr_id (PK)         │
   │ job_title          │  │ hr_name            │
   │ job_position       │  │ email              │
   │ required_skills[]  │  │ department         │
   │ primary_domain     │  │ role               │
   │ salary_range       │  │ is_active          │
   │ location           │  └────────────────────┘
   │ job_status         │
   │ experience_level   │
   └────┬───────────────┘
        │
   ┌────▼──────────────┐
   │    DIM_SKILL       │
   ├────────────────────┤
   │ skill_id (PK)      │
   │ skill_name         │
   │ domain_id (FK)     │
   │ domain_name        │
   │ skill_category     │
   │ is_active          │
   └────────────────────┘
```

---

## Description des Relations

### 1️⃣ FACT_CANDIDATURE → DIM_CANDIDATE
**Type:** Many-to-One  
**Cardinalité:** * (fact) : 1 (dim)  
**Description:** Chaque candidature est faite par UN candidat

### 2️⃣ FACT_CANDIDATURE → DIM_JOB_OFFER
**Type:** Many-to-One  
**Cardinalité:** * (fact) : 1 (dim)  
**Description:** Chaque candidature est pour UNE offre

### 3️⃣ FACT_CANDIDATURE → DIM_HR
**Type:** Many-to-One (optionnelle)  
**Cardinalité:** * : 1  
**Description:** Candidature peut être assignée à UN RH

### 4️⃣ FACT_CANDIDATURE → DIM_TIME (application_date)
**Type:** Many-to-One  
**Cardinalité:** * : 1  
**Description:** Chaque candidature a UN jour d'application

### 5️⃣ FACT_CANDIDATURE → DIM_TIME (decision_date)
**Type:** Many-to-One (optionnelle)  
**Cardinalité:** * : 1  
**Description:** Candidature a UN jour de décision (si décision)

### 6️⃣ FACT_INTERVIEW → DIM_CANDIDATE
**Type:** Many-to-One  
**Cardinalité:** * : 1  
**Description:** Chaque entretien est avec UN candidat

### 7️⃣ FACT_INTERVIEW → DIM_HR
**Type:** Many-to-One  
**Cardinalité:** * : 1  
**Description:** Chaque entretien est conduit par UN RH

### 8️⃣ FACT_INTERVIEW → DIM_JOB_OFFER
**Type:** Many-to-One (optionnelle)  
**Cardinalité:** * : 1  
**Description:** Entretien peut être pour UNE offre

### 9️⃣ FACT_INTERVIEW → DIM_TIME
**Type:** Many-to-One  
**Cardinalité:** * : 1  
**Description:** Chaque entretien a UN jour

### 1️⃣0️⃣ DIM_JOB_OFFER ← DIM_SKILL (array)
**Type:** Many-to-Many (via array TEXT[])  
**Description:** Offre peut demander PLUSIEURS skills

### 1️⃣1️⃣ DIM_SKILL → Domain (implicite)
**Type:** Many-to-One  
**Description:** Skill appartient à UN domaine

---

## Grain Analytique

| Table | Grain | Exemple |
|-------|-------|---------|
| **fact_candidature** | Candidat × Offre | Candidat #123 + Offre #456 = 1 ligne |
| **fact_interview** | Entretien unique | Entretien #789 = 1 ligne |
| **dim_candidate** | Candidat unique | Candidat #123 = 1 ligne |
| **dim_job_offer** | Offre unique | Offre #456 = 1 ligne |
| **dim_hr** | RH unique | RH #111 = 1 ligne |
| **dim_time** | Jour unique | 2025-01-16 = 1 ligne |
| **dim_skill** | Compétence unique | Skill #222 = 1 ligne |

---

## Attributes Clés

### Measures (Faits Numériques)

```
fact_candidature:
  ✓ cv_match_score (0-100)
  ✓ interview_passed (BOOLEAN)
  ✓ COUNT(*) → nombre candidatures

fact_interview:
  ✓ interviewer_feedback_score (0-10)
  ✓ interview_duration_minutes
  ✓ interview_result (dimension dégenérée)
```

### Dimensions Text

```
dim_candidate:
  ✓ candidate_name (VARCHAR 255)
  ✓ email
  ✓ top_domain

dim_job_offer:
  ✓ job_title
  ✓ job_position
  ✓ job_status (categorie: open, closed, filled)
  ✓ experience_level (categorie: junior, mid, senior, expert)

dim_hr:
  ✓ hr_name
  ✓ role (categorie: Recruiter, Manager, Director)

dim_skill:
  ✓ skill_name
  ✓ skill_category (categorie: Technical, Soft, Language)

dim_time:
  ✓ day_name (categorie)
  ✓ month_name (categorie)
  ✓ season (categorie)
  ✓ is_weekend (BOOLEAN flag)
```

---

## Chemins Analytiques Principaux

### 🔍 Analyse 1: Pipeline Recrutement par Offre

```
DIM_JOB_OFFER ◄── FACT_CANDIDATURE ──► DIM_CANDIDATE
                        │
                    DIM_TIME
                        │
Requête exemple:
SELECT 
  jo.job_title,
  COUNT(*) as total_candidatures,
  COUNT(DISTINCT fc.candidate_id) as unique_candidates,
  SUM(CASE WHEN fc.status='accepted' THEN 1 ELSE 0 END) as acceptances
FROM fact_candidature fc
JOIN dim_job_offer jo ON fc.job_offer_id = jo.job_offer_id
GROUP BY jo.job_title
```

### 🔍 Analyse 2: Charge RH par Période

```
DIM_HR ◄── FACT_INTERVIEW ──► DIM_TIME
                ▲
            DIM_CANDIDATE
                
Requête exemple:
SELECT 
  dh.hr_name,
  dt.month_name,
  COUNT(*) as interview_count,
  AVG(fi.interviewer_feedback_score) as avg_feedback
FROM fact_interview fi
JOIN dim_hr dh ON fi.hr_id = dh.hr_id
JOIN dim_time dt ON fi.interview_date_id = dt.date_key
GROUP BY dh.hr_id, dt.month_name
```

### 🔍 Analyse 3: Matching Compétences

```
DIM_SKILL ◄── DIM_JOB_OFFER (via array)
   ▲
   └─ FACT_CANDIDATURE ──► DIM_CANDIDATE
   
Requête exemple:
SELECT 
  ds.skill_name,
  COUNT(DISTINCT djo.job_offer_id) as offers_requiring,
  COUNT(DISTINCT fc.candidate_id) as candidates_with,
  ROUND(AVG(fc.cv_match_score), 2) as avg_match
FROM dim_skill ds
CROSS JOIN dim_job_offer djo
LEFT JOIN fact_candidature fc ON djo.job_offer_id = fc.job_offer_id
GROUP BY ds.skill_id, ds.skill_name
```

---

## SCD (Slowly Changing Dimensions)

| Dimension | Type | Stratégie | Exemple |
|-----------|------|-----------|---------|
| dim_time | Type 0 | Immutable | Dates jamais modifiées |
| dim_candidate | Type 1 | Overwrite | Email/contact MAJ directe |
| dim_hr | Type 1 | Overwrite | Rôle/département MAJ directe |
| dim_job_offer | Type 1 | Overwrite | Status/description MAJ |
| dim_skill | Type 0 | Immutable | Skills ne changent pas |

---

## Cardinalité Globale

```
dim_time:         1,095 rows (3 ans)
dim_candidate:    1,000 - 10,000 rows
dim_hr:           50 - 200 rows
dim_job_offer:    100 - 1,000 rows
dim_skill:        500 - 2,000 rows

fact_candidature: 10,000 - 100,000 rows
fact_interview:   5,000 - 50,000 rows
```

---

## Règles Intégrité Référentielle (FK Constraints)

```sql
ALTER TABLE fact_candidature
  ADD CONSTRAINT fk_fc_job_offer 
    FOREIGN KEY (job_offer_id) REFERENCES dim_job_offer(job_offer_id)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  ADD CONSTRAINT fk_fc_candidate
    FOREIGN KEY (candidate_id) REFERENCES dim_candidate(candidate_id)
    ON DELETE RESTRICT ON UPDATE CASCADE,
  ADD CONSTRAINT fk_fc_hr
    FOREIGN KEY (hr_id) REFERENCES dim_hr(hr_id)
    ON DELETE SET NULL ON UPDATE CASCADE,
  ADD CONSTRAINT fk_fc_app_date
    FOREIGN KEY (application_date_id) REFERENCES dim_time(date_key)
    ON DELETE RESTRICT ON UPDATE CASCADE;
```

---

**Version:** 1.0  
**Last Update:** 2025-01-16  
**Format:** ASCII ER Diagram
