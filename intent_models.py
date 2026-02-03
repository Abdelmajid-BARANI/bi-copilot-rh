"""
Structured Intent Models - Pydantic Schemas
Modèles structurés pour l'analyse des intentions et la planification SQL
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, validator
from enum import Enum


class IntentType(str, Enum):
    """Types d'intentions supportées."""
    AGGREGATION = "aggregation"      # COUNT, SUM, AVG, etc.
    TREND = "trend"                  # Evolution temporelle
    COMPARISON = "comparison"        # Comparaison entre groupes
    RANKING = "ranking"              # Top N, classement
    DISTRIBUTION = "distribution"    # Répartition, pourcentages
    DETAIL = "detail"               # Détails spécifiques
    FILTER = "filter"               # Filtrage sur critères
    UNKNOWN = "unknown"


class ChartType(str, Enum):
    """Types de graphiques recommandés."""
    BAR = "bar"
    LINE = "line"
    PIE = "pie"
    SCATTER = "scatter"
    HEATMAP = "heatmap"
    TABLE = "table"
    KPI_CARD = "kpi_card"


class EntityExtraction(BaseModel):
    """Entités extraites de la question."""
    
    domains: List[str] = Field(default_factory=list, description="Domaines mentionnés (IT, Finance, etc.)")
    time_references: List[str] = Field(default_factory=list, description="Références temporelles")
    metrics: List[str] = Field(default_factory=list, description="Métriques demandées")
    filters: Dict[str, str] = Field(default_factory=dict, description="Filtres identifiés")
    
    @validator('domains', pre=True, always=True)
    def normalize_domains(cls, v):
        if v is None:
            return []
        return [d.lower().strip() for d in v if d]


class ParsedIntent(BaseModel):
    """
    Intent structuré extrait de la question utilisateur.
    Conforme au PDF BI SQL insights.
    """
    
    question: str = Field(..., description="Question originale de l'utilisateur")
    intent_type: IntentType = Field(default=IntentType.UNKNOWN, description="Type d'intention détecté")
    confidence: float = Field(default=0.5, ge=0.0, le=1.0, description="Score de confiance")
    
    # Entités extraites
    entities: EntityExtraction = Field(default_factory=EntityExtraction)
    
    # KPIs identifiés
    kpi_ids: List[str] = Field(default_factory=list, description="IDs des KPIs pertinents")
    kpi_context: str = Field(default="", description="Contexte RAG des KPIs")
    
    # Recommandation de visualisation
    recommended_chart: ChartType = Field(default=ChartType.TABLE)
    
    class Config:
        use_enum_values = True


class SQLColumn(BaseModel):
    """Colonne SQL avec métadonnées."""
    
    name: str = Field(..., description="Nom de la colonne")
    table: str = Field(default="", description="Table source")
    alias: Optional[str] = Field(None, description="Alias dans le SELECT")
    aggregation: Optional[str] = Field(None, description="Fonction d'agrégation (COUNT, SUM, etc.)")
    is_dimension: bool = Field(default=False, description="Colonne de dimension (GROUP BY)")


class SQLFilter(BaseModel):
    """Filtre SQL (clause WHERE)."""
    
    column: str = Field(..., description="Colonne à filtrer")
    operator: str = Field(..., description="Opérateur (=, >, <, LIKE, IN, etc.)")
    value: Any = Field(..., description="Valeur du filtre")
    connector: str = Field(default="AND", description="AND ou OR")


class SQLPlan(BaseModel):
    """
    Plan SQL structuré avant génération.
    Conforme au PDF BI SQL insights.
    """
    
    # Tables et jointures
    tables: List[str] = Field(..., description="Tables à utiliser")
    joins: List[str] = Field(default_factory=list, description="Clauses JOIN")
    
    # Colonnes
    select_columns: List[SQLColumn] = Field(..., description="Colonnes du SELECT")
    
    # Filtres
    filters: List[SQLFilter] = Field(default_factory=list, description="Filtres WHERE")
    
    # Groupement et tri
    group_by: List[str] = Field(default_factory=list, description="Colonnes GROUP BY")
    order_by: List[str] = Field(default_factory=list, description="Colonnes ORDER BY")
    limit: Optional[int] = Field(None, description="Limite de résultats")
    
    # Agrégations
    has_aggregation: bool = Field(default=False, description="Contient des agrégations")
    
    # Validation
    is_valid: bool = Field(default=True)
    validation_errors: List[str] = Field(default_factory=list)
    
    def to_sql_skeleton(self) -> str:
        """Génère un squelette SQL à partir du plan."""
        parts = []
        
        # SELECT
        select_parts = []
        for col in self.select_columns:
            if col.aggregation:
                expr = f"{col.aggregation}({col.table}.{col.name})" if col.table else f"{col.aggregation}({col.name})"
            else:
                expr = f"{col.table}.{col.name}" if col.table else col.name
            if col.alias:
                expr += f" AS {col.alias}"
            select_parts.append(expr)
        
        parts.append(f"SELECT {', '.join(select_parts)}")
        
        # FROM
        parts.append(f"FROM {self.tables[0]}")
        
        # JOINS
        for join in self.joins:
            parts.append(join)
        
        # WHERE
        if self.filters:
            where_parts = []
            for f in self.filters:
                where_parts.append(f"{f.column} {f.operator} {f.value}")
            parts.append(f"WHERE {' AND '.join(where_parts)}")
        
        # GROUP BY
        if self.group_by:
            parts.append(f"GROUP BY {', '.join(self.group_by)}")
        
        # ORDER BY
        if self.order_by:
            parts.append(f"ORDER BY {', '.join(self.order_by)}")
        
        # LIMIT
        if self.limit:
            parts.append(f"LIMIT {self.limit}")
        
        return "\n".join(parts)


class SQLValidation(BaseModel):
    """Résultat de la validation SQL."""
    
    is_valid: bool = Field(..., description="SQL valide ou non")
    errors: List[str] = Field(default_factory=list, description="Erreurs détectées")
    warnings: List[str] = Field(default_factory=list, description="Avertissements")
    
    # Sécurité
    has_dangerous_keywords: bool = Field(default=False)
    dangerous_keywords_found: List[str] = Field(default_factory=list)
    
    # Optimisation
    missing_indexes: List[str] = Field(default_factory=list)
    optimization_suggestions: List[str] = Field(default_factory=list)


class QueryResult(BaseModel):
    """Résultat d'une requête SQL."""
    
    sql: str = Field(..., description="Requête SQL exécutée")
    data: List[Dict[str, Any]] = Field(default_factory=list, description="Données retournées")
    columns: List[str] = Field(default_factory=list, description="Noms des colonnes")
    row_count: int = Field(default=0, description="Nombre de lignes")
    execution_time_ms: float = Field(default=0.0, description="Temps d'exécution en ms")
    
    # Erreurs
    success: bool = Field(default=True)
    error_message: Optional[str] = Field(None)


class Answer(BaseModel):
    """
    Réponse finale structurée.
    Conforme au PDF BI SQL insights.
    """
    
    # Question et intention
    question: str = Field(..., description="Question originale")
    intent: ParsedIntent = Field(..., description="Intention analysée")
    
    # SQL
    sql_plan: Optional[SQLPlan] = Field(None, description="Plan SQL structuré")
    sql_query: str = Field(..., description="Requête SQL générée")
    sql_validation: Optional[SQLValidation] = Field(None, description="Validation SQL")
    
    # Résultat
    result: QueryResult = Field(..., description="Résultat de la requête")
    
    # Analyse
    analysis: str = Field(default="", description="Analyse textuelle des résultats")
    insights: List[str] = Field(default_factory=list, description="Insights clés")
    
    # Visualisation
    chart_type: ChartType = Field(default=ChartType.TABLE)
    chart_config: Dict[str, Any] = Field(default_factory=dict)
    
    # Métadonnées
    timestamp: str = Field(default="")
    processing_time_ms: float = Field(default=0.0)
    
    class Config:
        use_enum_values = True


# Factory functions
def create_parsed_intent(question: str, **kwargs) -> ParsedIntent:
    """Crée un ParsedIntent avec des valeurs par défaut."""
    return ParsedIntent(question=question, **kwargs)


def create_sql_plan(tables: List[str], select_columns: List[Dict], **kwargs) -> SQLPlan:
    """Crée un SQLPlan à partir de dictionnaires."""
    columns = [SQLColumn(**col) for col in select_columns]
    return SQLPlan(tables=tables, select_columns=columns, **kwargs)


def create_answer(question: str, sql_query: str, data: List[Dict], **kwargs) -> Answer:
    """Crée une Answer complète."""
    intent = create_parsed_intent(question)
    result = QueryResult(
        sql=sql_query,
        data=data,
        columns=list(data[0].keys()) if data else [],
        row_count=len(data),
        success=True
    )
    return Answer(
        question=question,
        intent=intent,
        sql_query=sql_query,
        result=result,
        **kwargs
    )
