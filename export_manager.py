#!/usr/bin/env python3
"""
Export Manager - Export de données vers différents formats
Permet l'export en CSV, Excel, JSON, et PDF
"""

import pandas as pd
import json
import logging
from typing import List, Dict, Any, Optional
from pathlib import Path
from datetime import datetime
from io import BytesIO, StringIO


logger = logging.getLogger(__name__)


class ExportManager:
    """
    Gestionnaire d'export de données
    
    Formats supportés:
    - CSV
    - Excel (XLSX)
    - JSON
    - Markdown
    """
    
    def __init__(self):
        self.export_dir = Path("exports")
        self.export_dir.mkdir(exist_ok=True)
    
    def export_to_csv(self, data: List[Dict[str, Any]], filename: Optional[str] = None) -> tuple[bool, str, bytes]:
        """
        Export vers CSV
        
        Args:
            data: Données à exporter
            filename: Nom du fichier (optionnel)
            
        Returns:
            (success, message, bytes_data)
        """
        try:
            if not data:
                return False, "Aucune donnée à exporter", b""
            
            # Convertir en DataFrame
            df = pd.DataFrame(data)
            
            # Générer le nom de fichier si non fourni
            if not filename:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"export_{timestamp}.csv"
            
            # Export en mémoire
            csv_buffer = StringIO()
            df.to_csv(csv_buffer, index=False, encoding='utf-8')
            csv_bytes = csv_buffer.getvalue().encode('utf-8')
            
            # Sauvegarder aussi sur disque
            filepath = self.export_dir / filename
            df.to_csv(filepath, index=False, encoding='utf-8')
            
            logger.info(f"Export CSV réussi: {filename} ({len(data)} lignes)")
            return True, f"✅ Exporté vers {filename}", csv_bytes
            
        except Exception as e:
            logger.error(f"Erreur export CSV: {e}")
            return False, f"❌ Erreur: {str(e)}", b""
    
    def export_to_excel(self, data: List[Dict[str, Any]], filename: Optional[str] = None, 
                       sheet_name: str = "Données") -> tuple[bool, str, bytes]:
        """
        Export vers Excel (XLSX)
        
        Args:
            data: Données à exporter
            filename: Nom du fichier (optionnel)
            sheet_name: Nom de la feuille
            
        Returns:
            (success, message, bytes_data)
        """
        try:
            if not data:
                return False, "Aucune donnée à exporter", b""
            
            # Convertir en DataFrame
            df = pd.DataFrame(data)
            
            # Générer le nom de fichier si non fourni
            if not filename:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"export_{timestamp}.xlsx"
            
            # Export en mémoire avec formatage
            excel_buffer = BytesIO()
            with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name=sheet_name, index=False)
                
                # Ajuster la largeur des colonnes
                worksheet = writer.sheets[sheet_name]
                for idx, col in enumerate(df.columns):
                    max_length = max(
                        df[col].astype(str).apply(len).max(),
                        len(str(col))
                    )
                    worksheet.column_dimensions[chr(65 + idx)].width = min(max_length + 2, 50)
            
            excel_bytes = excel_buffer.getvalue()
            
            # Sauvegarder aussi sur disque
            filepath = self.export_dir / filename
            with open(filepath, 'wb') as f:
                f.write(excel_bytes)
            
            logger.info(f"Export Excel réussi: {filename} ({len(data)} lignes)")
            return True, f"✅ Exporté vers {filename}", excel_bytes
            
        except Exception as e:
            logger.error(f"Erreur export Excel: {e}")
            return False, f"❌ Erreur: {str(e)}", b""
    
    def export_to_json(self, data: List[Dict[str, Any]], filename: Optional[str] = None,
                      pretty: bool = True) -> tuple[bool, str, bytes]:
        """
        Export vers JSON
        
        Args:
            data: Données à exporter
            filename: Nom du fichier (optionnel)
            pretty: Formatage indenté
            
        Returns:
            (success, message, bytes_data)
        """
        try:
            if not data:
                return False, "Aucune donnée à exporter", b""
            
            # Générer le nom de fichier si non fourni
            if not filename:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"export_{timestamp}.json"
            
            # Convertir en JSON
            indent = 2 if pretty else None
            json_str = json.dumps(data, indent=indent, ensure_ascii=False, default=str)
            json_bytes = json_str.encode('utf-8')
            
            # Sauvegarder aussi sur disque
            filepath = self.export_dir / filename
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(json_str)
            
            logger.info(f"Export JSON réussi: {filename} ({len(data)} éléments)")
            return True, f"✅ Exporté vers {filename}", json_bytes
            
        except Exception as e:
            logger.error(f"Erreur export JSON: {e}")
            return False, f"❌ Erreur: {str(e)}", b""
    
    def export_to_markdown(self, data: List[Dict[str, Any]], filename: Optional[str] = None,
                          title: Optional[str] = None) -> tuple[bool, str, bytes]:
        """
        Export vers Markdown (tableau)
        
        Args:
            data: Données à exporter
            filename: Nom du fichier (optionnel)
            title: Titre du document
            
        Returns:
            (success, message, bytes_data)
        """
        try:
            if not data:
                return False, "Aucune donnée à exporter", b""
            
            # Convertir en DataFrame
            df = pd.DataFrame(data)
            
            # Générer le nom de fichier si non fourni
            if not filename:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"export_{timestamp}.md"
            
            # Créer le contenu Markdown
            markdown_lines = []
            
            if title:
                markdown_lines.append(f"# {title}\n")
                markdown_lines.append(f"*Généré le {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n")
            
            # Convertir le DataFrame en table Markdown
            markdown_lines.append(df.to_markdown(index=False))
            markdown_lines.append(f"\n**Total**: {len(data)} lignes\n")
            
            markdown_str = "\n".join(markdown_lines)
            markdown_bytes = markdown_str.encode('utf-8')
            
            # Sauvegarder aussi sur disque
            filepath = self.export_dir / filename
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(markdown_str)
            
            logger.info(f"Export Markdown réussi: {filename} ({len(data)} lignes)")
            return True, f"✅ Exporté vers {filename}", markdown_bytes
            
        except Exception as e:
            logger.error(f"Erreur export Markdown: {e}")
            return False, f"❌ Erreur: {str(e)}", b""
    
    def get_export_stats(self) -> Dict[str, Any]:
        """Retourne les statistiques des exports"""
        try:
            files = list(self.export_dir.glob("*"))
            total_size = sum(f.stat().st_size for f in files if f.is_file())
            
            by_extension = {}
            for f in files:
                if f.is_file():
                    ext = f.suffix
                    by_extension[ext] = by_extension.get(ext, 0) + 1
            
            return {
                'total_files': len(files),
                'total_size_mb': round(total_size / (1024 * 1024), 2),
                'by_extension': by_extension
            }
        except Exception as e:
            logger.error(f"Erreur stats exports: {e}")
            return {}
    
    def cleanup_old_exports(self, days: int = 7):
        """
        Nettoie les exports de plus de N jours
        
        Args:
            days: Nombre de jours
        """
        try:
            cutoff_time = datetime.now().timestamp() - (days * 24 * 3600)
            deleted = 0
            
            for f in self.export_dir.glob("*"):
                if f.is_file() and f.stat().st_mtime < cutoff_time:
                    f.unlink()
                    deleted += 1
            
            logger.info(f"Nettoyé {deleted} exports de plus de {days} jours")
            return deleted
        except Exception as e:
            logger.error(f"Erreur nettoyage exports: {e}")
            return 0


# Instance globale
export_manager = ExportManager()
