"""
Script pour insérer plus de données de test dans la base bi_rh_db
Schéma corrigé selon la structure réelle des tables
"""

import psycopg2
import random
from datetime import datetime, timedelta

# Connexion directe PostgreSQL
DB_CONFIG = {
    "host": "localhost",
    "database": "bi_rh_db",
    "user": "postgres",
    "password": "majid2020",
    "port": 5432
}

# Données de référence
DOMAINS = ["IT", "Finance", "Marketing", "RH", "Commercial", "Logistique", "Production", "R&D"]
DEPARTMENTS = ["Engineering", "Sales", "Marketing", "Finance", "HR", "Operations", "R&D", "Support"]
LOCATIONS = ["Casablanca", "Rabat", "Marrakech", "Tanger", "Fes", "Agadir", "Oujda", "Kenitra"]
CONTRACT_TYPES = ["CDI", "CDD", "Stage", "Freelance", "Intérim"]
SKILLS = ["Python", "Java", "SQL", "Excel", "Power BI", "Tableau", "Machine Learning", "Communication",
          "JavaScript", "React", "Angular", "Docker", "AWS", "Azure", "Scrum", "Leadership",
          "Data Analysis", "Project Management", "SAP", "Oracle", "MongoDB", "Git"]
SOURCES = ["LinkedIn", "Indeed", "Site Carrière", "Cooptation", "Cabinet", "Spontané", "Monster", "Rekrute"]
HR_ROLES = ["Recruteur", "Manager RH", "Directeur RH", "Chargé RH", "Talent Acquisition"]
INTERVIEW_TYPES = ["Technique", "RH", "Manager", "Directeur", "Assessment"]
INTERVIEW_RESULTS = ["Positif", "Négatif", "En attente", "Réservé"]
STATUS_OPTIONS = ["En cours", "Accepté", "Rejeté", "En attente"]
FIRST_NAMES = ["Mohamed", "Ahmed", "Youssef", "Ali", "Omar", "Hassan", "Karim", "Said", "Rachid", "Khalid",
               "Fatima", "Aicha", "Khadija", "Meryem", "Sara", "Nadia", "Laila", "Hanane", "Salma", "Zineb"]
LAST_NAMES = ["Alaoui", "Benjelloun", "Idrissi", "Tazi", "Fassi", "Berrada", "Chraibi", "Bennis", "Kettani", "Sebti"]
SKILL_CATEGORIES = ["Technique", "Soft Skills", "Management", "Analytique", "Cloud", "DevOps"]

def get_connection():
    return psycopg2.connect(**DB_CONFIG)

def insert_candidates(n=200):
    """Insère n nouveaux candidats - schéma corrigé avec 'name' et 'location'"""
    conn = get_connection()
    cur = conn.cursor()
    
    cur.execute("SELECT COALESCE(MAX(candidate_id), 0) FROM dim_candidate")
    max_id = cur.fetchone()[0]
    
    inserted = 0
    for i in range(n):
        candidate_id = max_id + i + 1
        first_name = random.choice(FIRST_NAMES)
        last_name = random.choice(LAST_NAMES)
        name = f"{first_name} {last_name}"  # Colonne unique 'name'
        email = f"{first_name.lower()}.{last_name.lower()}{candidate_id}@email.com"
        phone = f"+212 6{random.randint(10000000, 99999999)}"
        location = random.choice(LOCATIONS)  # Colonne 'location' pas 'city'
        education = random.choice(["Bac+2", "Bac+3", "Bac+5", "Doctorat", "Bac+4"])
        experience_years = random.randint(0, 15)
        skills = ", ".join(random.sample(SKILLS, random.randint(2, 5)))
        created_at = datetime.now() - timedelta(days=random.randint(1, 365))
        
        try:
            cur.execute("""
                INSERT INTO dim_candidate (candidate_id, name, email, phone, location, education_level, experience_years, skills, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (candidate_id, name, email, phone, location, education, experience_years, skills, created_at))
            inserted += 1
        except Exception as e:
            conn.rollback()
            print(f"  Erreur candidat {candidate_id}: {e}")
    
    conn.commit()
    cur.close()
    conn.close()
    print(f"✅ {inserted} candidats insérés")
    return inserted

def insert_hr_staff(n=10):
    """Insère n nouveaux RH"""
    conn = get_connection()
    cur = conn.cursor()
    
    cur.execute("SELECT COALESCE(MAX(hr_id), 0) FROM dim_hr")
    max_id = cur.fetchone()[0]
    
    inserted = 0
    for i in range(n):
        hr_id = max_id + i + 1
        first_name = random.choice(FIRST_NAMES)
        last_name = random.choice(LAST_NAMES)
        name = f"{first_name} {last_name}"
        email = f"{first_name.lower()}.{last_name.lower()}{hr_id}@company.ma"
        department = random.choice(DEPARTMENTS)
        role = random.choice(HR_ROLES)
        is_active = random.choice([True, True, True, False])
        
        try:
            cur.execute("""
                INSERT INTO dim_hr (hr_id, name, email, department, role, is_active)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, (hr_id, name, email, department, role, is_active))
            inserted += 1
        except Exception as e:
            conn.rollback()
            print(f"  Erreur RH {hr_id}: {e}")
    
    conn.commit()
    cur.close()
    conn.close()
    print(f"✅ {inserted} RH insérés")
    return inserted

def insert_job_offers(n=20):
    """Insère n nouvelles offres d'emploi"""
    conn = get_connection()
    cur = conn.cursor()
    
    cur.execute("SELECT COALESCE(MAX(job_offer_id), 0) FROM dim_job_offer")
    max_id = cur.fetchone()[0]
    
    job_titles = [
        "Développeur Python", "Data Analyst", "Chef de Projet IT", "Ingénieur DevOps",
        "Consultant BI", "Développeur Full Stack", "Architecte Cloud", "Data Scientist",
        "Product Manager", "Scrum Master", "Ingénieur QA", "DBA Oracle",
        "Développeur Mobile", "UX Designer", "Admin Système", "Ingénieur Réseau",
        "Développeur Java", "Analyste Fonctionnel", "Chef de Projet Digital", "Tech Lead"
    ]
    
    inserted = 0
    for i in range(n):
        offer_id = max_id + i + 1
        title = job_titles[i % len(job_titles)]
        domain = random.choice(DOMAINS)
        department = random.choice(DEPARTMENTS)
        location = random.choice(LOCATIONS)
        contract_type = random.choice(CONTRACT_TYPES)
        salary_min = random.randint(8000, 20000)
        salary_max = salary_min + random.randint(3000, 10000)
        required_experience = random.randint(0, 10)
        is_active = random.choice([True, True, False])
        created_at = datetime.now() - timedelta(days=random.randint(1, 365))
        
        try:
            cur.execute("""
                INSERT INTO dim_job_offer (job_offer_id, title, domain, department, location, 
                                          contract_type, salary_min, salary_max, required_experience, is_active, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (offer_id, title, domain, department, location, contract_type, 
                  salary_min, salary_max, required_experience, is_active, created_at))
            inserted += 1
        except Exception as e:
            conn.rollback()
            print(f"  Erreur offre {offer_id}: {e}")
    
    conn.commit()
    cur.close()
    conn.close()
    print(f"✅ {inserted} offres d'emploi insérées")
    return inserted

def insert_skills(n=30):
    """Insère n nouvelles compétences dans dim_skill"""
    conn = get_connection()
    cur = conn.cursor()
    
    cur.execute("SELECT COALESCE(MAX(skill_id), 0) FROM dim_skill")
    max_id = cur.fetchone()[0]
    
    skill_levels = ["Débutant", "Intermédiaire", "Avancé", "Expert"]
    
    inserted = 0
    for i in range(n):
        skill_id = max_id + i + 1
        skill_name = SKILLS[i % len(SKILLS)] + f" {skill_id}"  # Unique name
        category = random.choice(SKILL_CATEGORIES)
        level = random.choice(skill_levels)
        
        try:
            cur.execute("""
                INSERT INTO dim_skill (skill_id, skill_name, category, level)
                VALUES (%s, %s, %s, %s)
            """, (skill_id, skill_name, category, level))
            inserted += 1
        except Exception as e:
            conn.rollback()
            print(f"  Erreur skill {skill_id}: {e}")
    
    conn.commit()
    cur.close()
    conn.close()
    print(f"✅ {inserted} compétences insérées")
    return inserted

def insert_candidatures(n=400):
    """Insère n nouvelles candidatures - utilise date_key au lieu de date_id"""
    conn = get_connection()
    cur = conn.cursor()
    
    cur.execute("SELECT candidate_id FROM dim_candidate")
    candidate_ids = [row[0] for row in cur.fetchall()]
    
    cur.execute("SELECT job_offer_id FROM dim_job_offer")
    job_offer_ids = [row[0] for row in cur.fetchall()]
    
    cur.execute("SELECT date_key FROM dim_time")  # Colonne corrigée: date_key
    date_keys = [row[0] for row in cur.fetchall()]
    
    cur.execute("SELECT COALESCE(MAX(candidature_id), 0) FROM fact_candidature")
    max_id = cur.fetchone()[0]
    
    if not candidate_ids or not job_offer_ids or not date_keys:
        print("❌ Pas assez de données de référence pour les candidatures")
        cur.close()
        conn.close()
        return 0
    
    inserted = 0
    for i in range(n):
        candidature_id = max_id + i + 1
        candidate_id = random.choice(candidate_ids)
        job_offer_id = random.choice(job_offer_ids)
        application_date_id = random.choice(date_keys)
        decision_date_id = random.choice(date_keys) if random.random() > 0.3 else None
        status = random.choice(STATUS_OPTIONS)
        cv_score = round(random.uniform(50, 100), 2)
        source = random.choice(SOURCES)
        notes = f"Candidature #{candidature_id}" if random.random() > 0.5 else None
        
        try:
            cur.execute("""
                INSERT INTO fact_candidature (candidature_id, candidate_id, job_offer_id, 
                                             application_date_id, decision_date_id, status, cv_score, source, notes)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (candidature_id, candidate_id, job_offer_id, application_date_id, 
                  decision_date_id, status, cv_score, source, notes))
            inserted += 1
        except Exception as e:
            conn.rollback()
            print(f"  Erreur candidature {candidature_id}: {e}")
    
    conn.commit()
    cur.close()
    conn.close()
    print(f"✅ {inserted} candidatures insérées")
    return inserted

def insert_interviews(n=250):
    """Insère n nouveaux entretiens - utilise date_key au lieu de date_id"""
    conn = get_connection()
    cur = conn.cursor()
    
    cur.execute("SELECT candidature_id FROM fact_candidature")
    candidature_ids = [row[0] for row in cur.fetchall()]
    
    cur.execute("SELECT hr_id FROM dim_hr")
    hr_ids = [row[0] for row in cur.fetchall()]
    
    cur.execute("SELECT date_key FROM dim_time")  # Colonne corrigée: date_key
    date_keys = [row[0] for row in cur.fetchall()]
    
    cur.execute("SELECT COALESCE(MAX(interview_id), 0) FROM fact_interview")
    max_id = cur.fetchone()[0]
    
    if not candidature_ids or not hr_ids or not date_keys:
        print("❌ Pas assez de données de référence pour les entretiens")
        cur.close()
        conn.close()
        return 0
    
    inserted = 0
    for i in range(n):
        interview_id = max_id + i + 1
        candidature_id = random.choice(candidature_ids)
        hr_id = random.choice(hr_ids)
        interview_date_id = random.choice(date_keys)
        interview_type = random.choice(INTERVIEW_TYPES)
        duration_minutes = random.randint(20, 90)
        score = round(random.uniform(1, 10), 1)
        feedback = f"Feedback entretien #{interview_id}" if random.random() > 0.3 else None
        result = random.choice(INTERVIEW_RESULTS)
        
        try:
            cur.execute("""
                INSERT INTO fact_interview (interview_id, candidature_id, hr_id, interview_date_id,
                                           interview_type, duration_minutes, score, feedback, result)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (interview_id, candidature_id, hr_id, interview_date_id,
                  interview_type, duration_minutes, score, feedback, result))
            inserted += 1
        except Exception as e:
            conn.rollback()
            print(f"  Erreur entretien {interview_id}: {e}")
    
    conn.commit()
    cur.close()
    conn.close()
    print(f"✅ {inserted} entretiens insérés")
    return inserted

def show_counts():
    """Affiche les comptages actuels"""
    conn = get_connection()
    cur = conn.cursor()
    
    tables = [
        ("dim_candidate", "Candidats"),
        ("dim_job_offer", "Offres d'emploi"),
        ("dim_hr", "RH"),
        ("dim_skill", "Compétences"),
        ("fact_candidature", "Candidatures"),
        ("fact_interview", "Entretiens"),
        ("dim_time", "Dates")
    ]
    
    print("\n📊 État actuel de la base de données:")
    print("-" * 40)
    for table, label in tables:
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        count = cur.fetchone()[0]
        print(f"  {label}: {count}")
    
    cur.close()
    conn.close()

def main():
    print("=" * 50)
    print("🚀 INSERTION DE DONNÉES DE TEST")
    print("=" * 50)
    
    show_counts()
    
    print("\n📥 Insertion des nouvelles données...")
    print("-" * 40)
    
    # Insérer dans l'ordre pour respecter les FK
    insert_candidates(200)      # 200 nouveaux candidats
    insert_hr_staff(10)         # 10 nouveaux RH
    insert_job_offers(20)       # 20 nouvelles offres
    insert_skills(30)           # 30 nouvelles compétences
    insert_candidatures(400)    # 400 nouvelles candidatures
    insert_interviews(250)      # 250 nouveaux entretiens
    
    show_counts()
    print("\n✅ Insertion terminée!")

if __name__ == "__main__":
    main()
