#!/usr/bin/env python3
"""
Tests pour le module metrics_monitor
"""

import pytest
from metrics_monitor import MetricsMonitor
import time


class TestMetricsMonitor:
    """Tests pour MetricsMonitor"""
    
    def setup_method(self):
        """Setup avant chaque test"""
        self.monitor = MetricsMonitor(metrics_dir="test_metrics")
        self.monitor.queries.clear()
        self.monitor.counters = {
            'total_queries': 0,
            'successful_queries': 0,
            'failed_queries': 0,
            'llm_calls': 0,
            'db_calls': 0,
            'cache_hits': 0,
            'cache_misses': 0
        }
    
    def test_record_query(self):
        """Test enregistrement d'une requête"""
        self.monitor.record_query(
            question="Test question",
            question_type="aggregation",
            execution_time_ms=100.5,
            success=True,
            llm_used=True,
            db_used=True,
            results_count=10
        )
        
        assert len(self.monitor.queries) == 1
        assert self.monitor.counters['total_queries'] == 1
        assert self.monitor.counters['successful_queries'] == 1
        assert self.monitor.counters['llm_calls'] == 1
        assert self.monitor.counters['db_calls'] == 1
    
    def test_record_failed_query(self):
        """Test enregistrement d'une requête échouée"""
        self.monitor.record_query(
            question="Failed question",
            question_type="unknown",
            execution_time_ms=50.0,
            success=False,
            llm_used=False,
            db_used=False,
            results_count=0,
            error_message="Test error"
        )
        
        assert self.monitor.counters['failed_queries'] == 1
        assert self.monitor.queries[0].error_message == "Test error"
    
    def test_performance_stats(self):
        """Test statistiques de performance"""
        # Enregistrer plusieurs requêtes avec temps différents
        times = [100, 200, 150, 300, 250]
        for t in times:
            self.monitor.record_query(
                question=f"Query {t}",
                question_type="aggregation",
                execution_time_ms=float(t),
                success=True,
                llm_used=True,
                db_used=True,
                results_count=1
            )
        
        stats = self.monitor.get_performance_stats()
        
        assert stats['avg_execution_time_ms'] == 200.0
        assert stats['median_execution_time_ms'] == 200.0
        assert stats['min_execution_time_ms'] == 100.0
        assert stats['max_execution_time_ms'] == 300.0
    
    def test_success_rate(self):
        """Test calcul du taux de succès"""
        # 3 succès, 1 échec
        for i in range(3):
            self.monitor.record_query(
                question=f"Success {i}",
                question_type="aggregation",
                execution_time_ms=100.0,
                success=True,
                llm_used=True,
                db_used=True,
                results_count=1
            )
        
        self.monitor.record_query(
            question="Failure",
            question_type="unknown",
            execution_time_ms=100.0,
            success=False,
            llm_used=False,
            db_used=False,
            results_count=0
        )
        
        stats = self.monitor.get_success_rate()
        
        assert stats['success_rate_percent'] == 75.0
        assert stats['failure_rate_percent'] == 25.0
        assert stats['total_queries'] == 4
    
    def test_usage_by_type(self):
        """Test usage par type de question"""
        types = ['aggregation', 'trend', 'aggregation', 'comparison']
        
        for qtype in types:
            self.monitor.record_query(
                question=f"Question {qtype}",
                question_type=qtype,
                execution_time_ms=100.0,
                success=True,
                llm_used=True,
                db_used=True,
                results_count=1
            )
        
        usage = self.monitor.get_usage_by_type()
        
        assert usage['aggregation'] == 2
        assert usage['trend'] == 1
        assert usage['comparison'] == 1
    
    def test_popular_questions(self):
        """Test questions populaires"""
        # Poser plusieurs fois la même question
        for _ in range(3):
            self.monitor.record_query(
                question="Combien de candidats?",
                question_type="aggregation",
                execution_time_ms=100.0,
                success=True,
                llm_used=True,
                db_used=True,
                results_count=1
            )
        
        for _ in range(2):
            self.monitor.record_query(
                question="Taux d'acceptation?",
                question_type="aggregation",
                execution_time_ms=100.0,
                success=True,
                llm_used=True,
                db_used=True,
                results_count=1
            )
        
        popular = self.monitor.get_popular_questions(limit=2)
        
        assert len(popular) == 2
        assert popular[0]['count'] == 3
        assert popular[1]['count'] == 2
    
    def test_comprehensive_report(self):
        """Test rapport complet"""
        # Enregistrer quelques requêtes
        for i in range(5):
            self.monitor.record_query(
                question=f"Question {i}",
                question_type="aggregation",
                execution_time_ms=100.0 + i * 10,
                success=True,
                llm_used=True,
                db_used=True,
                results_count=1
            )
        
        report = self.monitor.get_comprehensive_report()
        
        assert 'overview' in report
        assert 'performance' in report
        assert 'success_rate' in report
        assert 'usage_by_type' in report
        assert 'llm_db_usage' in report
        
        assert report['overview']['total_queries'] == 5


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
