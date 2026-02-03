#!/usr/bin/env python3
"""
Tests pour le module cache_manager
"""

import pytest
from cache_manager import CacheManager, sql_cache, llm_cache
import time


class TestCacheManager:
    """Tests pour CacheManager"""
    
    def setup_method(self):
        """Setup avant chaque test"""
        self.cache = CacheManager(max_size=10, default_ttl_minutes=1)
    
    def teardown_method(self):
        """Cleanup après chaque test"""
        self.cache.clear()
    
    def test_set_and_get(self):
        """Test set et get basique"""
        self.cache.set("key1", "value1")
        assert self.cache.get("key1") == "value1"
    
    def test_get_missing_key(self):
        """Test get sur clé inexistante"""
        assert self.cache.get("missing_key") is None
    
    def test_ttl_expiration(self):
        """Test expiration TTL"""
        self.cache.set("temp_key", "temp_value", ttl_minutes=0.01)  # 0.6 secondes
        assert self.cache.get("temp_key") == "temp_value"
        
        time.sleep(1)  # Attendre expiration
        assert self.cache.get("temp_key") is None
    
    def test_max_size_eviction(self):
        """Test éviction quand max_size atteint"""
        # Remplir le cache
        for i in range(15):
            self.cache.set(f"key{i}", f"value{i}")
        
        # Le cache ne devrait pas dépasser max_size
        assert self.cache.get_stats()['size'] <= 10
    
    def test_cache_stats(self):
        """Test statistiques du cache"""
        self.cache.set("key1", "value1")
        self.cache.get("key1")  # hit
        self.cache.get("missing")  # miss
        
        stats = self.cache.get_stats()
        assert stats['hits'] == 1
        assert stats['misses'] == 1
        assert stats['sets'] == 1
    
    def test_delete(self):
        """Test suppression"""
        self.cache.set("key1", "value1")
        assert self.cache.delete("key1") is True
        assert self.cache.get("key1") is None
        assert self.cache.delete("key1") is False  # Déjà supprimé
    
    def test_clear(self):
        """Test vidage complet"""
        for i in range(5):
            self.cache.set(f"key{i}", f"value{i}")
        
        self.cache.clear()
        assert self.cache.get_stats()['size'] == 0


class TestSQLCacheManager:
    """Tests pour SQLCacheManager"""
    
    def setup_method(self):
        """Setup avant chaque test"""
        sql_cache.clear()
    
    def test_cache_query_result(self):
        """Test cache de résultat SQL"""
        sql = "SELECT * FROM test"
        result = [{"id": 1, "name": "test"}]
        
        sql_cache.cache_query_result(sql, result)
        cached = sql_cache.get_query_result(sql)
        
        assert cached == result
    
    def test_different_queries(self):
        """Test que différentes requêtes sont indépendantes"""
        sql1 = "SELECT * FROM table1"
        sql2 = "SELECT * FROM table2"
        
        sql_cache.cache_query_result(sql1, [{"id": 1}])
        sql_cache.cache_query_result(sql2, [{"id": 2}])
        
        assert sql_cache.get_query_result(sql1)[0]['id'] == 1
        assert sql_cache.get_query_result(sql2)[0]['id'] == 2


class TestLLMCacheManager:
    """Tests pour LLMCacheManager"""
    
    def setup_method(self):
        """Setup avant chaque test"""
        llm_cache.clear()
    
    def test_cache_llm_response(self):
        """Test cache de réponse LLM"""
        prompt = "What is 2+2?"
        model = "llama3.1:8b"
        response = "4"
        
        llm_cache.cache_llm_response(prompt, model, response)
        cached = llm_cache.get_llm_response(prompt, model)
        
        assert cached == response
    
    def test_different_models(self):
        """Test que différents modèles sont distincts"""
        prompt = "Hello"
        
        llm_cache.cache_llm_response(prompt, "model1", "response1")
        llm_cache.cache_llm_response(prompt, "model2", "response2")
        
        assert llm_cache.get_llm_response(prompt, "model1") == "response1"
        assert llm_cache.get_llm_response(prompt, "model2") == "response2"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
