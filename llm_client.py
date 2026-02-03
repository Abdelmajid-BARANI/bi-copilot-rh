#!/usr/bin/env python3
"""
Client LLM pour Ollama - BI Copilot RH
Gère les interactions avec le modèle llama3.1:8b
"""

import requests
import json
import logging
from typing import Optional, Dict, List
from dataclasses import dataclass

from config import config
from cache_manager import llm_cache

CACHE_AVAILABLE = True

logger = logging.getLogger(__name__)


@dataclass
class LLMResponse:
    """Réponse structurée du LLM"""
    content: str
    model: str
    total_duration_ms: float
    prompt_eval_count: int
    eval_count: int
    success: bool
    error: Optional[str] = None


class OllamaClient:
    """
    Client pour communiquer avec Ollama
    Modèle: llama3.1:8b
    """
    
    def __init__(self):
        self.base_url = config.ollama.base_url
        self.model = config.ollama.model
        self.timeout = config.ollama.timeout
        self.temperature = config.ollama.temperature
        logger.info(f"OllamaClient initialisé - Model: {self.model}, URL: {self.base_url}")
    
    def is_available(self) -> bool:
        """Vérifie si Ollama est disponible"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            return response.status_code == 200
        except Exception as e:
            logger.warning(f"Ollama non disponible: {e}")
            return False
    
    def list_models(self) -> List[str]:
        """Liste les modèles disponibles"""
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=10)
            if response.status_code == 200:
                data = response.json()
                return [m['name'] for m in data.get('models', [])]
            return []
        except Exception as e:
            logger.error(f"Erreur liste modèles: {e}")
            return []
    
    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> LLMResponse:
        """
        Génère une réponse avec le LLM
        
        Args:
            prompt: Question/instruction pour le modèle
            system_prompt: Contexte système optionnel
        
        Returns:
            LLMResponse avec le contenu généré
        """
        # Vérifier le cache d'abord
        if CACHE_AVAILABLE and llm_cache:
            cache_key = f"{prompt}_{system_prompt or ''}"
            cached = llm_cache.get_llm_response(cache_key, self.model)
            if cached:
                logger.debug(f"Cache LLM HIT pour: {prompt[:50]}...")
                return LLMResponse(
                    content=cached,
                    model=self.model,
                    total_duration_ms=0,
                    prompt_eval_count=0,
                    eval_count=0,
                    success=True
                )
        
        try:
            payload = {
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": self.temperature,
                    "num_predict": 1024
                }
            }
            
            if system_prompt:
                payload["system"] = system_prompt
            
            logger.debug(f"Envoi requête Ollama: {prompt[:100]}...")
            
            response = requests.post(
                config.ollama.api_generate,
                json=payload,
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                data = response.json()
                content = data.get('response', '')
                
                # Mettre en cache la réponse
                if CACHE_AVAILABLE and llm_cache:
                    cache_key = f"{prompt}_{system_prompt or ''}"
                    llm_cache.cache_llm_response(cache_key, self.model, content)
                    logger.debug(f"Cache LLM SET pour: {prompt[:50]}...")
                
                return LLMResponse(
                    content=content,
                    model=data.get('model', self.model),
                    total_duration_ms=data.get('total_duration', 0) / 1e6,
                    prompt_eval_count=data.get('prompt_eval_count', 0),
                    eval_count=data.get('eval_count', 0),
                    success=True
                )
            else:
                return LLMResponse(
                    content='',
                    model=self.model,
                    total_duration_ms=0,
                    prompt_eval_count=0,
                    eval_count=0,
                    success=False,
                    error=f"HTTP {response.status_code}: {response.text}"
                )
                
        except requests.exceptions.Timeout:
            logger.error(f"Timeout Ollama après {self.timeout}s")
            return LLMResponse(
                content='',
                model=self.model,
                total_duration_ms=0,
                prompt_eval_count=0,
                eval_count=0,
                success=False,
                error="Timeout - Le modèle met trop de temps à répondre"
            )
        except Exception as e:
            logger.error(f"Erreur Ollama: {e}")
            return LLMResponse(
                content='',
                model=self.model,
                total_duration_ms=0,
                prompt_eval_count=0,
                eval_count=0,
                success=False,
                error=str(e)
            )
    
    def classify_question(self, question: str) -> str:
        """
        Classifie le type de question HR
        
        Returns:
            Type parmi: comparison, trend, distribution, ranking, aggregation, detail, unknown
        """
        system_prompt = """Tu es un assistant BI spécialisé en RH.
Ta tâche est de classifier les questions utilisateur en exactement UNE des catégories suivantes:
- comparison: Questions comparant des métriques entre groupes
- trend: Questions sur l'évolution temporelle
- distribution: Questions sur la répartition/composition
- ranking: Questions de classement (top N, meilleur, etc.)
- aggregation: Questions de résumé statistique (total, moyenne, somme)
- detail: Questions sur des enregistrements spécifiques

Réponds UNIQUEMENT avec le nom de la catégorie, sans explication."""
        
        prompt = f"Question: {question}\n\nCatégorie:"
        
        response = self.generate(prompt, system_prompt)
        
        if response.success:
            # Extraire la catégorie de la réponse
            category = response.content.strip().lower()
            valid_categories = ['comparison', 'trend', 'distribution', 'ranking', 'aggregation', 'detail']
            
            for cat in valid_categories:
                if cat in category:
                    return cat
            
            return 'unknown'
        
        return 'unknown'
    
    def generate_sql(self, question: str, schema_context: str, glossary_context: str) -> str:
        """
        Génère une requête SQL à partir d'une question en langage naturel
        
        Args:
            question: Question utilisateur
            schema_context: Schéma de la base de données
            glossary_context: Contexte du glossaire métier
        
        Returns:
            Requête SQL générée
        """
        system_prompt = """Tu es un expert SQL pour une base de données RH PostgreSQL.
Tu génères des requêtes SQL sécurisées en lecture seule (SELECT uniquement).

RÈGLES STRICTES:
1. Utilise UNIQUEMENT SELECT (pas d'INSERT, UPDATE, DELETE, DROP)
2. Termine toujours par LIMIT 100 pour la sécurité
3. Utilise les vues v_kpi_* quand disponibles
4. Génère du SQL PostgreSQL valide
5. Réponds UNIQUEMENT avec la requête SQL, sans explication

TABLES ET VUES DISPONIBLES:"""
        
        prompt = f"""{schema_context}

GLOSSAIRE MÉTIER:
{glossary_context}

QUESTION UTILISATEUR: {question}

SQL:"""
        
        response = self.generate(prompt, system_prompt)
        
        if response.success:
            sql = response.content.strip()
            # Nettoyer le SQL
            sql = sql.replace('```sql', '').replace('```', '').strip()
            
            # Ajouter LIMIT si absent
            if 'LIMIT' not in sql.upper():
                sql = sql.rstrip(';') + '\nLIMIT 100;'
            
            return sql
        
        return "SELECT 'Erreur de génération SQL' as error;"
    
    def generate_analysis(self, question: str, results: List[Dict], question_type: str) -> str:
        """
        Génère une analyse textuelle des résultats
        
        Args:
            question: Question originale
            results: Résultats de la requête SQL
            question_type: Type de question
        
        Returns:
            Analyse textuelle en français
        """
        system_prompt = """Tu es un analyste RH expert.
Tu génères des analyses claires et actionnables basées sur des données.

STRUCTURE DE L'ANALYSE:
1. 📈 Résumé (2-3 phrases)
2. 🔍 Insights clés (3 points)
3. ✅ Recommandations RH (2-3 actions)

Réponds en français de manière professionnelle et concise."""
        
        # Limiter les résultats pour le prompt
        results_preview = json.dumps(results[:10], indent=2, ensure_ascii=False)
        
        prompt = f"""Question: {question}
Type d'analyse: {question_type}

Données (aperçu):
{results_preview}

Génère une analyse RH structurée:"""
        
        response = self.generate(prompt, system_prompt)
        
        if response.success:
            return response.content.strip()
        
        return "Analyse non disponible - Erreur LLM"


# Instance globale du client
ollama_client = OllamaClient()
