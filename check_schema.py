"""Script pour vérifier le schéma complet des tables"""
import psycopg2

DB_CONFIG = {
    "host": "localhost",
    "database": "bi_rh_db", 
    "user": "postgres",
    "password": "majid2020",
    "port": 5432
}

def check_all_tables():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()
    
    tables = ['dim_candidate', 'dim_job_offer', 'dim_hr', 'dim_time', 'fact_candidature', 'fact_interview', 'dim_skill']
    
    for table in tables:
        print(f"\n=== {table} ===")
        cur.execute(f"""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_name = '{table}'
            ORDER BY ordinal_position
        """)
        for row in cur.fetchall():
            print(f"  {row[0]}: {row[1]} (nullable: {row[2]})")
    
    cur.close()
    conn.close()

if __name__ == "__main__":
    check_all_tables()
