#!/usr/bin/env python3
"""
Cache Manager - Système de cache intelligent pour BI Copilot RH
Cache des résultats SQL, réponses LLM, et vecteurs RAG
"""

import hashlib
import json
import pickle
import logging
from typing import Any, Optional, Dict, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from pathlib import Path
import threading


logger = logging.getLogger(__name__)


@dataclass
class CacheEntry:
    """Entrée de cache avec métadonnées"""
    key: str
    value: Any
    created_at: datetime
    expires_at: datetime
    hit_count: int = 0
    last_accessed: datetime = None
    size_bytes: int = 0
    
    def is_expired(self) -> bool:
        """Vérifie si l'entrée est expirée"""
        return datetime.now() > self.expires_at
    
    def increment_hit(self):
        """Incrémente le compteur d'accès"""
        self.hit_count += 1
        self.last_accessed = datetime.now()


class CacheManager:
    """
    Gestionnaire de cache multi-niveaux
    
    Features:
    - Cache en mémoire avec TTL
    - Éviction LRU automatique
    - Statistiques d'usage
    - Persistance optionnelle sur disque
    - Thread-safe
    """
    
    def __init__(self, 
                 max_size: int = 1000,
                 default_ttl_minutes: int = 60,
                 enable_persistence: bool = False,
                 cache_dir: str = ".cache"):
        """
        Initialise le cache manager
        
        Args:
            max_size: Nombre maximum d'entrées en cache
            default_ttl_minutes: Durée de vie par défaut en minutes
            enable_persistence: Activer la persistance sur disque
            cache_dir: Répertoire pour le cache persistant
        """
        self.max_size = max_size
        self.default_ttl = timedelta(minutes=default_ttl_minutes)
        self.enable_persistence = enable_persistence
        self.cache_dir = Path(cache_dir)
        
        # Cache en mémoire
        self._cache: Dict[str, CacheEntry] = {}
        
        # Statistiques
        self._stats = {
            'hits': 0,
            'misses': 0,
            'evictions': 0,
            'sets': 0
        }
        
        # Lock pour thread-safety
        self._lock = threading.RLock()
        
        # Créer le répertoire de cache si nécessaire
        if self.enable_persistence:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            self._load_from_disk()
        
        logger.info(f"CacheManager initialisé - Max size: {max_size}, TTL: {default_ttl_minutes}min")
        
    def get(self, key: str) -> Optional[Any]:
        """
        Récupère une valeur du cache
        
        Args:
            key: Clé de cache
            
        Returns:
            Valeur si trouvée et non expirée, None sinon
        """
        with self._lock:
            # Chercher dans le cache mémoire
            entry = self._cache.get(key)
            
            if entry is None:
                self._stats['misses'] += 1
                logger.debug(f"Cache MISS: {key}")
                return None
            
            # Vérifier l'expiration
            if entry.is_expired():
                self._remove(key)
                self._stats['misses'] += 1
                logger.debug(f"Cache EXPIRED: {key}")
                return None
            
            # Mettre à jour les stats
            entry.increment_hit()
            self._stats['hits'] += 1
            logger.debug(f"Cache HIT: {key} (hits: {entry.hit_count})")
            
            return entry.value
    
    def set(self, key: str, value: Any, ttl_minutes: Optional[int] = None):
        """
        Ajoute une valeur au cache
        
        Args:
            key: Clé de cache
            value: Valeur à cacher
            ttl_minutes: Durée de vie personnalisée (sinon utilise default_ttl)
        """
        with self._lock:
            # Calculer l'expiration
            ttl = timedelta(minutes=ttl_minutes) if ttl_minutes else self.default_ttl
            expires_at = datetime.now() + ttl
            
            # Calculer la taille approximative
            try:
                size_bytes = len(pickle.dumps(value))
            except:
                size_bytes = 0
            
            # Créer l'entrée
            entry = CacheEntry(
                key=key,
                value=value,
                created_at=datetime.now(),
                expires_at=expires_at,
                size_bytes=size_bytes
            )
            
            # Éviction si nécessaire
            if len(self._cache) >= self.max_size and key not in self._cache:
                self._evict_lru()
            
            # Ajouter au cache
            self._cache[key] = entry
            self._stats['sets'] += 1
            
            logger.debug(f"Cache SET: {key} (TTL: {ttl_minutes or 'default'}min, size: {size_bytes}B)")
            
            # Persister sur disque si activé
            if self.enable_persistence:
                self._save_to_disk(key, entry)
    
    def delete(self, key: str) -> bool:
        """
        Supprime une entrée du cache
        
        Args:
            key: Clé à supprimer
            
        Returns:
            True si supprimé, False si non trouvé
        """
        with self._lock:
            return self._remove(key)
    
    def clear(self):
        """Vide tout le cache et réinitialise les statistiques"""
        with self._lock:
            self._cache.clear()
            # Réinitialiser les statistiques
            self._stats = {
                'hits': 0,
                'misses': 0,
                'evictions': 0,
                'sets': 0
            }
            if self.enable_persistence:
                for cache_file in self.cache_dir.glob("*.cache"):
                    cache_file.unlink()
            logger.info("Cache vidé et statistiques réinitialisées")
    
    def get_stats(self) -> Dict[str, Any]:
        """Retourne les statistiques du cache"""
        with self._lock:
            total_requests = self._stats['hits'] + self._stats['misses']
            hit_rate = (self._stats['hits'] / total_requests * 100) if total_requests > 0 else 0
            
            total_size = sum(entry.size_bytes for entry in self._cache.values())
            
            return {
                'size': len(self._cache),
                'max_size': self.max_size,
                'hits': self._stats['hits'],
                'misses': self._stats['misses'],
                'evictions': self._stats['evictions'],
                'sets': self._stats['sets'],
                'hit_rate_percent': round(hit_rate, 2),
                'total_size_kb': round(total_size / 1024, 2),
                'avg_size_bytes': round(total_size / len(self._cache), 2) if self._cache else 0
            }
    
    def cleanup_expired(self):
        """Nettoie les entrées expirées"""
        with self._lock:
            expired_keys = [key for key, entry in self._cache.items() if entry.is_expired()]
            for key in expired_keys:
                self._remove(key)
            if expired_keys:
                logger.info(f"Nettoyé {len(expired_keys)} entrées expirées")
    
    def _remove(self, key: str) -> bool:
        """Supprime une clé (interne, sans lock)"""
        if key in self._cache:
            del self._cache[key]
            if self.enable_persistence:
                cache_file = self._get_cache_file(key)
                if cache_file.exists():
                    cache_file.unlink()
            return True
        return False
    
    def _evict_lru(self):
        """Éviction LRU (Least Recently Used)"""
        if not self._cache:
            return
        
        # Trouver l'entrée la moins récemment utilisée
        lru_key = min(
            self._cache.keys(),
            key=lambda k: self._cache[k].last_accessed or self._cache[k].created_at
        )
        
        self._remove(lru_key)
        self._stats['evictions'] += 1
        logger.debug(f"Éviction LRU: {lru_key}")
    
    def _get_cache_file(self, key: str) -> Path:
        """Retourne le chemin du fichier cache pour une clé"""
        safe_key = hashlib.md5(key.encode()).hexdigest()
        return self.cache_dir / f"{safe_key}.cache"
    
    def _save_to_disk(self, key: str, entry: CacheEntry):
        """Sauvegarde une entrée sur disque"""
        try:
            cache_file = self._get_cache_file(key)
            with open(cache_file, 'wb') as f:
                pickle.dump(entry, f)
        except Exception as e:
            logger.warning(f"Erreur sauvegarde cache sur disque: {e}")
    
    def _load_from_disk(self):
        """Charge le cache depuis le disque"""
        try:
            for cache_file in self.cache_dir.glob("*.cache"):
                with open(cache_file, 'rb') as f:
                    entry: CacheEntry = pickle.load(f)
                    if not entry.is_expired():
                        self._cache[entry.key] = entry
            logger.info(f"Chargé {len(self._cache)} entrées depuis le disque")
        except Exception as e:
            logger.warning(f"Erreur chargement cache depuis disque: {e}")
    
    @staticmethod
    def generate_key(*args, **kwargs) -> str:
        """
        Génère une clé de cache à partir d'arguments
        
        Args:
            *args: Arguments positionnels
            **kwargs: Arguments nommés
            
        Returns:
            Clé de cache unique
        """
        # Créer une représentation hashable
        key_data = {
            'args': args,
            'kwargs': sorted(kwargs.items())  # Trier pour cohérence
        }
        key_str = json.dumps(key_data, sort_keys=True, default=str)
        return hashlib.md5(key_str.encode()).hexdigest()


class SQLCacheManager(CacheManager):
    """Cache spécialisé pour les requêtes SQL"""
    
    def __init__(self):
        super().__init__(
            max_size=500,
            default_ttl_minutes=30,  # 30 min pour requêtes SQL
            enable_persistence=False,  # Désactivé pour éviter erreurs pickle
            cache_dir=".cache/sql"
        )
    
    def get_query_result(self, sql: str) -> Optional[Any]:
        """Récupère le résultat d'une requête SQL en cache"""
        key = self.generate_key("sql", sql)
        return self.get(key)
    
    def cache_query_result(self, sql: str, result: Any, ttl_minutes: int = 30):
        """Met en cache le résultat d'une requête SQL"""
        key = self.generate_key("sql", sql)
        self.set(key, result, ttl_minutes)


class LLMCacheManager(CacheManager):
    """Cache spécialisé pour les réponses LLM"""
    
    def __init__(self):
        super().__init__(
            max_size=200,
            default_ttl_minutes=120,  # 2h pour réponses LLM
            enable_persistence=False,  # Désactivé pour éviter erreurs pickle
            cache_dir=".cache/llm"
        )
    
    def get_llm_response(self, prompt: str, model: str) -> Optional[str]:
        """Récupère une réponse LLM en cache"""
        key = self.generate_key("llm", prompt, model)
        return self.get(key)
    
    def cache_llm_response(self, prompt: str, model: str, response: str):
        """Met en cache une réponse LLM"""
        key = self.generate_key("llm", prompt, model)
        self.set(key, response, ttl_minutes=120)


# Instances globales
sql_cache = SQLCacheManager()
llm_cache = LLMCacheManager()
