"""Script pour vérifier les tables et les skills"""
import sys
sys.path.insert(0, '.')
from database_client import db_client

# Lister les tables
result = db_client.execute_query("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'")
print("=== TABLES ===")
for r in result.rows:
    print(f"  - {r['table_name']}")

# Vérifier dim_candidate
print("\n=== DIM_CANDIDATE ===")
result = db_client.execute_query("SELECT column_name FROM information_schema.columns WHERE table_name = 'dim_candidate'")
for r in result.rows:
    print(f"  - {r['column_name']}")

# Vérifier les skills
print("\n=== SKILLS SAMPLE ===")
result = db_client.execute_query("SELECT skills FROM dim_candidate WHERE skills IS NOT NULL LIMIT 5")
for r in result.rows:
    print(f"  - {r['skills']}")

# Test requête top skills
print("\n=== TOP SKILLS QUERY ===")
sql = """
SELECT 
    trim(skill) as competence,
    COUNT(*) as demande
FROM dim_candidate,
     unnest(string_to_array(skills, ',')) as skill
WHERE skills IS NOT NULL
GROUP BY trim(skill)
ORDER BY demande DESC
LIMIT 5
"""
result = db_client.execute_query(sql)
print(f"Résultats: {len(result.rows)}")
for r in result.rows:
    print(f"  - {r}")
