#!/usr/bin/env python3
"""
Performance Optimizer - Optimisations diverses pour améliorer les performances
"""

import functools
import time
import logging
from typing import Callable, Any, Optional
from datetime import datetime, timedelta


logger = logging.getLogger(__name__)


def timed_execution(func: Callable) -> Callable:
    """
    Décorateur pour mesurer le temps d'exécution d'une fonction
    
    Usage:
        @timed_execution
        def my_function():
            ...
    
    Args:
        func: Fonction à mesurer
        
    Returns:
        Fonction wrappée qui log son temps d'exécution
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            execution_time = (time.time() - start_time) * 1000  # en ms
            logger.debug(f"{func.__name__} executed in {execution_time:.2f}ms")
            return result
        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            logger.error(f"{func.__name__} failed after {execution_time:.2f}ms: {e}")
            raise
    return wrapper


def memoize(ttl_seconds: Optional[int] = None):
    """
    Décorateur de memoization simple avec TTL optionnel
    
    Usage:
        @memoize(ttl_seconds=60)
        def expensive_function(arg):
            ...
    
    Args:
        ttl_seconds: Durée de vie du cache en secondes (None = infini)
        
    Returns:
        Décorateur de memoization
    """
    def decorator(func: Callable) -> Callable:
        cache = {}
        cache_times = {}
        
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Créer une clé de cache
            key = str(args) + str(sorted(kwargs.items()))
            
            # Vérifier si en cache et non expiré
            if key in cache:
                if ttl_seconds is None:
                    return cache[key]
                
                cache_time = cache_times.get(key)
                if cache_time and (datetime.now() - cache_time).total_seconds() < ttl_seconds:
                    return cache[key]
            
            # Calculer et mettre en cache
            result = func(*args, **kwargs)
            cache[key] = result
            cache_times[key] = datetime.now()
            return result
        
        return wrapper
    return decorator


def retry_on_failure(max_attempts: int = 3, delay_seconds: float = 1.0):
    """
    Décorateur pour réessayer automatiquement en cas d'échec
    
    Usage:
        @retry_on_failure(max_attempts=3, delay_seconds=2.0)
        def unstable_function():
            ...
    
    Args:
        max_attempts: Nombre maximum de tentatives
        delay_seconds: Délai entre les tentatives
        
    Returns:
        Décorateur de retry
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_attempts:
                        logger.warning(
                            f"{func.__name__} failed (attempt {attempt}/{max_attempts}): {e}. "
                            f"Retrying in {delay_seconds}s..."
                        )
                        time.sleep(delay_seconds)
                    else:
                        logger.error(
                            f"{func.__name__} failed after {max_attempts} attempts: {e}"
                        )
            
            raise last_exception
        
        return wrapper
    return decorator


class PerformanceProfiler:
    """
    Profiler simple pour identifier les goulots d'étranglement
    
    Usage:
        profiler = PerformanceProfiler()
        
        with profiler.profile("operation_name"):
            # code to profile
            ...
        
        print(profiler.get_stats())
    """
    
    def __init__(self):
        self.timings = {}
    
    class profile:
        """Context manager pour profiler un bloc de code"""
        
        def __init__(self, profiler, name: str):
            self.profiler = profiler
            self.name = name
            self.start_time = None
        
        def __enter__(self):
            self.start_time = time.time()
            return self
        
        def __exit__(self, exc_type, exc_val, exc_tb):
            elapsed_ms = (time.time() - self.start_time) * 1000
            
            if self.name not in self.profiler.timings:
                self.profiler.timings[self.name] = []
            
            self.profiler.timings[self.name].append(elapsed_ms)
    
    def get_stats(self):
        """Retourne les statistiques de profiling"""
        stats = {}
        for name, timings in self.timings.items():
            stats[name] = {
                'count': len(timings),
                'total_ms': round(sum(timings), 2),
                'avg_ms': round(sum(timings) / len(timings), 2),
                'min_ms': round(min(timings), 2),
                'max_ms': round(max(timings), 2)
            }
        return stats
    
    def reset(self):
        """Réinitialise les statistiques"""
        self.timings.clear()


# Instance globale
profiler = PerformanceProfiler()
