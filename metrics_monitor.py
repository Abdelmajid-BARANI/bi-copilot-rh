#!/usr/bin/env python3
"""
Metrics Monitor - Système de monitoring et métriques
Track performance, usage, et succès des requêtes
"""

import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from pathlib import Path
from collections import defaultdict
import statistics


logger = logging.getLogger(__name__)


@dataclass
class QueryMetric:
    """Métriques pour une requête unique"""
    timestamp: str
    question: str
    question_type: str
    execution_time_ms: float
    success: bool
    llm_used: bool
    db_used: bool
    results_count: int
    error_message: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None


class MetricsMonitor:
    """
    Système de monitoring et collecte de métriques
    
    Features:
    - Tracking des requêtes
    - Métriques de performance
    - Taux de succès
    - Usage patterns
    - Rapports automatiques
    """
    
    def __init__(self, metrics_dir: str = "metrics"):
        self.metrics_dir = Path(metrics_dir)
        self.metrics_dir.mkdir(exist_ok=True)
        
        # Métriques en mémoire
        self.queries: List[QueryMetric] = []
        self.start_time = datetime.now()
        
        # Compteurs
        self.counters = {
            'total_queries': 0,
            'successful_queries': 0,
            'failed_queries': 0,
            'llm_calls': 0,
            'db_calls': 0,
            'cache_hits': 0,
            'cache_misses': 0
        }
        
        # Charger les métriques existantes
        self._load_metrics()
        
        logger.info(f"MetricsMonitor initialisé - Dir: {self.metrics_dir}")
    
    def record_query(self, 
                    question: str,
                    question_type: str,
                    execution_time_ms: float,
                    success: bool,
                    llm_used: bool,
                    db_used: bool,
                    results_count: int,
                    error_message: Optional[str] = None,
                    user_id: Optional[str] = None,
                    session_id: Optional[str] = None):
        """
        Enregistre une requête
        
        Args:
            question: La question posée
            question_type: Type de question
            execution_time_ms: Temps d'exécution
            success: Si la requête a réussi
            llm_used: Si le LLM a été utilisé
            db_used: Si la DB a été utilisée
            results_count: Nombre de résultats
            error_message: Message d'erreur si échec
            user_id: Identifiant utilisateur
            session_id: Identifiant de session
        """
        metric = QueryMetric(
            timestamp=datetime.now().isoformat(),
            question=question,
            question_type=question_type,
            execution_time_ms=execution_time_ms,
            success=success,
            llm_used=llm_used,
            db_used=db_used,
            results_count=results_count,
            error_message=error_message,
            user_id=user_id,
            session_id=session_id
        )
        
        self.queries.append(metric)
        
        # Mettre à jour les compteurs
        self.counters['total_queries'] += 1
        if success:
            self.counters['successful_queries'] += 1
        else:
            self.counters['failed_queries'] += 1
        
        if llm_used:
            self.counters['llm_calls'] += 1
        if db_used:
            self.counters['db_calls'] += 1
        
        # Sauvegarder périodiquement
        if len(self.queries) % 10 == 0:
            self._save_metrics()
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Retourne les statistiques de performance"""
        if not self.queries:
            return {
                'avg_execution_time_ms': 0,
                'median_execution_time_ms': 0,
                'min_execution_time_ms': 0,
                'max_execution_time_ms': 0,
                'p95_execution_time_ms': 0,
                'p99_execution_time_ms': 0
            }
        
        execution_times = [q.execution_time_ms for q in self.queries]
        execution_times.sort()
        
        return {
            'avg_execution_time_ms': round(statistics.mean(execution_times), 2),
            'median_execution_time_ms': round(statistics.median(execution_times), 2),
            'min_execution_time_ms': round(min(execution_times), 2),
            'max_execution_time_ms': round(max(execution_times), 2),
            'p95_execution_time_ms': round(self._percentile(execution_times, 95), 2),
            'p99_execution_time_ms': round(self._percentile(execution_times, 99), 2)
        }
    
    def get_success_rate(self) -> Dict[str, float]:
        """Calcule le taux de succès"""
        total = self.counters['total_queries']
        if total == 0:
            return {
                'success_rate_percent': 0,
                'failure_rate_percent': 0,
                'total_queries': 0
            }
        
        success_rate = (self.counters['successful_queries'] / total) * 100
        failure_rate = (self.counters['failed_queries'] / total) * 100
        
        return {
            'success_rate_percent': round(success_rate, 2),
            'failure_rate_percent': round(failure_rate, 2),
            'total_queries': total,
            'successful_queries': self.counters['successful_queries'],
            'failed_queries': self.counters['failed_queries']
        }
    
    def get_usage_by_type(self) -> Dict[str, int]:
        """Usage par type de question"""
        usage = defaultdict(int)
        for query in self.queries:
            usage[query.question_type] += 1
        return dict(usage)
    
    def get_popular_questions(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Questions les plus fréquentes"""
        question_counts = defaultdict(int)
        for query in self.queries:
            question_counts[query.question.lower()] += 1
        
        popular = sorted(
            question_counts.items(),
            key=lambda x: x[1],
            reverse=True
        )[:limit]
        
        return [
            {'question': q, 'count': c}
            for q, c in popular
        ]
    
    def get_hourly_usage(self) -> Dict[int, int]:
        """Usage par heure de la journée"""
        hourly = defaultdict(int)
        for query in self.queries:
            hour = datetime.fromisoformat(query.timestamp).hour
            hourly[hour] += 1
        return dict(sorted(hourly.items()))
    
    def get_error_analysis(self) -> List[Dict[str, Any]]:
        """Analyse des erreurs"""
        errors = defaultdict(int)
        for query in self.queries:
            if not query.success and query.error_message:
                errors[query.error_message] += 1
        
        return [
            {'error': err, 'count': count}
            for err, count in sorted(errors.items(), key=lambda x: x[1], reverse=True)
        ]
    
    def get_llm_db_usage(self) -> Dict[str, Any]:
        """Usage LLM et DB"""
        total = self.counters['total_queries']
        if total == 0:
            return {
                'llm_usage_percent': 0,
                'db_usage_percent': 0,
                'llm_calls': 0,
                'db_calls': 0
            }
        
        return {
            'llm_usage_percent': round((self.counters['llm_calls'] / total) * 100, 2),
            'db_usage_percent': round((self.counters['db_calls'] / total) * 100, 2),
            'llm_calls': self.counters['llm_calls'],
            'db_calls': self.counters['db_calls']
        }
    
    def get_comprehensive_report(self) -> Dict[str, Any]:
        """Rapport complet des métriques"""
        uptime = datetime.now() - self.start_time
        
        return {
            'overview': {
                'uptime_hours': round(uptime.total_seconds() / 3600, 2),
                'total_queries': self.counters['total_queries'],
                'queries_per_hour': round(self.counters['total_queries'] / max(uptime.total_seconds() / 3600, 1), 2)
            },
            'performance': self.get_performance_stats(),
            'success_rate': self.get_success_rate(),
            'usage_by_type': self.get_usage_by_type(),
            'popular_questions': self.get_popular_questions(5),
            'hourly_usage': self.get_hourly_usage(),
            'errors': self.get_error_analysis()[:5],
            'llm_db_usage': self.get_llm_db_usage()
        }
    
    def export_report(self, filename: Optional[str] = None) -> str:
        """
        Exporte un rapport complet en JSON
        
        Returns:
            Chemin du fichier créé
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"metrics_report_{timestamp}.json"
        
        report = self.get_comprehensive_report()
        filepath = self.metrics_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Rapport exporté: {filepath}")
        return str(filepath)
    
    def _percentile(self, data: List[float], percentile: int) -> float:
        """Calcule le percentile"""
        if not data:
            return 0
        size = len(data)
        index = (percentile / 100) * size
        if index.is_integer():
            return data[int(index) - 1]
        return data[int(index)]
    
    def _save_metrics(self):
        """Sauvegarde les métriques sur disque"""
        try:
            date_str = datetime.now().strftime("%Y%m%d")
            filepath = self.metrics_dir / f"queries_{date_str}.jsonl"
            
            # Append mode pour ajouter progressivement
            with open(filepath, 'a', encoding='utf-8') as f:
                for query in self.queries[-10:]:  # Sauver les 10 dernières
                    f.write(json.dumps(asdict(query), ensure_ascii=False) + '\n')
            
        except Exception as e:
            logger.error(f"Erreur sauvegarde métriques: {e}")
    
    def _load_metrics(self):
        """Charge les métriques existantes"""
        try:
            # Charger les métriques d'aujourd'hui
            date_str = datetime.now().strftime("%Y%m%d")
            filepath = self.metrics_dir / f"queries_{date_str}.jsonl"
            
            if filepath.exists():
                with open(filepath, 'r', encoding='utf-8') as f:
                    for line in f:
                        data = json.loads(line)
                        metric = QueryMetric(**data)
                        self.queries.append(metric)
                
                # Recalculer les compteurs
                self.counters['total_queries'] = len(self.queries)
                self.counters['successful_queries'] = sum(1 for q in self.queries if q.success)
                self.counters['failed_queries'] = sum(1 for q in self.queries if not q.success)
                self.counters['llm_calls'] = sum(1 for q in self.queries if q.llm_used)
                self.counters['db_calls'] = sum(1 for q in self.queries if q.db_used)
                
                logger.info(f"Chargé {len(self.queries)} métriques existantes")
        
        except Exception as e:
            logger.warning(f"Erreur chargement métriques: {e}")
    
    def cleanup_old_metrics(self, days: int = 30):
        """Nettoie les métriques de plus de N jours"""
        try:
            cutoff_date = datetime.now() - timedelta(days=days)
            deleted = 0
            
            for filepath in self.metrics_dir.glob("queries_*.jsonl"):
                # Extract date from filename
                date_str = filepath.stem.split('_')[1]
                file_date = datetime.strptime(date_str, "%Y%m%d")
                
                if file_date < cutoff_date:
                    filepath.unlink()
                    deleted += 1
            
            logger.info(f"Nettoyé {deleted} fichiers de métriques de plus de {days} jours")
            return deleted
        
        except Exception as e:
            logger.error(f"Erreur nettoyage métriques: {e}")
            return 0


# Instance globale
metrics_monitor = MetricsMonitor()
