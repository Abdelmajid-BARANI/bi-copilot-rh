#!/usr/bin/env python3
"""
Tests pour le module error_handler
"""

import pytest
from error_handler import ErrorHandler, ErrorCategory, ErrorSeverity


class TestErrorHandler:
    """Tests pour ErrorHandler"""
    
    def setup_method(self):
        """Setup avant chaque test"""
        self.handler = ErrorHandler()
        self.handler.reset_statistics()
    
    def test_handle_database_error(self):
        """Test gestion d'erreur database"""
        try:
            raise ConnectionError("Database connection failed")
        except Exception as e:
            error_info = self.handler.handle_error(e, ErrorCategory.DATABASE)
            
            assert error_info.category == ErrorCategory.DATABASE
            assert "base de données" in error_info.user_message.lower()
            assert len(error_info.suggestions) > 0
            assert "PostgreSQL" in error_info.suggestions[0]
    
    def test_handle_llm_error(self):
        """Test gestion d'erreur LLM"""
        try:
            raise ConnectionError("Ollama not responding")
        except Exception as e:
            error_info = self.handler.handle_error(e, ErrorCategory.LLM)
            
            assert error_info.category == ErrorCategory.LLM
            assert "LLM" in error_info.user_message or "Ollama" in error_info.user_message
            assert len(error_info.suggestions) > 0
    
    def test_error_tracking(self):
        """Test tracking des erreurs"""
        # Générer plusieurs erreurs
        for i in range(3):
            try:
                raise ValueError(f"Error {i}")
            except Exception as e:
                self.handler.handle_error(e, ErrorCategory.VALIDATION)
        
        for i in range(2):
            try:
                raise ConnectionError(f"Error {i}")
            except Exception as e:
                self.handler.handle_error(e, ErrorCategory.DATABASE)
        
        stats = self.handler.get_error_statistics()
        assert stats['validation'] == 3
        assert stats['database'] == 2
    
    def test_severity_levels(self):
        """Test différents niveaux de sévérité"""
        try:
            raise ValueError("Test error")
        except Exception as e:
            # Test WARNING
            error_info = self.handler.handle_error(
                e, 
                ErrorCategory.VALIDATION, 
                ErrorSeverity.WARNING
            )
            assert error_info.severity == ErrorSeverity.WARNING
            
            # Test ERROR
            error_info = self.handler.handle_error(
                e, 
                ErrorCategory.VALIDATION, 
                ErrorSeverity.ERROR
            )
            assert error_info.severity == ErrorSeverity.ERROR
    
    def test_context_preservation(self):
        """Test que le contexte est préservé"""
        context = {"user": "test_user", "query": "SELECT * FROM test"}
        
        try:
            raise ValueError("Test error")
        except Exception as e:
            error_info = self.handler.handle_error(
                e, 
                ErrorCategory.PROCESSING,
                context=context
            )
            
            assert error_info.context == context


class TestErrorMessages:
    """Tests pour les messages d'erreur"""
    
    def setup_method(self):
        """Setup avant chaque test"""
        self.handler = ErrorHandler()
    
    def test_user_friendly_messages(self):
        """Test que les messages sont user-friendly"""
        error_categories = [
            ErrorCategory.DATABASE,
            ErrorCategory.LLM,
            ErrorCategory.VALIDATION,
            ErrorCategory.CONFIGURATION
        ]
        
        for category in error_categories:
            try:
                raise Exception("Generic error")
            except Exception as e:
                error_info = self.handler.handle_error(e, category)
                
                # Le message utilisateur doit être différent du message technique
                assert error_info.user_message != str(e)
                
                # Le message doit contenir un emoji ou symbole
                assert any(char in error_info.user_message for char in ['❌', '⚠️', '🔒', '⚙️', '🤖', '🗄️'])
    
    def test_suggestions_provided(self):
        """Test que des suggestions sont toujours fournies"""
        try:
            raise ValueError("Test error")
        except Exception as e:
            error_info = self.handler.handle_error(e, ErrorCategory.UNKNOWN)
            
            assert len(error_info.suggestions) > 0
            assert all(isinstance(s, str) for s in error_info.suggestions)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
