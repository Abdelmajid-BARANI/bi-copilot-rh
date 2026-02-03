#!/usr/bin/env python3
"""
Client PostgreSQL pour BI Copilot RH
Gère les connexions et requêtes à la base de données
"""

import psycopg2
import psycopg2.extras
import logging
from decimal import Decimal
from datetime import date, datetime
from typing import List, Dict, Optional, Tuple, Any
from contextlib import contextmanager
from dataclasses import dataclass

from config import config
from cache_manager import sql_cache

CACHE_AVAILABLE = True

logger = logging.getLogger(__name__)


@dataclass
class QueryResult:
    """Résultat d'une requête SQL"""
    success: bool
    rows: List[Dict]
    columns: List[str]
    row_count: int
    execution_time_ms: float
    error: Optional[str] = None


class DatabaseClient:
    """
    Client PostgreSQL pour le BI Copilot RH
    Gère les connexions poolées et l'exécution sécurisée des requêtes
    """
    
    def __init__(self):
        self.config = config.db
        self._connection = None
        logger.info(f"DatabaseClient initialisé - DB: {self.config.database}@{self.config.host}")
    
    @contextmanager
    def get_connection(self):
        """Context manager pour les connexions"""
        conn = None
        try:
            conn = psycopg2.connect(**self.config.dsn)
            yield conn
        except psycopg2.Error as e:
            logger.error(f"Erreur connexion PostgreSQL: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def test_connection(self) -> Tuple[bool, str]:
        """Teste la connexion à la base de données"""
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT version();")
                    version = cur.fetchone()[0]
                    return True, version
        except Exception as e:
            return False, str(e)
    
    def execute_query(self, sql: str, params: Optional[tuple] = None) -> QueryResult:
        """
        Exécute une requête SQL en lecture seule
        
        Args:
            sql: Requête SQL (SELECT uniquement)
            params: Paramètres optionnels pour requête préparée
        
        Returns:
            QueryResult avec les données ou erreur
        """
        import time
        start_time = time.time()
        
        # Vérifier le cache d'abord
        if CACHE_AVAILABLE and sql_cache and not params:  # Pas de cache si params
            cached = sql_cache.get_query_result(sql)
            if cached:
                logger.debug(f"Cache SQL HIT pour: {sql[:50]}...")
                return QueryResult(
                    success=True,
                    rows=cached['rows'],
                    columns=cached['columns'],
                    row_count=cached['row_count'],
                    execution_time_ms=0  # Temps cache = 0
                )
        
        # Validation de sécurité basique
        if not self._is_safe_query(sql):
            return QueryResult(
                success=False,
                rows=[],
                columns=[],
                row_count=0,
                execution_time_ms=0,
                error="Requête non autorisée - SELECT uniquement"
            )
        
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                    cur.execute(sql, params)
                    
                    # Récupérer les résultats
                    rows = cur.fetchall()
                    columns = [desc[0] for desc in cur.description] if cur.description else []
                    
                    execution_time = (time.time() - start_time) * 1000
                    
                    # Convertir en liste de dicts avec types JSON-compatibles
                    rows_list = [self._convert_row(dict(row)) for row in rows]
                    
                    logger.info(f"Requête exécutée: {len(rows_list)} lignes en {execution_time:.2f}ms")
                    
                    # Mettre en cache si disponible
                    if CACHE_AVAILABLE and sql_cache and not params:
                        cache_data = {
                            'rows': rows_list,
                            'columns': columns,
                            'row_count': len(rows_list)
                        }
                        sql_cache.cache_query_result(sql, cache_data)
                        logger.debug(f"Cache SQL SET pour: {sql[:50]}...")
                    
                    return QueryResult(
                        success=True,
                        rows=rows_list,
                        columns=columns,
                        row_count=len(rows_list),
                        execution_time_ms=execution_time
                    )
                    
        except psycopg2.Error as e:
            execution_time = (time.time() - start_time) * 1000
            logger.error(f"Erreur SQL: {e}")
            return QueryResult(
                success=False,
                rows=[],
                columns=[],
                row_count=0,
                execution_time_ms=execution_time,
                error=str(e)
            )
    
    def _convert_row(self, row: Dict[str, Any]) -> Dict[str, Any]:
        """Convertit les types PostgreSQL en types JSON-compatibles"""
        converted = {}
        for key, value in row.items():
            if isinstance(value, Decimal):
                converted[key] = float(value)
            elif isinstance(value, (date, datetime)):
                converted[key] = value.isoformat()
            else:
                converted[key] = value
        return converted
    
    def _is_safe_query(self, sql: str) -> bool:
        """Vérifie que la requête est sécurisée (lecture seule)"""
        sql_upper = sql.upper().strip()
        
        # Doit commencer par SELECT ou WITH (CTE)
        if not (sql_upper.startswith('SELECT') or sql_upper.startswith('WITH')):
            return False
        
        # Mots-clés interdits
        forbidden = ['INSERT', 'UPDATE', 'DELETE', 'DROP', 'ALTER', 'TRUNCATE', 
                     'CREATE', 'GRANT', 'REVOKE', 'EXECUTE', 'CALL']
        
        for word in forbidden:
            if word in sql_upper:
                return False
        
        return True
    
    def get_schema_info(self) -> str:
        """Récupère les informations de schéma pour le contexte LLM"""
        schema_sql = """
        SELECT 
            table_name,
            column_name,
            data_type,
            is_nullable
        FROM information_schema.columns
        WHERE table_schema = 'public'
        ORDER BY table_name, ordinal_position;
        """
        
        result = self.execute_query(schema_sql)
        
        if not result.success:
            return "Schéma non disponible"
        
        # Formater le schéma
        schema_text = []
        current_table = None
        
        for row in result.rows:
            if row['table_name'] != current_table:
                current_table = row['table_name']
                schema_text.append(f"\n-- Table: {current_table}")
            
            nullable = "NULL" if row['is_nullable'] == 'YES' else "NOT NULL"
            schema_text.append(f"  {row['column_name']}: {row['data_type']} {nullable}")
        
        return "\n".join(schema_text)
    
    def get_available_views(self) -> List[str]:
        """Liste les vues KPI disponibles"""
        views_sql = """
        SELECT table_name 
        FROM information_schema.views 
        WHERE table_schema = 'public' 
        AND table_name LIKE 'v_kpi_%'
        ORDER BY table_name;
        """
        
        result = self.execute_query(views_sql)
        
        if result.success:
            return [row['table_name'] for row in result.rows]
        return []
    
    def get_table_sample(self, table_name: str, limit: int = 5) -> List[Dict]:
        """Récupère un échantillon de données d'une table"""
        # Sécurisation du nom de table
        safe_name = ''.join(c for c in table_name if c.isalnum() or c == '_')
        
        result = self.execute_query(f"SELECT * FROM {safe_name} LIMIT {limit}")
        
        if result.success:
            return result.rows
        return []


# Instance globale du client
db_client = DatabaseClient()
