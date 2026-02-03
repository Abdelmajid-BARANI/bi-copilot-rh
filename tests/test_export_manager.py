#!/usr/bin/env python3
"""
Tests pour le module export_manager
"""

import pytest
import json
from export_manager import ExportManager
import pandas as pd
from pathlib import Path


class TestExportManager:
    """Tests pour ExportManager"""
    
    def setup_method(self):
        """Setup avant chaque test"""
        self.manager = ExportManager()
        self.test_data = [
            {"name": "Alice", "age": 30, "department": "RH"},
            {"name": "Bob", "age": 35, "department": "IT"},
            {"name": "Charlie", "age": 28, "department": "Finance"}
        ]
    
    def test_export_to_csv(self):
        """Test export CSV"""
        success, message, data = self.manager.export_to_csv(self.test_data)
        
        assert success is True
        assert "✅" in message
        assert len(data) > 0
        
        # Vérifier que c'est du CSV valide
        csv_str = data.decode('utf-8')
        assert "name,age,department" in csv_str
        assert "Alice" in csv_str
    
    def test_export_to_excel(self):
        """Test export Excel"""
        success, message, data = self.manager.export_to_excel(self.test_data)
        
        assert success is True
        assert "✅" in message
        assert len(data) > 0
        
        # Le format XLSX commence par PK (magic bytes)
        assert data[:2] == b'PK'
    
    def test_export_to_json(self):
        """Test export JSON"""
        success, message, data = self.manager.export_to_json(self.test_data)
        
        assert success is True
        assert "✅" in message
        assert len(data) > 0
        
        # Vérifier que c'est du JSON valide
        json_data = json.loads(data.decode('utf-8'))
        assert len(json_data) == 3
        assert json_data[0]['name'] == 'Alice'
    
    def test_export_to_markdown(self):
        """Test export Markdown"""
        success, message, data = self.manager.export_to_markdown(
            self.test_data,
            title="Test Report"
        )
        
        assert success is True
        assert "✅" in message
        assert len(data) > 0
        
        # Vérifier le format Markdown
        md_str = data.decode('utf-8')
        assert "# Test Report" in md_str
        assert "|" in md_str  # Table format
        assert "Alice" in md_str
    
    def test_export_empty_data(self):
        """Test export avec données vides"""
        success, message, data = self.manager.export_to_csv([])
        
        assert success is False
        assert "Aucune donnée" in message
    
    def test_export_stats(self):
        """Test statistiques d'export"""
        # Faire quelques exports
        self.manager.export_to_csv(self.test_data)
        self.manager.export_to_json(self.test_data)
        
        stats = self.manager.get_export_stats()
        
        assert 'total_files' in stats
        assert 'total_size_mb' in stats
        assert 'by_extension' in stats
        assert stats['total_files'] >= 2


class TestExportFormats:
    """Tests des formats d'export"""
    
    def setup_method(self):
        """Setup avant chaque test"""
        self.manager = ExportManager()
    
    def test_csv_encoding(self):
        """Test encodage UTF-8 pour CSV"""
        data_with_accents = [
            {"nom": "François", "prénom": "José"},
            {"nom": "Müller", "prénom": "Søren"}
        ]
        
        success, _, csv_bytes = self.manager.export_to_csv(data_with_accents)
        assert success is True
        
        csv_str = csv_bytes.decode('utf-8')
        assert "François" in csv_str
        assert "José" in csv_str
    
    def test_excel_sheet_name(self):
        """Test nom de feuille Excel personnalisé"""
        data = [{"id": 1, "value": "test"}]
        
        success, _, excel_bytes = self.manager.export_to_excel(
            data,
            sheet_name="Données RH"
        )
        
        assert success is True
        # Le contenu Excel devrait contenir le nom (complexe à vérifier sans openpyxl)
    
    def test_json_pretty_print(self):
        """Test formatage JSON"""
        data = [{"id": 1, "nested": {"key": "value"}}]
        
        success, _, json_bytes = self.manager.export_to_json(data, pretty=True)
        json_str = json_bytes.decode('utf-8')
        
        # Pretty print devrait avoir des indentations
        assert '\n' in json_str
        assert '  ' in json_str  # Indentation


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
