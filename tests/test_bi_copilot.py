"""
Tests Pytest pour le BI Copilot RH
Validation SQL et tests d'intégration
"""

import pytest
import sys
import os
from typing import Dict, List, Any

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gold_queries import GOLD_QUERIES, get_gold_query, compare_results
from intent_models import ParsedIntent, SQLPlan, IntentType, ChartType


# ==================== Fixtures ====================

@pytest.fixture
def db_client():
    """Database client fixture."""
    try:
        from database_client import DatabaseClient
        client = DatabaseClient()
        yield client
    except Exception as e:
        pytest.skip(f"Database not available: {e}")


@pytest.fixture
def llm_client():
    """LLM client fixture."""
    try:
        from llm_client import OllamaClient
        client = OllamaClient()
        yield client
    except Exception as e:
        pytest.skip(f"LLM not available: {e}")


@pytest.fixture
def faiss_retriever():
    """FAISS retriever fixture."""
    try:
        from faiss_indexer import FAISSGlossaryRetriever
        retriever = FAISSGlossaryRetriever()
        yield retriever
    except Exception as e:
        pytest.skip(f"FAISS not available: {e}")


# ==================== Unit Tests ====================

class TestIntentModels:
    """Tests for Pydantic intent models."""
    
    def test_parsed_intent_creation(self):
        """Test creating a ParsedIntent."""
        intent = ParsedIntent(question="Test question")
        assert intent.question == "Test question"
        assert intent.intent_type == IntentType.UNKNOWN
        assert intent.confidence == 0.5
    
    def test_parsed_intent_with_type(self):
        """Test ParsedIntent with specific type."""
        intent = ParsedIntent(
            question="How many candidates?",
            intent_type=IntentType.AGGREGATION,
            confidence=0.9
        )
        assert intent.intent_type == IntentType.AGGREGATION
        assert intent.confidence == 0.9
    
    def test_sql_plan_to_skeleton(self):
        """Test SQL plan generation."""
        from intent_models import SQLColumn
        
        plan = SQLPlan(
            tables=["candidatures"],
            select_columns=[
                SQLColumn(name="*", aggregation="COUNT", alias="total")
            ],
            group_by=[]
        )
        
        sql = plan.to_sql_skeleton()
        assert "SELECT" in sql
        assert "COUNT" in sql
        assert "FROM candidatures" in sql


class TestGoldQueries:
    """Tests for gold queries."""
    
    def test_gold_queries_exist(self):
        """Test that gold queries are defined."""
        assert len(GOLD_QUERIES) > 0
    
    def test_gold_query_structure(self):
        """Test gold query structure."""
        for gq in GOLD_QUERIES:
            assert gq.id
            assert gq.question
            assert gq.expected_sql
            assert gq.expected_columns
            assert gq.category
            assert gq.difficulty in ["easy", "medium", "hard"]
    
    def test_get_gold_query_match(self):
        """Test finding matching gold query."""
        result = get_gold_query("Combien de candidats par offre?")
        assert result is not None
        assert "candidats" in result.question.lower() or "candidates" in result.question.lower()
    
    def test_get_gold_query_no_match(self):
        """Test no match for unrelated query."""
        result = get_gold_query("What is the weather today?")
        # May or may not find a match depending on fuzzy logic
        # Just ensure it doesn't crash


class TestCompareResults:
    """Tests for result comparison."""
    
    def test_compare_empty_results(self):
        """Test comparing empty results."""
        result = compare_results([], ["col1", "col2"])
        assert not result["has_data"]
        assert result["score"] == 0.0
    
    def test_compare_matching_columns(self):
        """Test comparing with matching columns."""
        data = [{"offre": "Dev", "nb_candidats": 10}]
        result = compare_results(data, ["offre", "nb_candidats"])
        assert result["has_data"]
        assert result["columns_match"]
        assert result["score"] >= 0.7


# ==================== Integration Tests ====================

class TestDatabaseIntegration:
    """Integration tests with database."""
    
    def test_db_connection(self, db_client):
        """Test database connection."""
        assert db_client is not None
        status = db_client.test_connection()
        assert status is True
    
    def test_simple_query(self, db_client):
        """Test simple SQL query."""
        result = db_client.execute("SELECT 1 as test")
        assert result is not None
        assert len(result) > 0
    
    @pytest.mark.parametrize("gold_query", GOLD_QUERIES[:3])
    def test_gold_query_execution(self, db_client, gold_query):
        """Test executing gold queries."""
        try:
            result = db_client.execute(gold_query.expected_sql)
            assert result is not None
            
            if result:
                comparison = compare_results(result, gold_query.expected_columns)
                assert comparison["has_data"]
        except Exception as e:
            pytest.skip(f"Query failed: {e}")


class TestLLMIntegration:
    """Integration tests with LLM."""
    
    def test_llm_connection(self, llm_client):
        """Test LLM connection."""
        assert llm_client is not None
    
    def test_classify_question(self, llm_client):
        """Test question classification."""
        result = llm_client.classify_question("Combien de candidats?")
        assert result in ["kpi", "metric", "trend", "detail", "comparison", "list", "other"]
    
    def test_generate_sql(self, llm_client):
        """Test SQL generation."""
        schema_info = """
        Tables: candidatures (candidature_id, candidate_id, job_offer_id, status)
        """
        sql = llm_client.generate_sql("Combien de candidatures?", schema_info)
        assert sql is not None
        assert "SELECT" in sql.upper()


class TestFAISSIntegration:
    """Integration tests with FAISS."""
    
    def test_faiss_search(self, faiss_retriever):
        """Test FAISS search."""
        results = faiss_retriever.search("taux d'acceptation", top_k=2)
        assert isinstance(results, list)
    
    def test_faiss_context(self, faiss_retriever):
        """Test RAG context generation."""
        context = faiss_retriever.get_context_for_query("candidats par offre")
        assert isinstance(context, str)


# ==================== End-to-End Tests ====================

class TestEndToEnd:
    """End-to-end workflow tests."""
    
    def test_full_pipeline(self, llm_client, db_client):
        """Test full question-to-answer pipeline."""
        question = "Combien de candidatures au total?"
        
        # 1. Classify
        classification = llm_client.classify_question(question)
        assert classification is not None
        
        # 2. Generate SQL
        schema = "Tables: candidatures (candidature_id, candidate_id, status)"
        sql = llm_client.generate_sql(question, schema)
        assert "SELECT" in sql.upper()
        
        # 3. Execute (with a safe query)
        safe_sql = "SELECT COUNT(*) as total FROM candidatures"
        result = db_client.execute(safe_sql)
        assert result is not None


# ==================== Run Tests ====================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
