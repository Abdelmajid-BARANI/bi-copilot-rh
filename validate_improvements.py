#!/usr/bin/env python3
"""
Script de validation des améliorations
Teste rapidement tous les nouveaux modules
"""

import sys
from pathlib import Path

# Ajouter le répertoire parent au path
sys.path.insert(0, str(Path(__file__).parent.parent))


def test_error_handler():
    """Test du module error_handler"""
    print("\n🛡️  Test Error Handler...")
    try:
        from error_handler import error_handler, ErrorCategory
        
        # Test basique
        try:
            raise ConnectionError("Test error")
        except Exception as e:
            error_info = error_handler.handle_error(e, ErrorCategory.DATABASE)
            assert error_info.user_message is not None
            assert len(error_info.suggestions) > 0
        
        print("   ✅ Error Handler fonctionne !")
        return True
    except Exception as e:
        print(f"   ❌ Erreur: {e}")
        return False


def test_cache_manager():
    """Test du module cache_manager"""
    print("\n⚡ Test Cache Manager...")
    try:
        from cache_manager import CacheManager, sql_cache, llm_cache
        
        # Test SQL cache
        sql_cache.cache_query_result("SELECT * FROM test", [{"id": 1}])
        result = sql_cache.get_query_result("SELECT * FROM test")
        assert result is not None
        
        # Test LLM cache
        llm_cache.cache_llm_response("Hello", "model1", "Hi there")
        response = llm_cache.get_llm_response("Hello", "model1")
        assert response == "Hi there"
        
        # Test stats
        stats = sql_cache.get_stats()
        assert 'hit_rate_percent' in stats
        
        print("   ✅ Cache Manager fonctionne !")
        return True
    except Exception as e:
        print(f"   ❌ Erreur: {e}")
        return False


def test_export_manager():
    """Test du module export_manager"""
    print("\n📥 Test Export Manager...")
    try:
        from export_manager import export_manager
        
        test_data = [
            {"name": "Test", "value": 123},
            {"name": "Test2", "value": 456}
        ]
        
        # Test CSV
        success, msg, data = export_manager.export_to_csv(test_data)
        assert success is True
        assert len(data) > 0
        
        # Test Excel
        success, msg, data = export_manager.export_to_excel(test_data)
        assert success is True
        
        # Test JSON
        success, msg, data = export_manager.export_to_json(test_data)
        assert success is True
        
        # Test Markdown
        success, msg, data = export_manager.export_to_markdown(test_data)
        assert success is True
        
        print("   ✅ Export Manager fonctionne !")
        return True
    except Exception as e:
        print(f"   ❌ Erreur: {e}")
        return False


def test_metrics_monitor():
    """Test du module metrics_monitor"""
    print("\n📊 Test Metrics Monitor...")
    try:
        from metrics_monitor import MetricsMonitor
        
        monitor = MetricsMonitor(metrics_dir="test_metrics_validation")
        
        # Enregistrer quelques requêtes
        for i in range(5):
            monitor.record_query(
                question=f"Test question {i}",
                question_type="aggregation",
                execution_time_ms=100.0 + i * 10,
                success=True,
                llm_used=True,
                db_used=True,
                results_count=10
            )
        
        # Vérifier les stats
        stats = monitor.get_performance_stats()
        assert stats['avg_execution_time_ms'] > 0
        
        success_rate = monitor.get_success_rate()
        assert success_rate['success_rate_percent'] == 100.0
        
        report = monitor.get_comprehensive_report()
        assert 'overview' in report
        
        print("   ✅ Metrics Monitor fonctionne !")
        return True
    except Exception as e:
        print(f"   ❌ Erreur: {e}")
        return False


def test_performance_utils():
    """Test du module performance_utils"""
    print("\n⚡ Test Performance Utils...")
    try:
        from performance_utils import timed_execution, memoize, retry_on_failure, profiler
        
        # Test @timed_execution
        @timed_execution
        def test_func():
            return "test"
        
        result = test_func()
        assert result == "test"
        
        # Test @memoize
        @memoize(ttl_seconds=60)
        def expensive_func(x):
            return x * 2
        
        assert expensive_func(5) == 10
        
        # Test profiler
        with profiler.profile("test_operation"):
            x = sum(range(1000))
        
        stats = profiler.get_stats()
        assert 'test_operation' in stats
        
        print("   ✅ Performance Utils fonctionne !")
        return True
    except Exception as e:
        print(f"   ❌ Erreur: {e}")
        return False


def check_dependencies():
    """Vérifie les dépendances"""
    print("\n📦 Vérification des dépendances...")
    
    required_packages = [
        'pandas',
        'openpyxl',
        'tabulate',
        'pytest'
    ]
    
    missing = []
    for package in required_packages:
        try:
            __import__(package)
            print(f"   ✅ {package}")
        except ImportError:
            print(f"   ❌ {package} (manquant)")
            missing.append(package)
    
    if missing:
        print(f"\n⚠️  Packages manquants: {', '.join(missing)}")
        print("   Installer avec: pip install " + " ".join(missing))
        return False
    
    return True


def main():
    """Fonction principale de validation"""
    print("=" * 60)
    print("🚀 VALIDATION DES AMÉLIORATIONS - BI COPILOT RH v2.1")
    print("=" * 60)
    
    results = {}
    
    # Vérifier les dépendances
    results['dependencies'] = check_dependencies()
    
    # Tester chaque module
    results['error_handler'] = test_error_handler()
    results['cache_manager'] = test_cache_manager()
    results['export_manager'] = test_export_manager()
    results['metrics_monitor'] = test_metrics_monitor()
    results['performance_utils'] = test_performance_utils()
    
    # Résumé
    print("\n" + "=" * 60)
    print("📋 RÉSUMÉ")
    print("=" * 60)
    
    total = len(results)
    passed = sum(1 for v in results.values() if v)
    
    for name, status in results.items():
        emoji = "✅" if status else "❌"
        print(f"{emoji} {name.replace('_', ' ').title()}")
    
    print(f"\n🎯 Résultat: {passed}/{total} tests réussis")
    
    if passed == total:
        print("\n🎉 TOUS LES MODULES FONCTIONNENT PARFAITEMENT !")
        print("✨ Le projet est prêt pour la production !")
        return 0
    else:
        print(f"\n⚠️  {total - passed} module(s) à corriger")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
