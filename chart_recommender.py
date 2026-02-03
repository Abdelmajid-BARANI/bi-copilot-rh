#!/usr/bin/env python3
"""
Chart Recommender - Intelligent visualization recommendation
Based on question type and data characteristics
"""

import json
import logging
from typing import Dict, List
from enum import Enum
from dataclasses import dataclass

logger = logging.getLogger(__name__)


class ChartType(Enum):
    """Available chart types"""
    BAR = "bar"
    LINE = "line"
    PIE = "pie"
    SCATTER = "scatter"
    AREA = "area"
    HISTOGRAM = "histogram"
    TABLE = "table"


@dataclass
class ChartRecommendation:
    """Chart recommendation with configuration"""
    chart_type: ChartType
    title: str
    x_axis: str
    y_axis: str
    description: str
    config: Dict = None


class ChartRecommender:
    """
    Intelligent chart recommendation system
    
    Rules-based system that recommends charts based on:
    - Question type (comparison, trend, distribution, ranking)
    - Data shape (columns, rows, values)
    - Domain knowledge (HR context)
    """
    
    def __init__(self):
        """Initialize chart recommender with rules"""
        self.rules = self._init_rules()
        logger.info("ChartRecommender initialized")
    
    def _init_rules(self) -> Dict:
        """Initialize recommendation rules"""
        return {
            'comparison': {
                'preferred': ChartType.BAR,
                'alternatives': [ChartType.SCATTER, ChartType.TABLE],
                'description': 'Barchart pour comparaison entre catégories'
            },
            'trend': {
                'preferred': ChartType.LINE,
                'alternatives': [ChartType.AREA, ChartType.BAR],
                'description': 'Line chart pour évolution temporelle'
            },
            'distribution': {
                'preferred': ChartType.PIE,
                'alternatives': [ChartType.BAR, ChartType.HISTOGRAM],
                'description': 'Pie chart pour répartition/composition'
            },
            'ranking': {
                'preferred': ChartType.BAR,
                'alternatives': [ChartType.TABLE, ChartType.SCATTER],
                'description': 'Barchart (ordre décroissant) pour classement'
            },
            'aggregation': {
                'preferred': ChartType.BAR,
                'alternatives': [ChartType.TABLE],
                'description': 'Barchart ou tableau pour statistiques'
            },
            'detail': {
                'preferred': ChartType.TABLE,
                'alternatives': [],
                'description': 'Tableau pour affichage détaillé'
            }
        }
    
    def recommend(self, question_type: str, results: List[Dict], 
                  question: str = "") -> ChartRecommendation:
        """
        Recommend best chart for given question type and data
        
        Args:
            question_type: Type of question (comparison, trend, etc.)
            results: Data results from SQL query
            question: Original user question (for context)
        
        Returns:
            ChartRecommendation with chart configuration
        """
        if not results:
            return self._get_default_recommendation(question_type)
        
        # Detect data characteristics
        columns = list(results[0].keys()) if results else []
        num_rows = len(results)
        
        logger.info(f"Recommending chart for {question_type} with {len(columns)} columns, {num_rows} rows")
        
        # Get recommendation based on question type
        rule = self.rules.get(question_type, self.rules['detail'])
        preferred_chart = rule['preferred']
        
        # Detect X and Y axes
        x_axis = self._detect_x_axis(columns, results)
        y_axis = self._detect_y_axis(columns, results, x_axis)
        
        # Generate title from question
        title = self._generate_title(question if question else question_type, x_axis, y_axis)
        
        recommendation = ChartRecommendation(
            chart_type=preferred_chart,
            title=title,
            x_axis=x_axis,
            y_axis=y_axis,
            description=rule['description'],
            config=self._get_chart_config(preferred_chart, question_type)
        )
        
        return recommendation
    
    def _detect_x_axis(self, columns: List[str], results: List[Dict]) -> str:
        """
        Detect X-axis column (usually categorical)
        
        Priority:
        1. Column with text/category values
        2. First column if distinct values < 50% of rows
        3. Default to first column
        """
        for col in columns:
            values = [row.get(col) for row in results]
            
            # Check if mostly text
            text_count = sum(1 for v in values if isinstance(v, str))
            if text_count > len(values) * 0.8:
                return col
            
            # Check if categorical (few distinct values)
            distinct = len(set(str(v) for v in values))
            if distinct < len(values) * 0.5:
                return col
        
        return columns[0] if columns else "Category"
    
    def _detect_y_axis(self, columns: List[str], results: List[Dict], 
                       x_axis: str) -> str:
        """
        Detect Y-axis column (usually numeric)
        
        Priority:
        1. Numeric columns with aggregates (count, sum, avg)
        2. Columns named with count, total, sum, avg, percentage
        3. First numeric column
        """
        numeric_keywords = ['count', 'total', 'sum', 'avg', 'average', 'percentage', 'rate', 'moyenne', 
                           'candidat', 'offre', 'nombre', 'score', 'duration', 'time', 'days']
        
        # Check for columns with numeric keywords
        for col in columns:
            col_lower = col.lower()
            if any(keyword in col_lower for keyword in numeric_keywords):
                return col
        
        # Find first numeric column (different from x_axis)
        for col in columns:
            if col != x_axis:
                sample_values = [row.get(col) for row in results[:5]]
                if any(isinstance(v, (int, float)) for v in sample_values):
                    return col
        
        # If only one column, use it for both (special case for single aggregates)
        if len(columns) == 1:
            return columns[0]
        
        # Last resort: return second column or first
        return columns[1] if len(columns) > 1 else columns[0]
    
    def _generate_title(self, question: str, x_axis: str, y_axis: str) -> str:
        """Generate chart title from question"""
        # Clean up question for title
        title = question.strip('?').strip()
        
        # Capitalize
        if title:
            title = title[0].upper() + title[1:] if len(title) > 1 else title.upper()
        
        return title if title else f"{y_axis} par {x_axis}"
    
    def _get_chart_config(self, chart_type: ChartType, question_type: str) -> Dict:
        """Get specific configuration for chart type"""
        configs = {
            ChartType.BAR: {
                'orientation': 'v',
                'barmode': 'group',
                'showlegend': True,
                'hovermode': 'x unified'
            },
            ChartType.LINE: {
                'mode': 'lines+markers',
                'showlegend': True,
                'hovermode': 'x unified',
                'fill': 'tozeroy'
            },
            ChartType.PIE: {
                'showlegend': True,
                'hovermode': 'closest',
                'textposition': 'auto'
            },
            ChartType.AREA: {
                'showlegend': True,
                'hovermode': 'x unified',
                'fill': 'tozeroy'
            },
            ChartType.SCATTER: {
                'mode': 'markers',
                'showlegend': True,
                'hovermode': 'closest'
            },
            ChartType.HISTOGRAM: {
                'nbinsx': 20,
                'showlegend': True,
                'barmode': 'overlay'
            },
            ChartType.TABLE: {
                'sortable': True,
                'filterable': True,
                'renameable': True
            }
        }
        return configs.get(chart_type, {})
    
    def _get_default_recommendation(self, question_type: str) -> ChartRecommendation:
        """Get default recommendation when no data"""
        return ChartRecommendation(
            chart_type=ChartType.TABLE,
            title="Résultats",
            x_axis="Catégorie",
            y_axis="Valeur",
            description="Tableau par défaut"
        )
    
    def to_dict(self, recommendation: ChartRecommendation) -> Dict:
        """Convert recommendation to dictionary"""
        return {
            'chart_type': recommendation.chart_type.value,
            'title': recommendation.title,
            'x_axis': recommendation.x_axis,
            'y_axis': recommendation.y_axis,
            'description': recommendation.description,
            'config': recommendation.config or {}
        }
    
    def format_for_display(self, recommendation: ChartRecommendation) -> str:
        """Format recommendation for display"""
        return f"""
Graphique recommandé :
  • Type : {recommendation.chart_type.value.upper()}
  • Titre : {recommendation.title}
  • Axe X : {recommendation.x_axis}
  • Axe Y : {recommendation.y_axis}
  • Description : {recommendation.description}
        """


# Demo usage
if __name__ == "__main__":
    recommender = ChartRecommender()
    
    # Test data for different question types
    test_cases = [
        {
            'type': 'comparison',
            'question': 'Comparer les candidatures par domaine',
            'data': [
                {'domain': 'IT', 'count': 450},
                {'domain': 'HR', 'count': 280},
                {'domain': 'Finance', 'count': 245},
            ]
        },
        {
            'type': 'trend',
            'question': 'Évolution des candidatures au fil du temps',
            'data': [
                {'month': '2024-10', 'candidatures': 150},
                {'month': '2024-11', 'candidatures': 220},
                {'month': '2024-12', 'candidatures': 310},
            ]
        },
        {
            'type': 'distribution',
            'question': 'Répartition des candidatures par statut',
            'data': [
                {'status': 'Accepted', 'count': 450},
                {'status': 'Rejected', 'count': 550},
                {'status': 'Pending', 'count': 281},
            ]
        },
        {
            'type': 'ranking',
            'question': 'Top offres avec candidatures',
            'data': [
                {'job': 'Senior Dev', 'candidatures': 125},
                {'job': 'Product Mgr', 'candidatures': 98},
                {'job': 'Data Sci', 'candidatures': 87},
            ]
        }
    ]
    
    print("\n" + "="*70)
    print("CHART RECOMMENDER - DÉMONSTRATION")
    print("="*70)
    
    for test in test_cases:
        rec = recommender.recommend(test['type'], test['data'], test['question'])
        print(recommender.format_for_display(rec))
        print()
