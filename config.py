#!/usr/bin/env python3
"""
Configuration du BI Copilot RH
Gère les paramètres PostgreSQL et Ollama
"""

import os
from dataclasses import dataclass
from dotenv import load_dotenv

# Charger les variables d'environnement
load_dotenv()


@dataclass
class DatabaseConfig:
    """Configuration PostgreSQL"""
    host: str = os.getenv('POSTGRES_HOST', 'localhost')
    port: int = int(os.getenv('POSTGRES_PORT', '5432'))
    database: str = os.getenv('POSTGRES_DB', 'bi_rh_db')
    user: str = os.getenv('POSTGRES_USER', 'postgres')
    password: str = os.getenv('POSTGRES_PASSWORD', 'postgres')
    
    @property
    def connection_string(self) -> str:
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"
    
    @property
    def dsn(self) -> dict:
        return {
            'host': self.host,
            'port': self.port,
            'database': self.database,
            'user': self.user,
            'password': self.password
        }


@dataclass
class OllamaConfig:
    """Configuration Ollama LLM"""
    base_url: str = os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434')
    model: str = os.getenv('OLLAMA_MODEL', 'llama3.1:8b')
    timeout: int = int(os.getenv('OLLAMA_TIMEOUT', '120'))
    temperature: float = float(os.getenv('OLLAMA_TEMPERATURE', '0.1'))
    
    @property
    def api_generate(self) -> str:
        return f"{self.base_url}/api/generate"
    
    @property
    def api_chat(self) -> str:
        return f"{self.base_url}/api/chat"


@dataclass
class AppConfig:
    """Configuration globale de l'application"""
    db: DatabaseConfig = None
    ollama: OllamaConfig = None
    
    # Paramètres applicatifs
    max_results: int = 100
    debug_mode: bool = os.getenv('DEBUG', 'false').lower() == 'true'
    log_level: str = os.getenv('LOG_LEVEL', 'INFO')
    
    def __post_init__(self):
        if self.db is None:
            self.db = DatabaseConfig()
        if self.ollama is None:
            self.ollama = OllamaConfig()


# Instance globale de configuration
config = AppConfig()
