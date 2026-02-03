#!/usr/bin/env python3
"""
Analysis Generator - Automatic insight generation from data
Creates human-readable, actionable insights from SQL results
"""

import logging
import statistics
from typing import Dict, List, Any
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class InsightType(Enum):
    """Types of insights to generate"""
    HIGHEST = "highest"
    LOWEST = "lowest"
    AVERAGE = "average"
    TREND = "trend"
    ANOMALY = "anomaly"
    COMPARISON = "comparison"
    GROWTH = "growth"


@dataclass
class Insight:
    """Single insight about the data"""
    text: str
    confidence: float  # 0-1
    type: InsightType


class AnalysisGenerator:
    """
    Generates human-readable analysis from SQL results
    
    Produces:
    - Key findings
    - Anomalies
    - Trends
    - Comparisons
    - Recommendations
    """
    
    def __init__(self):
        """Initialize analysis generator"""
        logger.info("AnalysisGenerator initialized")
    
    def generate(self, question: str, results: List[Dict], 
                 question_type: str = "unknown") -> str:
        """
        Generate comprehensive analysis from data
        
        Args:
            question: Original HR question
            results: Data results from SQL query
            question_type: Type of question (comparison, trend, etc.)
        
        Returns:
            Formatted analysis text
        """
        if not results:
            return "Pas de données disponibles pour cette analyse."
        
        # Generate insights
        insights = self._extract_insights(results, question_type)
        
        # Format analysis
        analysis = self._format_analysis(question, results, insights, question_type)
        
        return analysis
    
    def _extract_insights(self, results: List[Dict], question_type: str) -> List[Insight]:
        """Extract insights from results"""
        insights = []
        
        if not results:
            return insights
        
        # Get numeric columns
        numeric_cols = self._identify_numeric_columns(results)
        
        if numeric_cols:
            first_numeric = numeric_cols[0]
            values = [row.get(first_numeric, 0) for row in results]
            
            # Find highest
            max_row = max(results, key=lambda r: r.get(first_numeric, 0))
            insights.append(Insight(
                text=self._format_highest_insight(max_row, first_numeric),
                confidence=0.95,
                type=InsightType.HIGHEST
            ))
            
            # Find lowest
            min_row = min(results, key=lambda r: r.get(first_numeric, 0))
            insights.append(Insight(
                text=self._format_lowest_insight(min_row, first_numeric),
                confidence=0.95,
                type=InsightType.LOWEST
            ))
            
            # Calculate average
            if all(isinstance(v, (int, float)) for v in values):
                avg = statistics.mean(values)
                insights.append(Insight(
                    text=f"Moyenne: {avg:.2f}",
                    confidence=0.90,
                    type=InsightType.AVERAGE
                ))
        
        # Detect anomalies
        anomaly = self._detect_anomaly(results)
        if anomaly:
            insights.append(anomaly)
        
        return insights
    
    def _identify_numeric_columns(self, results: List[Dict]) -> List[str]:
        """Identify columns with numeric data"""
        if not results:
            return []
        
        numeric_cols = []
        for col in results[0].keys():
            values = [row.get(col) for row in results]
            if all(isinstance(v, (int, float)) for v in values if v is not None):
                numeric_cols.append(col)
        
        return numeric_cols
    
    def _format_highest_insight(self, row: Dict, value_col: str) -> str:
        """Format insight about highest value"""
        # Find categorical column (usually first or named category/name/label)
        category_col = None
        for col in ['category', 'name', 'label', 'title', 'domain', 'status']:
            if col in row:
                category_col = col
                break
        
        if not category_col and len(row) > 1:
            category_col = list(row.keys())[0]
        
        if category_col:
            return f"Maximum: {row[category_col]} ({row[value_col]})"
        else:
            return f"Maximum: {row[value_col]}"
    
    def _format_lowest_insight(self, row: Dict, value_col: str) -> str:
        """Format insight about lowest value"""
        category_col = None
        for col in ['category', 'name', 'label', 'title', 'domain', 'status']:
            if col in row:
                category_col = col
                break
        
        if not category_col and len(row) > 1:
            category_col = list(row.keys())[0]
        
        if category_col:
            return f"Minimum: {row[category_col]} ({row[value_col]})"
        else:
            return f"Minimum: {row[value_col]}"
    
    def _detect_anomaly(self, results: List[Dict]) -> Insight:
        """Detect data anomalies"""
        numeric_cols = self._identify_numeric_columns(results)
        
        if not numeric_cols or len(results) < 3:
            return None
        
        first_numeric = numeric_cols[0]
        values = [row.get(first_numeric, 0) for row in results]
        
        if all(isinstance(v, (int, float)) for v in values):
            try:
                mean = statistics.mean(values)
                stdev = statistics.stdev(values) if len(values) > 1 else 0
                
                # Check for outliers (> 2 standard deviations)
                for i, row in enumerate(results):
                    value = row.get(first_numeric, 0)
                    if stdev > 0 and abs(value - mean) > 2 * stdev:
                        category_col = list(row.keys())[0]
                        return Insight(
                            text=f"Anomalie détectée: {row[category_col]} avec {value} (moyenne: {mean:.0f})",
                            confidence=0.75,
                            type=InsightType.ANOMALY
                        )
            except:
                pass
        
        return None
    
    def _format_analysis(self, question: str, results: List[Dict], 
                        insights: List[Insight], question_type: str) -> str:
        """Format final analysis text"""
        analysis = []
        
        # Header
        analysis.append("📊 ANALYSE AUTOMATIQUE")
        analysis.append("─" * 50)
        
        # Summary
        analysis.append(f"\n📈 Résumé des données:")
        analysis.append(f"   • Nombre de résultats: {len(results)}")
        
        if results:
            analysis.append(f"   • Colonnes: {', '.join(results[0].keys())}")
        
        # Key findings
        if insights:
            analysis.append(f"\n🔍 Résultats clés:")
            for insight in insights:
                analysis.append(f"   • {insight.text}")
        
        # Question-specific analysis
        analysis.append(self._generate_contextual_analysis(question, results, question_type))
        
        # Recommendations
        analysis.append(self._generate_recommendations(question, results, question_type))
        
        return "\n".join(analysis)
    
    def _generate_contextual_analysis(self, question: str, results: List[Dict], 
                                     question_type: str) -> str:
        """Generate analysis specific to question context"""
        analysis = []
        
        if question_type == 'comparison':
            analysis.append(f"\n💡 Analyse comparative:")
            numeric_cols = self._identify_numeric_columns(results)
            if numeric_cols:
                col = numeric_cols[0]
                values = [row.get(col, 0) for row in results]
                max_val = max(v for v in values if isinstance(v, (int, float)))
                min_val = min(v for v in values if isinstance(v, (int, float)))
                if max_val > 0:
                    ratio = max_val / min_val if min_val > 0 else 0
                    analysis.append(f"   • Ratio max/min: {ratio:.2f}x")
        
        elif question_type == 'trend':
            if len(results) > 1:
                numeric_cols = self._identify_numeric_columns(results)
                if numeric_cols:
                    col = numeric_cols[0]
                    first_val = results[0].get(col, 0)
                    last_val = results[-1].get(col, 0)
                    if first_val > 0:
                        growth = ((last_val - first_val) / first_val) * 100
                        direction = "🔺 augmente" if growth > 0 else "🔻 diminue"
                        analysis.append(f"\n💡 Tendance:")
                        analysis.append(f"   • {direction} de {abs(growth):.1f}%")
        
        elif question_type == 'distribution':
            if results:
                numeric_cols = self._identify_numeric_columns(results)
                if numeric_cols:
                    col = numeric_cols[0]
                    total = sum(row.get(col, 0) for row in results)
                    if total > 0:
                        max_item = max(results, key=lambda r: r.get(col, 0))
                        max_percentage = (max_item.get(col, 0) / total) * 100
                        analysis.append(f"\n💡 Répartition:")
                        analysis.append(f"   • Élément dominant: {max_percentage:.1f}% du total")
        
        return "\n".join(analysis)
    
    def _generate_recommendations(self, question: str, results: List[Dict], 
                                 question_type: str) -> str:
        """Generate recommendations based on analysis"""
        recommendations = []
        
        recommendations.append(f"\n✅ Recommandations RH:")
        
        if 'candidat' in question.lower() or 'candidature' in question.lower():
            recommendations.append("   • Analyser les facteurs de succès des meilleures candidatures")
            recommendations.append("   • Optimiser le processus de recrutement pour les faibles candidatures")
        
        if 'acceptation' in question.lower() or 'acceptance' in question.lower():
            recommendations.append("   • Améliorer l'offre pour les domaines avec taux faible")
            recommendations.append("   • Maintenir la stratégie pour les domaines performants")
        
        if 'délai' in question.lower() or 'lead time' in question.lower():
            recommendations.append("   • Accélérer le processus pour les délais longs")
            recommendations.append("   • Identifier les goulots d'étranglement")
        
        if 'compétence' in question.lower() or 'skill' in question.lower():
            recommendations.append("   • Prioriser la recherche sur les compétences rares")
            recommendations.append("   • Former les candidats sur les compétences manquantes")
        
        # Default recommendations
        if len(recommendations) == 1:
            recommendations.append("   • Monitorer régulièrement cette métrique")
            recommendations.append("   • Comparer avec les benchmarks sectoriels")
        
        return "\n".join(recommendations)


# Demo usage
if __name__ == "__main__":
    generator = AnalysisGenerator()
    
    # Test data
    test_data = [
        {
            'question': 'Candidatures par domaine?',
            'question_type': 'comparison',
            'results': [
                {'domain': 'IT', 'count': 450},
                {'domain': 'HR', 'count': 280},
                {'domain': 'Finance', 'count': 245},
                {'domain': 'Sales', 'count': 206},
            ]
        },
        {
            'question': 'Évolution des candidatures?',
            'question_type': 'trend',
            'results': [
                {'month': '2024-10', 'candidatures': 150},
                {'month': '2024-11', 'candidatures': 220},
                {'month': '2024-12', 'candidatures': 310},
            ]
        },
        {
            'question': 'Répartition des statuts?',
            'question_type': 'distribution',
            'results': [
                {'status': 'Accepted', 'count': 450},
                {'status': 'Rejected', 'count': 550},
                {'status': 'Pending', 'count': 281},
            ]
        }
    ]
    
    print("\n" + "="*70)
    print("ANALYSIS GENERATOR - DÉMONSTRATION")
    print("="*70)
    
    for test in test_data:
        analysis = generator.generate(
            test['question'],
            test['results'],
            test['question_type']
        )
        print(analysis)
        print("\n" + "="*70 + "\n")
