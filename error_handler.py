#!/usr/bin/env python3
"""
Error Handler - Gestion centralisée des erreurs
Fournit des messages d'erreur utilisateur-friendly et logging structuré
"""

import logging
import traceback
from typing import Optional, Dict, Any
from enum import Enum
from dataclasses import dataclass
from datetime import datetime


class ErrorSeverity(Enum):
    """Niveaux de sévérité des erreurs"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class ErrorCategory(Enum):
    """Catégories d'erreurs"""
    DATABASE = "database"
    LLM = "llm"
    VALIDATION = "validation"
    CONFIGURATION = "configuration"
    NETWORK = "network"
    PROCESSING = "processing"
    UNKNOWN = "unknown"


@dataclass
class ErrorInfo:
    """Information structurée sur une erreur"""
    category: ErrorCategory
    severity: ErrorSeverity
    message: str
    user_message: str
    technical_details: str
    timestamp: str
    suggestions: list[str]
    context: Optional[Dict[str, Any]] = None


class ErrorHandler:
    """
    Gestionnaire centralisé des erreurs
    
    Features:
    - Messages utilisateur-friendly
    - Logging structuré
    - Suggestions de résolution
    - Tracking des erreurs
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.error_counts = {}  # Tracking des erreurs
        
    def handle_error(
        self,
        exception: Exception,
        category: ErrorCategory = ErrorCategory.UNKNOWN,
        severity: ErrorSeverity = ErrorSeverity.ERROR,
        context: Optional[Dict[str, Any]] = None
    ) -> ErrorInfo:
        """
        Traite une erreur et retourne des informations structurées
        
        Args:
            exception: L'exception à traiter
            category: Catégorie de l'erreur
            severity: Niveau de sévérité
            context: Contexte additionnel
            
        Returns:
            ErrorInfo avec message et suggestions
        """
        # Récupérer le traceback
        technical_details = traceback.format_exc()
        
        # Générer le message utilisateur
        user_message = self._generate_user_message(exception, category)
        
        # Générer les suggestions
        suggestions = self._generate_suggestions(exception, category)
        
        # Créer l'objet ErrorInfo
        error_info = ErrorInfo(
            category=category,
            severity=severity,
            message=str(exception),
            user_message=user_message,
            technical_details=technical_details,
            timestamp=datetime.now().isoformat(),
            suggestions=suggestions,
            context=context
        )
        
        # Logger l'erreur
        self._log_error(error_info)
        
        # Incrémenter le compteur
        self._track_error(category)
        
        return error_info
    
    def _generate_user_message(self, exception: Exception, category: ErrorCategory) -> str:
        """Génère un message utilisateur-friendly"""
        
        error_messages = {
            ErrorCategory.DATABASE: {
                "ConnectionError": "❌ Impossible de se connecter à la base de données. Vérifiez que PostgreSQL est démarré.",
                "OperationalError": "❌ Erreur lors de l'exécution de la requête. La base de données semble indisponible.",
                "ProgrammingError": "❌ Erreur SQL. La requête générée contient une erreur de syntaxe.",
                "default": "❌ Problème de connexion à la base de données."
            },
            ErrorCategory.LLM: {
                "ConnectionError": "🤖 Le service LLM (Ollama) n'est pas accessible. Utilisation du mode règles.",
                "TimeoutError": "⏱️ Le LLM met trop de temps à répondre. Réessayez dans quelques instants.",
                "default": "🤖 Problème avec le service d'intelligence artificielle."
            },
            ErrorCategory.VALIDATION: {
                "SecurityError": "🔒 La requête contient des éléments non autorisés pour des raisons de sécurité.",
                "ValidationError": "⚠️ La question n'a pas pu être validée. Reformulez votre demande.",
                "default": "⚠️ Erreur de validation de votre requête."
            },
            ErrorCategory.CONFIGURATION: {
                "FileNotFoundError": "📁 Fichier de configuration manquant.",
                "KeyError": "⚙️ Configuration incomplète ou invalide.",
                "default": "⚙️ Problème de configuration du système."
            },
            ErrorCategory.NETWORK: {
                "ConnectionError": "🌐 Problème de connexion réseau.",
                "TimeoutError": "⏱️ Délai d'attente dépassé.",
                "default": "🌐 Erreur réseau."
            },
            ErrorCategory.PROCESSING: {
                "ValueError": "📊 Les données reçues ne peuvent pas être traitées.",
                "KeyError": "🔑 Données manquantes dans les résultats.",
                "default": "⚙️ Erreur lors du traitement des données."
            }
        }
        
        exception_name = type(exception).__name__
        category_messages = error_messages.get(category, {})
        
        # Chercher un message spécifique pour ce type d'exception
        message = category_messages.get(exception_name, category_messages.get("default", "❌ Une erreur inattendue s'est produite."))
        
        return message
    
    def _generate_suggestions(self, exception: Exception, category: ErrorCategory) -> list[str]:
        """Génère des suggestions de résolution"""
        
        suggestions_map = {
            ErrorCategory.DATABASE: [
                "Vérifiez que PostgreSQL est démarré et accessible",
                "Contrôlez les paramètres de connexion dans config.py",
                "Testez la connexion avec : psql -U postgres -d bi_rh_db"
            ],
            ErrorCategory.LLM: [
                "Vérifiez qu'Ollama est démarré : ollama serve",
                "Vérifiez que le modèle est installé : ollama list",
                "Le système peut fonctionner en mode règles (sans LLM)"
            ],
            ErrorCategory.VALIDATION: [
                "Reformulez votre question de manière plus claire",
                "Évitez les caractères spéciaux",
                "Consultez les exemples de questions valides"
            ],
            ErrorCategory.CONFIGURATION: [
                "Vérifiez que tous les fichiers de configuration sont présents",
                "Consultez INSTALLATION_GUIDE.md",
                "Vérifiez les variables d'environnement"
            ],
            ErrorCategory.NETWORK: [
                "Vérifiez votre connexion Internet",
                "Vérifiez que les services sont accessibles",
                "Réessayez dans quelques instants"
            ],
            ErrorCategory.PROCESSING: [
                "Vérifiez les données d'entrée",
                "Réessayez avec une question différente",
                "Contactez l'administrateur si le problème persiste"
            ]
        }
        
        return suggestions_map.get(category, ["Réessayez ou contactez l'administrateur"])
    
    def _log_error(self, error_info: ErrorInfo):
        """Log l'erreur selon sa sévérité"""
        log_message = f"[{error_info.category.value}] {error_info.message}"
        
        if error_info.severity == ErrorSeverity.CRITICAL:
            self.logger.critical(log_message, extra={
                "category": error_info.category.value,
                "technical_details": error_info.technical_details,
                "context": error_info.context
            })
        elif error_info.severity == ErrorSeverity.ERROR:
            self.logger.error(log_message, extra={
                "category": error_info.category.value,
                "context": error_info.context
            })
        elif error_info.severity == ErrorSeverity.WARNING:
            self.logger.warning(log_message)
        else:
            self.logger.info(log_message)
    
    def _track_error(self, category: ErrorCategory):
        """Track les erreurs pour monitoring"""
        category_name = category.value
        self.error_counts[category_name] = self.error_counts.get(category_name, 0) + 1
    
    def get_error_statistics(self) -> Dict[str, int]:
        """Retourne les statistiques d'erreurs"""
        return self.error_counts.copy()
    
    def reset_statistics(self):
        """Réinitialise les statistiques"""
        self.error_counts.clear()


# Instance globale
error_handler = ErrorHandler()


def handle_gracefully(category: ErrorCategory = ErrorCategory.UNKNOWN):
    """
    Décorateur pour gérer les erreurs automatiquement
    
    Usage:
        @handle_gracefully(ErrorCategory.DATABASE)
        def my_function():
            ...
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                error_info = error_handler.handle_error(e, category)
                return None, error_info
        return wrapper
    return decorator
