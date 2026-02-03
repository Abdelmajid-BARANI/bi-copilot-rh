#!/usr/bin/env python3
"""
Script d'initialisation de la base de données PostgreSQL
Crée les tables, vues et insère les données de test
"""

import psycopg2
import logging
from config import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_database():
    """Crée la base de données si elle n'existe pas"""
    try:
        # Connexion à postgres par défaut
        conn = psycopg2.connect(
            host=config.db.host,
            port=config.db.port,
            database='postgres',
            user=config.db.user,
            password=config.db.password
        )
        conn.autocommit = True
        
        with conn.cursor() as cur:
            # Vérifier si la DB existe
            cur.execute(f"SELECT 1 FROM pg_database WHERE datname = '{config.db.database}'")
            if not cur.fetchone():
                cur.execute(f"CREATE DATABASE {config.db.database}")
                logger.info(f"Base de données '{config.db.database}' créée")
            else:
                logger.info(f"Base de données '{config.db.database}' existe déjà")
        
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Erreur création DB: {e}")
        return False


def create_schema():
    """Crée le schéma (tables et vues)"""
    
    schema_sql = """
    -- ============================================
    -- DIMENSIONS
    -- ============================================
    
    -- Dimension Temps
    DROP TABLE IF EXISTS dim_time CASCADE;
    CREATE TABLE dim_time (
        date_key INTEGER PRIMARY KEY,
        full_date DATE NOT NULL,
        year INTEGER,
        quarter INTEGER,
        month INTEGER,
        month_name VARCHAR(20),
        week INTEGER,
        day_of_week INTEGER,
        day_name VARCHAR(20),
        is_weekend BOOLEAN
    );
    
    -- Dimension Candidat
    DROP TABLE IF EXISTS dim_candidate CASCADE;
    CREATE TABLE dim_candidate (
        candidate_id SERIAL PRIMARY KEY,
        name VARCHAR(100) NOT NULL,
        email VARCHAR(150),
        phone VARCHAR(20),
        location VARCHAR(100),
        experience_years NUMERIC(4,1),
        education_level VARCHAR(50),
        skills TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    -- Dimension Offre d'emploi
    DROP TABLE IF EXISTS dim_job_offer CASCADE;
    CREATE TABLE dim_job_offer (
        job_offer_id SERIAL PRIMARY KEY,
        title VARCHAR(200) NOT NULL,
        domain VARCHAR(100),
        department VARCHAR(100),
        location VARCHAR(100),
        contract_type VARCHAR(50),
        salary_min NUMERIC(10,2),
        salary_max NUMERIC(10,2),
        required_experience INTEGER,
        is_active BOOLEAN DEFAULT TRUE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    
    -- Dimension RH
    DROP TABLE IF EXISTS dim_hr CASCADE;
    CREATE TABLE dim_hr (
        hr_id SERIAL PRIMARY KEY,
        name VARCHAR(100) NOT NULL,
        email VARCHAR(150),
        department VARCHAR(100),
        role VARCHAR(100),
        is_active BOOLEAN DEFAULT TRUE
    );
    
    -- Dimension Compétence
    DROP TABLE IF EXISTS dim_skill CASCADE;
    CREATE TABLE dim_skill (
        skill_id SERIAL PRIMARY KEY,
        skill_name VARCHAR(100) NOT NULL,
        category VARCHAR(50),
        level VARCHAR(20)
    );
    
    -- ============================================
    -- TABLES DE FAITS
    -- ============================================
    
    -- Fait Candidature
    DROP TABLE IF EXISTS fact_candidature CASCADE;
    CREATE TABLE fact_candidature (
        candidature_id SERIAL PRIMARY KEY,
        candidate_id INTEGER REFERENCES dim_candidate(candidate_id),
        job_offer_id INTEGER REFERENCES dim_job_offer(job_offer_id),
        application_date_id INTEGER REFERENCES dim_time(date_key),
        decision_date_id INTEGER REFERENCES dim_time(date_key),
        status VARCHAR(50) DEFAULT 'pending',
        cv_score NUMERIC(5,2),
        source VARCHAR(50),
        notes TEXT
    );
    
    -- Fait Entretien
    DROP TABLE IF EXISTS fact_interview CASCADE;
    CREATE TABLE fact_interview (
        interview_id SERIAL PRIMARY KEY,
        candidature_id INTEGER REFERENCES fact_candidature(candidature_id),
        hr_id INTEGER REFERENCES dim_hr(hr_id),
        interview_date_id INTEGER REFERENCES dim_time(date_key),
        interview_type VARCHAR(50),
        duration_minutes INTEGER,
        score NUMERIC(5,2),
        feedback TEXT,
        result VARCHAR(50)
    );
    
    -- ============================================
    -- VUES KPI
    -- ============================================
    
    -- Vue: Candidatures par offre
    DROP VIEW IF EXISTS v_kpi_candidates_per_offer;
    CREATE VIEW v_kpi_candidates_per_offer AS
    SELECT 
        jo.job_offer_id,
        jo.title,
        jo.domain,
        jo.location,
        COUNT(fc.candidature_id) as total_candidates,
        COUNT(CASE WHEN fc.status = 'accepted' THEN 1 END) as accepted,
        COUNT(CASE WHEN fc.status = 'rejected' THEN 1 END) as rejected,
        COUNT(CASE WHEN fc.status = 'pending' THEN 1 END) as pending,
        ROUND(AVG(fc.cv_score), 2) as avg_cv_score
    FROM dim_job_offer jo
    LEFT JOIN fact_candidature fc ON jo.job_offer_id = fc.job_offer_id
    GROUP BY jo.job_offer_id, jo.title, jo.domain, jo.location;
    
    -- Vue: Taux d'acceptation/rejet
    DROP VIEW IF EXISTS v_kpi_acceptance_rejection_rate;
    CREATE VIEW v_kpi_acceptance_rejection_rate AS
    SELECT 
        jo.domain,
        COUNT(*) as total_applications,
        COUNT(CASE WHEN fc.status = 'accepted' THEN 1 END) as accepted,
        COUNT(CASE WHEN fc.status = 'rejected' THEN 1 END) as rejected,
        ROUND(100.0 * COUNT(CASE WHEN fc.status = 'accepted' THEN 1 END) / NULLIF(COUNT(*), 0), 2) as acceptance_rate,
        ROUND(100.0 * COUNT(CASE WHEN fc.status = 'rejected' THEN 1 END) / NULLIF(COUNT(*), 0), 2) as rejection_rate
    FROM fact_candidature fc
    JOIN dim_job_offer jo ON fc.job_offer_id = jo.job_offer_id
    GROUP BY jo.domain;
    
    -- Vue: Délai de recrutement
    DROP VIEW IF EXISTS v_kpi_recruitment_lead_time;
    CREATE VIEW v_kpi_recruitment_lead_time AS
    SELECT 
        jo.title,
        jo.domain,
        fc.candidature_id,
        dt_app.full_date as application_date,
        dt_dec.full_date as decision_date,
        (dt_dec.full_date - dt_app.full_date) as lead_time_days,
        fc.status
    FROM fact_candidature fc
    JOIN dim_job_offer jo ON fc.job_offer_id = jo.job_offer_id
    JOIN dim_time dt_app ON fc.application_date_id = dt_app.date_key
    LEFT JOIN dim_time dt_dec ON fc.decision_date_id = dt_dec.date_key
    WHERE fc.status IN ('accepted', 'rejected');
    
    -- Vue: Entretiens par RH
    DROP VIEW IF EXISTS v_kpi_interviews_per_hr;
    CREATE VIEW v_kpi_interviews_per_hr AS
    SELECT 
        hr.hr_id,
        hr.name as hr_name,
        hr.department,
        dt.full_date as interview_date,
        COUNT(*) as interviews_count,
        ROUND(AVG(fi.score), 2) as avg_score,
        ROUND(AVG(fi.duration_minutes), 0) as avg_duration
    FROM fact_interview fi
    JOIN dim_hr hr ON fi.hr_id = hr.hr_id
    JOIN dim_time dt ON fi.interview_date_id = dt.date_key
    GROUP BY hr.hr_id, hr.name, hr.department, dt.full_date;
    
    -- Vue: Top compétences demandées
    DROP VIEW IF EXISTS v_kpi_top_skills_demanded;
    CREATE VIEW v_kpi_top_skills_demanded AS
    SELECT 
        jo.domain,
        UNNEST(string_to_array(dc.skills, ',')) as skill,
        COUNT(*) as demand_count
    FROM fact_candidature fc
    JOIN dim_candidate dc ON fc.candidate_id = dc.candidate_id
    JOIN dim_job_offer jo ON fc.job_offer_id = jo.job_offer_id
    WHERE dc.skills IS NOT NULL
    GROUP BY jo.domain, skill
    ORDER BY demand_count DESC;
    
    -- Vue: CVs par domaine et compétence
    DROP VIEW IF EXISTS v_kpi_cv_by_domain_and_skill;
    CREATE VIEW v_kpi_cv_by_domain_and_skill AS
    SELECT 
        jo.domain,
        fc.status,
        COUNT(*) as cv_count,
        ROUND(AVG(fc.cv_score), 2) as avg_score,
        MIN(fc.cv_score) as min_score,
        MAX(fc.cv_score) as max_score
    FROM fact_candidature fc
    JOIN dim_job_offer jo ON fc.job_offer_id = jo.job_offer_id
    GROUP BY jo.domain, fc.status;
    """
    
    try:
        conn = psycopg2.connect(**config.db.dsn)
        with conn.cursor() as cur:
            cur.execute(schema_sql)
        conn.commit()
        conn.close()
        logger.info("Schéma créé avec succès")
        return True
    except Exception as e:
        logger.error(f"Erreur création schéma: {e}")
        return False


def insert_sample_data():
    """Insère des données de test"""
    
    data_sql = """
    -- Dimension Temps (toute l'année 2025)
    INSERT INTO dim_time (date_key, full_date, year, quarter, month, month_name, week, day_of_week, day_name, is_weekend)
    SELECT 
        TO_CHAR(d, 'YYYYMMDD')::INTEGER,
        d,
        EXTRACT(YEAR FROM d),
        EXTRACT(QUARTER FROM d),
        EXTRACT(MONTH FROM d),
        TO_CHAR(d, 'Month'),
        EXTRACT(WEEK FROM d),
        EXTRACT(DOW FROM d),
        TO_CHAR(d, 'Day'),
        EXTRACT(DOW FROM d) IN (0, 6)
    FROM generate_series('2025-01-01'::date, '2025-12-31'::date, '1 day'::interval) d
    ON CONFLICT (date_key) DO NOTHING;
    
    -- Dimension RH
    INSERT INTO dim_hr (name, email, department, role) VALUES
    ('Sophie Martin', 'sophie.martin@company.com', 'Tech Recruitment', 'Senior Recruiter'),
    ('Pierre Dupont', 'pierre.dupont@company.com', 'Tech Recruitment', 'Recruiter'),
    ('Marie Lambert', 'marie.lambert@company.com', 'HR Operations', 'HR Manager'),
    ('Jean Moreau', 'jean.moreau@company.com', 'Tech Recruitment', 'Recruiter'),
    ('Claire Petit', 'claire.petit@company.com', 'HR Operations', 'HR Coordinator');
    
    -- Dimension Offres d'emploi
    INSERT INTO dim_job_offer (title, domain, department, location, contract_type, salary_min, salary_max, required_experience) VALUES
    ('Senior Python Developer', 'Software Engineering', 'Backend', 'Paris', 'CDI', 55000, 75000, 5),
    ('Data Scientist', 'Data', 'Data Science', 'Lyon', 'CDI', 50000, 70000, 3),
    ('Lead Software Engineer', 'Software Engineering', 'Architecture', 'Paris', 'CDI', 70000, 90000, 8),
    ('Machine Learning Engineer', 'Data', 'AI/ML', 'Lyon', 'CDI', 55000, 75000, 4),
    ('Full Stack Developer', 'Software Engineering', 'Full Stack', 'Toulouse', 'CDI', 45000, 60000, 3),
    ('DevOps Engineer', 'DevOps', 'Infrastructure', 'Paris', 'CDI', 50000, 70000, 4),
    ('Cloud Architect', 'Cloud', 'Infrastructure', 'Paris', 'CDI', 65000, 85000, 7),
    ('Product Manager', 'Management', 'Product', 'Paris', 'CDI', 55000, 75000, 5),
    ('UI/UX Designer', 'Design', 'Product', 'Lyon', 'CDI', 40000, 55000, 3),
    ('AI Engineer', 'Data', 'AI/ML', 'Paris', 'CDI', 60000, 80000, 4);
    
    -- Dimension Candidats (100 candidats)
    INSERT INTO dim_candidate (name, email, location, experience_years, education_level, skills)
    SELECT 
        'Candidat_' || i,
        'candidat' || i || '@email.com',
        (ARRAY['Paris', 'Lyon', 'Toulouse', 'Marseille', 'Bordeaux'])[1 + (i % 5)],
        (i % 15) + 1,
        (ARRAY['Bac+3', 'Bac+5', 'Bac+8', 'Autodidacte'])[1 + (i % 4)],
        (ARRAY[
            'Python,SQL,Machine Learning',
            'Java,Spring,Docker',
            'JavaScript,React,Node.js',
            'Python,Data Analysis,Pandas',
            'AWS,Terraform,Kubernetes'
        ])[1 + (i % 5)]
    FROM generate_series(1, 100) i;
    
    -- Fait Candidatures (500 candidatures réparties sur 6 mois, de janvier à juin)
    INSERT INTO fact_candidature (candidate_id, job_offer_id, application_date_id, decision_date_id, status, cv_score, source)
    SELECT 
        1 + (i % 100),  -- candidate_id
        1 + (i % 10),   -- job_offer_id
        TO_CHAR('2025-01-01'::date + ((i * 2) % 180) * INTERVAL '1 day', 'YYYYMMDD')::INTEGER,  -- application_date (jan-juin)
        CASE 
            WHEN i % 3 != 0 THEN TO_CHAR('2025-01-01'::date + ((i * 2) % 180 + 10 + (i % 15)) * INTERVAL '1 day', 'YYYYMMDD')::INTEGER
            ELSE NULL 
        END,  -- decision_date (some pending)
        (ARRAY['accepted', 'rejected', 'pending', 'pending', 'rejected'])[1 + (i % 5)],
        50 + (i % 50),  -- cv_score entre 50 et 100
        (ARRAY['LinkedIn', 'Indeed', 'Direct', 'Referral', 'JobBoard'])[1 + (i % 5)]
    FROM generate_series(1, 500) i;
    
    -- Fait Entretiens (200 entretiens)
    INSERT INTO fact_interview (candidature_id, hr_id, interview_date_id, interview_type, duration_minutes, score, result)
    SELECT 
        1 + (i % 400),  -- candidature_id
        1 + (i % 5),    -- hr_id
        TO_CHAR('2025-02-01'::date + ((i * 2) % 150) * INTERVAL '1 day', 'YYYYMMDD')::INTEGER,
        (ARRAY['Phone Screen', 'Technical', 'HR', 'Final'])[1 + (i % 4)],
        30 + (i % 60),  -- duration 30-90 min
        60 + (i % 40),  -- score 60-100
        (ARRAY['Pass', 'Fail', 'Pending'])[1 + (i % 3)]
    FROM generate_series(1, 200) i;
    """
    
    try:
        conn = psycopg2.connect(**config.db.dsn)
        with conn.cursor() as cur:
            cur.execute(data_sql)
        conn.commit()
        conn.close()
        logger.info("Données de test insérées avec succès")
        return True
    except Exception as e:
        logger.error(f"Erreur insertion données: {e}")
        return False


def verify_data():
    """Vérifie les données insérées"""
    queries = [
        ("dim_time", "SELECT COUNT(*) FROM dim_time"),
        ("dim_candidate", "SELECT COUNT(*) FROM dim_candidate"),
        ("dim_job_offer", "SELECT COUNT(*) FROM dim_job_offer"),
        ("dim_hr", "SELECT COUNT(*) FROM dim_hr"),
        ("fact_candidature", "SELECT COUNT(*) FROM fact_candidature"),
        ("fact_interview", "SELECT COUNT(*) FROM fact_interview"),
    ]
    
    try:
        conn = psycopg2.connect(**config.db.dsn)
        print("\n📊 Vérification des données:")
        print("-" * 40)
        
        with conn.cursor() as cur:
            for name, query in queries:
                cur.execute(query)
                count = cur.fetchone()[0]
                print(f"  {name}: {count} lignes")
        
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Erreur vérification: {e}")
        return False


def main():
    """Exécution principale"""
    print("="*60)
    print("🚀 Initialisation de la base de données BI RH")
    print("="*60)
    
    print(f"\n📌 Configuration:")
    print(f"  Host: {config.db.host}")
    print(f"  Port: {config.db.port}")
    print(f"  Database: {config.db.database}")
    print(f"  User: {config.db.user}")
    
    # Étape 1: Créer la base de données
    print("\n[1/4] Création de la base de données...")
    if not create_database():
        print("❌ Échec - Vérifiez que PostgreSQL est démarré")
        return
    
    # Étape 2: Créer le schéma
    print("\n[2/4] Création du schéma (tables et vues)...")
    if not create_schema():
        print("❌ Échec de la création du schéma")
        return
    
    # Étape 3: Insérer les données
    print("\n[3/4] Insertion des données de test...")
    if not insert_sample_data():
        print("❌ Échec de l'insertion des données")
        return
    
    # Étape 4: Vérifier
    print("\n[4/4] Vérification...")
    verify_data()
    
    print("\n" + "="*60)
    print("✅ Base de données initialisée avec succès!")
    print("="*60)
    print("\n💡 Vous pouvez maintenant lancer l'application:")
    print("   cd bi_rh_project")
    print("   streamlit run app_copilot.py")


if __name__ == "__main__":
    main()
