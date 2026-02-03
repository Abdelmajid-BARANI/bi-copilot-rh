#!/usr/bin/env python3
"""
BI Copilot RH - Intelligent HR Decision Support System
Combines NLP (Ollama LLM), RAG, SQL Analytics (PostgreSQL), and Visualization

Version: 2.0 - Intégration Ollama + PostgreSQL
"""

import yaml
import json
import logging
from datetime import datetime
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum

# Imports locaux
from config import config
from llm_client import OllamaClient, ollama_client
from database_client import DatabaseClient, db_client

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class QuestionType(Enum):
    """Types of HR questions the copilot can handle"""
    COMPARISON = "comparison"          # Compare metrics across groups
    TREND = "trend"                    # Temporal evolution
    DISTRIBUTION = "distribution"      # Breakdown/composition
    RANKING = "ranking"                # Top N analysis
    AGGREGATION = "aggregation"        # Summary statistics
    DETAIL = "detail"                  # Specific record lookup
    UNKNOWN = "unknown"


@dataclass
class CopilotResponse:
    """Structured response from BI Copilot"""
    question: str
    question_type: QuestionType
    glossary_context: List[Dict]
    sql_generated: str
    sql_valid: bool
    results: List[Dict]
    chart_recommendation: Dict
    analysis: str
    created_at: str
    execution_time_ms: float
    llm_used: bool = False
    db_used: bool = False


class BICopilotRH:
    """
    Intelligent HR BI Assistant
    Combines:
    - Ollama LLM (llama3.1:8b) for NLP and SQL generation
    - PostgreSQL for real data queries
    - RAG glossary for business context
    """
    
    def __init__(self, glossary_path: str = 'hr_business_glossary.yaml'):
        """Initialize BI Copilot with glossary, LLM, and database"""
        self.glossary_path = glossary_path
        self.glossary = self._load_glossary()
        
        # Clients
        self.llm = ollama_client
        self.db = db_client
        
        # Validators
        self._init_validators()
        
        # État des services
        self.llm_available = self.llm.is_available()
        self.db_available = self._check_db()
        
        logger.info(f"BI Copilot initialized:")
        logger.info(f"  - Glossary: {len(self.glossary)} terms")
        logger.info(f"  - LLM (Ollama): {'✓ Disponible' if self.llm_available else '✗ Non disponible'}")
        logger.info(f"  - Database (PostgreSQL): {'✓ Connectée' if self.db_available else '✗ Non connectée'}")
    
    def _load_glossary(self) -> Dict:
        """Load HR business glossary"""
        try:
            with open(self.glossary_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
            return {term['id']: term for term in data.get('glossary', [])}
        except Exception as e:
            logger.error(f"Failed to load glossary: {e}")
            return {}
    
    def _check_db(self) -> bool:
        """Vérifie la connexion à la base de données"""
        success, msg = self.db.test_connection()
        if success:
            logger.info(f"PostgreSQL connecté: {msg[:50]}...")
        else:
            logger.warning(f"PostgreSQL non connecté: {msg}")
        return success
    
    def _init_validators(self):
        """Initialize security and business rule validators"""
        try:
            from security_validator import SecurityValidator
            from business_error_manager import BusinessErrorManager
            self.security_validator = SecurityValidator()
            self.error_manager = BusinessErrorManager()
            logger.info("Validators initialized successfully")
        except ImportError as e:
            logger.warning(f"Validators not available: {e}")
            self.security_validator = None
            self.error_manager = None
    
    def get_status(self) -> Dict:
        """Retourne l'état des services"""
        return {
            'llm_available': self.llm_available,
            'llm_model': config.ollama.model,
            'db_available': self.db_available,
            'db_name': config.db.database,
            'glossary_terms': len(self.glossary)
        }
    
    def get_llm_status(self) -> Dict:
        """Retourne le statut du LLM Ollama"""
        return {
            'available': self.llm_available,
            'model': config.ollama.model,
            'base_url': config.ollama.base_url
        }
    
    def get_db_status(self) -> Dict:
        """Retourne le statut de la base PostgreSQL"""
        return {
            'connected': self.db_available,
            'database': config.db.database,
            'host': config.db.host
        }
    
    def process_question(self, question: str) -> CopilotResponse:
        """
        Process an HR question end-to-end
        
        Flow:
        1. Classify question type (LLM ou règles)
        2. Retrieve relevant glossary terms (RAG)
        3. Generate SQL (LLM ou templates)
        4. Validate SQL security
        5. Execute query (PostgreSQL ou mock)
        6. Return structured response
        """
        import time
        start_time = time.time()
        
        llm_used = False
        db_used = False
        
        # Step 1: Classify question type
        if self.llm_available:
            question_type_str = self.llm.classify_question(question)
            question_type = QuestionType(question_type_str) if question_type_str in [e.value for e in QuestionType] else QuestionType.UNKNOWN
            llm_used = True
            logger.info(f"Question classifiée par LLM: {question_type.value}")
            
            # Fallback sur les règles si LLM retourne unknown
            if question_type == QuestionType.UNKNOWN:
                question_type = self._classify_question_rules(question)
                logger.info(f"LLM returned unknown, fallback to rules: {question_type.value}")
        else:
            question_type = self._classify_question_rules(question)
            logger.info(f"Question classifiée par règles: {question_type.value}")
        
        # Step 2: Retrieve glossary context (RAG)
        glossary_context = self._retrieve_glossary_context(question)
        logger.info(f"RAG: {len(glossary_context)} termes du glossaire récupérés")
        
        # Step 3: Generate SQL
        if self.llm_available:
            schema_context = self._get_schema_context()
            glossary_text = self._format_glossary_for_llm(glossary_context)
            sql_generated = self.llm.generate_sql(question, schema_context, glossary_text)
            llm_used = True
            
            # Fallback sur les règles si le LLM échoue
            if "Erreur de génération SQL" in sql_generated or "error" in sql_generated.lower():
                logger.warning("LLM SQL generation failed, falling back to rules")
                sql_generated = self._generate_sql_template(question_type, glossary_context, question)
                llm_used = False
        else:
            sql_generated = self._generate_sql_template(question_type, glossary_context, question)
        
        logger.info(f"SQL généré: {sql_generated[:100]}...")
        
        # Step 4: Validate SQL security
        sql_valid = self._validate_sql(sql_generated)
        logger.info(f"Validation SQL: {'✓' if sql_valid else '✗'}")
        
        # Step 5: Execute query
        if sql_valid and self.db_available:
            query_result = self.db.execute_query(sql_generated)
            if query_result.success:
                results = query_result.rows
                db_used = True
                logger.info(f"Requête exécutée: {query_result.row_count} résultats")
            else:
                logger.warning(f"Erreur SQL: {query_result.error}")
                results = self._get_mock_results(question_type)
        else:
            results = self._get_mock_results(question_type)
        
        execution_time = (time.time() - start_time) * 1000
        
        response = CopilotResponse(
            question=question,
            question_type=question_type,
            glossary_context=glossary_context,
            sql_generated=sql_generated,
            sql_valid=sql_valid,
            results=results,
            chart_recommendation={},
            analysis="",
            created_at=datetime.now().isoformat(),
            execution_time_ms=execution_time,
            llm_used=llm_used,
            db_used=db_used
        )
        
        return response
    
    def _classify_question_rules(self, question: str) -> QuestionType:
        """Classification par règles (fallback si LLM non disponible)"""
        question_lower = question.lower()
        
        if any(word in question_lower for word in ['évolution', 'tendance', 'timeline', 'over time', 'historique', 'mois', 'année']):
            return QuestionType.TREND
        if any(word in question_lower for word in ['comparaison', 'versus', 'vs', 'comparer', 'différence', 'par']):
            return QuestionType.COMPARISON
        if any(word in question_lower for word in ['répartition', 'distribution', 'composition', 'breakdown']):
            return QuestionType.DISTRIBUTION
        if any(word in question_lower for word in ['top', 'classement', 'ranking', 'meilleur', 'plus']):
            return QuestionType.RANKING
        if any(word in question_lower for word in ['total', 'nombre', 'moyenne', 'somme', 'count', 'combien']):
            return QuestionType.AGGREGATION
        if any(word in question_lower for word in ['détail', 'specifique', 'qui', 'quel']):
            return QuestionType.DETAIL
        
        return QuestionType.UNKNOWN
    
    def _retrieve_glossary_context(self, question: str) -> List[Dict]:
        """RAG - Retrieve relevant glossary terms with improved matching"""
        relevant_terms = []
        question_lower = question.lower()
        question_words = set(question_lower.split())
        
        # Détection des intentions spécifiques
        is_count_query = any(w in question_lower for w in ['nombre', 'combien', 'total', 'count', 'compter'])
        is_rate_query = any(w in question_lower for w in ['taux', 'pourcentage', 'ratio', '%'])
        
        # Keywords mapping to KPI IDs - contextuel
        keyword_mapping = {
            'compétence': 'kpi_top_skills',
            'compétences': 'kpi_top_skills',
            'skill': 'kpi_top_skills',
            'skills': 'kpi_top_skills',
            'acceptation': 'kpi_acceptance_rate',
            'rejet': 'kpi_acceptance_rate',
            'délai': 'kpi_recruitment_lead_time',
            'recrutement': 'kpi_recruitment_lead_time',
            'entretien': 'interview_success',
            'entretiens': 'kpi_interviews_per_hr',
            'candidat': 'candidate_active',
            'candidats': 'kpi_candidates_per_offer',
        }
        
        # Mapping contextuel pour "candidature(s)"
        if 'candidature' in question_lower or 'candidatures' in question_lower:
            if is_count_query:
                keyword_mapping['candidature'] = 'kpi_candidates_per_offer'
                keyword_mapping['candidatures'] = 'kpi_candidates_per_offer'
            elif is_rate_query:
                keyword_mapping['candidature'] = 'kpi_acceptance_rate'
                keyword_mapping['candidatures'] = 'kpi_acceptance_rate'
            else:
                keyword_mapping['candidature'] = 'kpi_candidates_per_offer'
                keyword_mapping['candidatures'] = 'kpi_candidates_per_offer'
        
        # First pass: direct keyword mapping
        for word in question_words:
            if word in keyword_mapping:
                term_id = keyword_mapping[word]
                if term_id in self.glossary and term_id not in [t.get('id') for t in relevant_terms]:
                    term = self.glossary[term_id]
                    relevant_terms.append({
                        'id': term_id,
                        'term': term['term'],
                        'definition': term['definition'],
                        'category': term['category'],
                        'formula': term.get('formula', ''),
                        'sql_mapping': term.get('sql_mapping', ''),
                        'sql_example': term.get('sql_example', '')
                    })
        
        # Second pass: check term names and aliases
        for term_id, term in self.glossary.items():
            if term_id in [t.get('id') for t in relevant_terms]:
                continue
                
            term_name = term['term'].lower()
            aliases = [a.lower() for a in term.get('aliases', [])]
            
            # Check if term name or any alias is in question
            if (term_name in question_lower or 
                any(alias in question_lower for alias in aliases)):
                relevant_terms.append({
                    'id': term_id,
                    'term': term['term'],
                    'definition': term['definition'],
                    'category': term['category'],
                    'formula': term.get('formula', ''),
                    'sql_mapping': term.get('sql_mapping', ''),
                    'sql_example': term.get('sql_example', '')
                })
        
        return relevant_terms[:3]
    
    def _get_schema_context(self) -> str:
        """Récupère le contexte du schéma pour le LLM"""
        if self.db_available:
            return self.db.get_schema_info()
        
        # Schéma par défaut si DB non disponible
        return """
-- TABLES PRINCIPALES --

-- Table: fact_candidature
  candidature_id: integer NOT NULL
  candidate_id: integer NOT NULL
  job_offer_id: integer NOT NULL
  application_date_id: integer
  decision_date_id: integer
  status: varchar(50)
  cv_score: numeric

-- Table: dim_candidate
  candidate_id: integer NOT NULL
  name: varchar(100)
  email: varchar(100)
  skills: text

-- Table: dim_job_offer
  job_offer_id: integer NOT NULL
  title: varchar(200)
  domain: varchar(100)
  location: varchar(100)

-- VUES KPI --
v_kpi_candidates_per_offer
v_kpi_acceptance_rejection_rate
v_kpi_recruitment_lead_time
v_kpi_interviews_per_hr
v_kpi_top_skills_demanded
v_kpi_cv_by_domain_and_skill
"""
    
    def _format_glossary_for_llm(self, glossary_context: List[Dict]) -> str:
        """Formate le contexte glossaire pour le LLM"""
        if not glossary_context:
            return "Aucun terme métier spécifique identifié."
        
        text = []
        for term in glossary_context:
            text.append(f"• {term['term']}:")
            text.append(f"  Définition: {term['definition'][:200]}")
            if term.get('formula'):
                text.append(f"  Formule: {term['formula'][:100]}")
            if term.get('sql_example'):
                text.append(f"  SQL EXEMPLE (à utiliser):")
                text.append(f"  {term['sql_example'][:300]}")
            elif term.get('sql_mapping'):
                text.append(f"  SQL Mapping:")
                text.append(f"  {term['sql_mapping'][:200]}")
        
        return "\n".join(text)
    
    def _generate_sql_template(self, question_type: QuestionType, glossary_context: List[Dict], question: str = "") -> str:
        """Génération SQL par templates (fallback si LLM non disponible)"""
        
        question_lower = question.lower() if question else ""
        
        # Utiliser le SQL du glossaire si disponible
        for term in glossary_context:
            if term.get('sql_example'):
                return term['sql_example'].strip()
            if term.get('sql_mapping'):
                return term['sql_mapping'].strip()
        
        # Templates spéciaux basés sur les mots-clés de la question
        if any(w in question_lower for w in ['nombre total', 'combien de candidature', 'total candidature', 'count candidature']):
            return """
SELECT COUNT(*) as total_candidatures
FROM fact_candidature;"""
        
        if any(w in question_lower for w in ['nombre de candidat', 'combien de candidat', 'total candidat']):
            return """
SELECT COUNT(*) as total_candidats
FROM dim_candidate;"""
        
        if any(w in question_lower for w in ["nombre d'offre", "combien d'offre", "total offre"]):
            return """
SELECT COUNT(*) as total_offres
FROM dim_job_offer;"""
        
        if any(w in question_lower for w in ["nombre d'entretien", "combien d'entretien", "total entretien"]):
            return """
SELECT COUNT(*) as total_entretiens
FROM fact_interview;"""
        
        # Templates par type
        templates = {
            QuestionType.COMPARISON: """
SELECT 
    domain as categorie,
    COUNT(*) as total,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER(), 2) as pourcentage
FROM v_kpi_candidates_per_offer
GROUP BY domain
ORDER BY total DESC
LIMIT 100;""",
            
            QuestionType.TREND: """
SELECT 
    DATE_TRUNC('month', application_date)::DATE as mois,
    COUNT(*) as candidatures
FROM fact_candidature fc
JOIN dim_time dt ON fc.application_date_id = dt.date_key
GROUP BY DATE_TRUNC('month', application_date)
ORDER BY mois
LIMIT 100;""",
            
            QuestionType.DISTRIBUTION: """
SELECT 
    status as statut,
    COUNT(*) as nombre,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER(), 2) as pourcentage
FROM fact_candidature
GROUP BY status
LIMIT 100;""",
            
            QuestionType.RANKING: """
SELECT 
    jo.title as poste,
    COUNT(*) as candidatures
FROM fact_candidature fc
JOIN dim_job_offer jo ON fc.job_offer_id = jo.job_offer_id
GROUP BY jo.title
ORDER BY candidatures DESC
LIMIT 10;""",
            
            QuestionType.AGGREGATION: """
SELECT 
    COUNT(*) as total_candidatures,
    COUNT(DISTINCT candidate_id) as candidats_uniques,
    COUNT(DISTINCT job_offer_id) as offres_concernees,
    ROUND(AVG(cv_score), 2) as score_cv_moyen
FROM fact_candidature;""",
        }
        
        return templates.get(question_type, "SELECT * FROM v_kpi_candidates_per_offer LIMIT 100;").strip()
    
    def _validate_sql(self, sql: str) -> bool:
        """Validate SQL security"""
        if self.security_validator:
            try:
                ctx = self.security_validator.validate(sql)
                return ctx.is_valid()
            except:
                pass
        
        sql_upper = sql.upper()
        dangerous = ['INSERT', 'UPDATE', 'DELETE', 'DROP', 'ALTER', 'TRUNCATE', 'CREATE', 'GRANT']
        return not any(kw in sql_upper for kw in dangerous)
    
    def _get_mock_results(self, question_type: QuestionType) -> List[Dict]:
        """Mock results (fallback si DB non disponible)"""
        mock_data = {
            QuestionType.COMPARISON: [
                {'categorie': 'Software Engineering', 'total': 485, 'pourcentage': 32.4},
                {'categorie': 'Data', 'total': 342, 'pourcentage': 22.8},
                {'categorie': 'DevOps', 'total': 198, 'pourcentage': 13.2},
            ],
            QuestionType.TREND: [
                {'mois': '2025-07', 'candidatures': 145},
                {'mois': '2025-08', 'candidatures': 178},
                {'mois': '2025-09', 'candidatures': 212},
                {'mois': '2025-10', 'candidatures': 256},
                {'mois': '2025-11', 'candidatures': 298},
                {'mois': '2025-12', 'candidatures': 342},
            ],
            QuestionType.DISTRIBUTION: [
                {'statut': 'Acceptées', 'nombre': 403, 'pourcentage': 26.9},
                {'statut': 'Rejetées', 'nombre': 654, 'pourcentage': 43.6},
                {'statut': 'En attente', 'nombre': 312, 'pourcentage': 20.8},
            ],
            QuestionType.RANKING: [
                {'poste': 'Senior Python Developer', 'candidatures': 148},
                {'poste': 'Data Scientist', 'candidatures': 125},
                {'poste': 'Lead Software Engineer', 'candidatures': 112},
            ],
            QuestionType.AGGREGATION: [
                {'total_candidatures': 1499, 'acceptees': 403, 'score_cv_moyen': 72.4},
            ],
        }
        return mock_data.get(question_type, [{'info': 'Données mock'}])
    
    def generate_analysis(self, response: CopilotResponse) -> str:
        """Génère une analyse avec le LLM si disponible"""
        if self.llm_available and response.results:
            return self.llm.generate_analysis(
                response.question,
                response.results,
                response.question_type.value
            )
        return self._generate_analysis_rules(response)
    
    def _generate_analysis_rules(self, response: CopilotResponse) -> str:
        """Analyse par règles (fallback)"""
        if not response.results:
            return "Aucune donnée disponible pour l'analyse."
        
        n_results = len(response.results)
        return f"""📊 **Analyse automatique**

📈 **Résumé:**
• {n_results} enregistrements analysés
• Type d'analyse: {response.question_type.value}

🔍 **Insights:**
• Données extraites avec succès
• Recommandation: Examiner les tendances principales

✅ **Actions suggérées:**
• Approfondir l'analyse des écarts
• Comparer avec les périodes précédentes"""
    
    def format_response(self, response: CopilotResponse) -> str:
        """Format response for display"""
        glossary_defs = "\n".join([
            f"  • {term['term']}: {term['definition'][:80]}..."
            for term in response.glossary_context
        ]) or "  Aucune correspondance glossaire"
        
        status_llm = "✓ Ollama" if response.llm_used else "✗ Règles"
        status_db = "✓ PostgreSQL" if response.db_used else "✗ Mock data"
        
        return f"""
╔══════════════════════════════════════════════════════════════════╗
║                    BI COPILOT RH - RÉSULTAT                      ║
╠══════════════════════════════════════════════════════════════════╣
║  LLM: {status_llm:15} │ Database: {status_db:15}     ║
╚══════════════════════════════════════════════════════════════════╝

📝 **Question RH:**
{response.question}

📚 **Contexte métier (RAG):**
{glossary_defs}

🔍 **SQL généré:**
```sql
{response.sql_generated}
```

✅ **Validation:** {'Requête sécurisée ✓' if response.sql_valid else 'Requête non sécurisée ✗'}

📊 **Résultats:** {len(response.results)} enregistrements

⏱️  **Temps:** {response.execution_time_ms:.2f}ms
"""


# Demo
if __name__ == "__main__":
    print("\n" + "="*70)
    print("BI COPILOT RH - Test avec Ollama + PostgreSQL")
    print("="*70)
    
    copilot = BICopilotRH()
    
    # Afficher l'état
    status = copilot.get_status()
    print(f"\n📊 État des services:")
    print(f"  • LLM ({status['llm_model']}): {'✓' if status['llm_available'] else '✗'}")
    print(f"  • DB ({status['db_name']}): {'✓' if status['db_available'] else '✗'}")
    print(f"  • Glossaire: {status['glossary_terms']} termes")
    
    # Test questions
    questions = [
        "Combien de candidatures par offre?",
        "Top 5 postes avec le plus de candidatures?",
        "Quel est le taux d'acceptation?",
    ]
    
    for q in questions:
        print(f"\n{'='*70}")
        response = copilot.process_question(q)
        print(copilot.format_response(response))
        
        # Générer analyse
        analysis = copilot.generate_analysis(response)
        print(f"\n📈 **Analyse:**\n{analysis}")
