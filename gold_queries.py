"""
SQL Gold Queries - Tests de Validation
Requêtes de référence pour tester la génération SQL du LLM
"""

import json
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import hashlib


@dataclass
class GoldQuery:
    """Requête de référence pour les tests."""
    id: str
    question: str
    expected_sql: str
    expected_columns: List[str]
    description: str
    category: str
    difficulty: str  # easy, medium, hard


# Gold Queries pour les tests
GOLD_QUERIES: List[GoldQuery] = [
    # === KPI: Candidates per Offer ===
    GoldQuery(
        id="gold_001",
        question="Combien de candidats par offre d'emploi?",
        expected_sql="""
            SELECT jo.title AS offre, COUNT(c.candidature_id) AS nb_candidats
            FROM job_offers jo
            LEFT JOIN candidatures c ON jo.job_offer_id = c.job_offer_id
            GROUP BY jo.job_offer_id, jo.title
            ORDER BY nb_candidats DESC
        """,
        expected_columns=["offre", "nb_candidats"],
        description="Nombre de candidatures par offre",
        category="aggregation",
        difficulty="easy"
    ),
    
    # === KPI: Acceptance Rate ===
    GoldQuery(
        id="gold_002",
        question="Quel est le taux d'acceptation des candidatures?",
        expected_sql="""
            SELECT 
                ROUND(100.0 * SUM(CASE WHEN status = 'accepted' THEN 1 ELSE 0 END) / COUNT(*), 2) AS taux_acceptation
            FROM candidatures
        """,
        expected_columns=["taux_acceptation"],
        description="Taux global d'acceptation",
        category="kpi",
        difficulty="easy"
    ),
    
    # === KPI: Acceptance Rate by Domain ===
    GoldQuery(
        id="gold_003",
        question="Quel est le taux d'acceptation par domaine?",
        expected_sql="""
            SELECT 
                jo.domain,
                COUNT(*) AS total,
                SUM(CASE WHEN c.status = 'accepted' THEN 1 ELSE 0 END) AS acceptes,
                ROUND(100.0 * SUM(CASE WHEN c.status = 'accepted' THEN 1 ELSE 0 END) / COUNT(*), 2) AS taux_acceptation
            FROM candidatures c
            JOIN job_offers jo ON c.job_offer_id = jo.job_offer_id
            GROUP BY jo.domain
            ORDER BY taux_acceptation DESC
        """,
        expected_columns=["domain", "total", "acceptes", "taux_acceptation"],
        description="Taux d'acceptation ventilé par domaine",
        category="kpi",
        difficulty="medium"
    ),
    
    # === KPI: Lead Time ===
    GoldQuery(
        id="gold_004",
        question="Quel est le délai moyen de recrutement?",
        expected_sql="""
            SELECT 
                ROUND(AVG(decision_date - application_date), 1) AS delai_moyen_jours
            FROM candidatures
            WHERE status IN ('accepted', 'rejected')
              AND decision_date IS NOT NULL
        """,
        expected_columns=["delai_moyen_jours"],
        description="Délai moyen entre candidature et décision",
        category="kpi",
        difficulty="medium"
    ),
    
    # === KPI: Interviews per HR ===
    GoldQuery(
        id="gold_005",
        question="Combien d'entretiens par recruteur?",
        expected_sql="""
            SELECT 
                h.name AS recruteur,
                COUNT(i.interview_id) AS nb_entretiens
            FROM hr_staff h
            LEFT JOIN interviews i ON h.hr_id = i.hr_id
            GROUP BY h.hr_id, h.name
            ORDER BY nb_entretiens DESC
        """,
        expected_columns=["recruteur", "nb_entretiens"],
        description="Nombre d'entretiens par recruteur",
        category="aggregation",
        difficulty="easy"
    ),
    
    # === Top Skills ===
    GoldQuery(
        id="gold_006",
        question="Quelles sont les compétences les plus demandées?",
        expected_sql="""
            SELECT 
                skill,
                COUNT(*) AS demande
            FROM (
                SELECT unnest(string_to_array(skills, ',')) AS skill
                FROM candidates
                WHERE skills IS NOT NULL
            ) skills_unnested
            GROUP BY skill
            ORDER BY demande DESC
            LIMIT 10
        """,
        expected_columns=["skill", "demande"],
        description="Top 10 des compétences",
        category="ranking",
        difficulty="hard"
    ),
    
    # === Monthly Trends ===
    GoldQuery(
        id="gold_007",
        question="Quelle est l'évolution mensuelle des candidatures?",
        expected_sql="""
            SELECT 
                TO_CHAR(application_date, 'YYYY-MM') AS mois,
                COUNT(*) AS nb_candidatures
            FROM candidatures
            GROUP BY TO_CHAR(application_date, 'YYYY-MM')
            ORDER BY mois
        """,
        expected_columns=["mois", "nb_candidatures"],
        description="Tendance mensuelle des candidatures",
        category="trend",
        difficulty="medium"
    ),
    
    # === CV Score Analysis ===
    GoldQuery(
        id="gold_008",
        question="Quelle est la distribution des scores CV par statut?",
        expected_sql="""
            SELECT 
                status,
                ROUND(AVG(cv_score), 2) AS score_moyen,
                MIN(cv_score) AS score_min,
                MAX(cv_score) AS score_max
            FROM candidatures
            GROUP BY status
        """,
        expected_columns=["status", "score_moyen", "score_min", "score_max"],
        description="Statistiques des scores CV",
        category="distribution",
        difficulty="easy"
    ),
    
    # === Filter by Domain ===
    GoldQuery(
        id="gold_009",
        question="Combien de candidatures en IT?",
        expected_sql="""
            SELECT COUNT(*) AS nb_candidatures_it
            FROM candidatures c
            JOIN job_offers jo ON c.job_offer_id = jo.job_offer_id
            WHERE jo.domain = 'IT'
        """,
        expected_columns=["nb_candidatures_it"],
        description="Candidatures filtrées par domaine IT",
        category="filter",
        difficulty="easy"
    ),
    
    # === Complex: Pass Rate by HR ===
    GoldQuery(
        id="gold_010",
        question="Quel est le taux de réussite des entretiens par recruteur?",
        expected_sql="""
            SELECT 
                h.name AS recruteur,
                COUNT(*) AS total_entretiens,
                SUM(CASE WHEN i.result = 'passed' THEN 1 ELSE 0 END) AS reussis,
                ROUND(100.0 * SUM(CASE WHEN i.result = 'passed' THEN 1 ELSE 0 END) / COUNT(*), 2) AS taux_reussite
            FROM hr_staff h
            JOIN interviews i ON h.hr_id = i.hr_id
            GROUP BY h.hr_id, h.name
            ORDER BY taux_reussite DESC
        """,
        expected_columns=["recruteur", "total_entretiens", "reussis", "taux_reussite"],
        description="Performance des recruteurs",
        category="kpi",
        difficulty="hard"
    ),
]


def get_gold_query(question: str) -> Optional[GoldQuery]:
    """
    Trouve la gold query correspondante (fuzzy match).
    """
    question_lower = question.lower()
    
    for gq in GOLD_QUERIES:
        # Simple keyword matching
        gq_words = set(gq.question.lower().split())
        q_words = set(question_lower.split())
        
        overlap = len(gq_words & q_words) / len(gq_words) if gq_words else 0
        
        if overlap > 0.5:
            return gq
    
    return None


def hash_result(data: List[Dict]) -> str:
    """
    Calcule un hash des résultats pour comparaison.
    """
    # Sort data for consistent hashing
    sorted_data = sorted([json.dumps(row, sort_keys=True) for row in data])
    content = "\n".join(sorted_data)
    return hashlib.md5(content.encode()).hexdigest()


def compare_results(generated_data: List[Dict], expected_columns: List[str]) -> Dict[str, Any]:
    """
    Compare les résultats générés avec les attentes.
    """
    result = {
        "columns_match": False,
        "has_data": False,
        "score": 0.0,
        "details": []
    }
    
    if not generated_data:
        result["details"].append("No data returned")
        return result
    
    result["has_data"] = True
    
    # Check columns
    actual_columns = [c.lower() for c in generated_data[0].keys()]
    expected_lower = [c.lower() for c in expected_columns]
    
    # Fuzzy column match (allow variations)
    matches = 0
    for exp_col in expected_lower:
        for act_col in actual_columns:
            if exp_col in act_col or act_col in exp_col:
                matches += 1
                break
    
    column_score = matches / len(expected_lower) if expected_lower else 0
    result["columns_match"] = column_score >= 0.7
    result["score"] = column_score
    
    if not result["columns_match"]:
        result["details"].append(f"Column mismatch: expected {expected_columns}, got {list(generated_data[0].keys())}")
    
    return result


def run_gold_tests(execute_sql_func) -> Dict[str, Any]:
    """
    Exécute tous les tests gold et retourne les résultats.
    
    Args:
        execute_sql_func: Fonction qui exécute du SQL et retourne les données
        
    Returns:
        Résultats des tests
    """
    results = {
        "total": len(GOLD_QUERIES),
        "passed": 0,
        "failed": 0,
        "tests": []
    }
    
    for gq in GOLD_QUERIES:
        test_result = {
            "id": gq.id,
            "question": gq.question,
            "category": gq.category,
            "difficulty": gq.difficulty,
            "passed": False,
            "details": []
        }
        
        try:
            # Execute expected SQL
            data = execute_sql_func(gq.expected_sql)
            
            if data:
                test_result["passed"] = True
                test_result["row_count"] = len(data)
                results["passed"] += 1
            else:
                test_result["details"].append("No data returned")
                results["failed"] += 1
                
        except Exception as e:
            test_result["details"].append(f"Error: {str(e)}")
            results["failed"] += 1
        
        results["tests"].append(test_result)
    
    return results


def get_test_summary() -> str:
    """
    Retourne un résumé des tests gold disponibles.
    """
    categories = {}
    difficulties = {"easy": 0, "medium": 0, "hard": 0}
    
    for gq in GOLD_QUERIES:
        categories[gq.category] = categories.get(gq.category, 0) + 1
        difficulties[gq.difficulty] += 1
    
    summary = [
        f"=== Gold Queries Summary ===",
        f"Total: {len(GOLD_QUERIES)} queries",
        f"\nBy Category:",
    ]
    
    for cat, count in sorted(categories.items()):
        summary.append(f"  - {cat}: {count}")
    
    summary.append(f"\nBy Difficulty:")
    for diff, count in difficulties.items():
        summary.append(f"  - {diff}: {count}")
    
    return "\n".join(summary)


if __name__ == "__main__":
    print(get_test_summary())
    print("\n" + "=" * 50)
    
    for gq in GOLD_QUERIES[:3]:
        print(f"\n📝 {gq.id}: {gq.question}")
        print(f"   Category: {gq.category}, Difficulty: {gq.difficulty}")
        print(f"   Expected columns: {gq.expected_columns}")
