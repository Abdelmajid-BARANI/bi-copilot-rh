"""
FAISS Indexer pour le Glossaire RH
Utilise des embeddings vectoriels pour la recherche sémantique des KPIs
"""

import os
import yaml
import pickle
import numpy as np
from typing import List, Dict, Optional, Tuple
from pathlib import Path

# Try to import FAISS
try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    print("⚠️ FAISS not installed. Using fallback fuzzy matching.")

# Try to import sentence-transformers for embeddings
try:
    from sentence_transformers import SentenceTransformer
    SBERT_AVAILABLE = True
except ImportError:
    SBERT_AVAILABLE = False
    print("⚠️ sentence-transformers not installed. Using fallback.")


class FAISSGlossaryRetriever:
    """
    RAG Retriever utilisant FAISS pour la recherche sémantique dans le glossaire RH.
    Fallback vers fuzzy matching si FAISS n'est pas disponible.
    """
    
    def __init__(self, 
                 glossary_path: str = "hr_business_glossary.yaml",
                 model_name: str = "all-MiniLM-L6-v2",
                 index_path: str = "faiss_index"):
        """
        Initialise le retriever FAISS.
        
        Args:
            glossary_path: Chemin vers le fichier YAML du glossaire
            model_name: Nom du modèle sentence-transformers
            index_path: Dossier pour sauvegarder l'index FAISS
        """
        self.glossary_path = Path(glossary_path)
        self.model_name = model_name
        self.index_path = Path(index_path)
        
        self.glossary: Dict = {}
        self.kpis: List[Dict] = []
        self.documents: List[str] = []
        self.embeddings: Optional[np.ndarray] = None
        self.index: Optional[object] = None
        self.model: Optional[object] = None
        
        self._load_glossary()
        
        if FAISS_AVAILABLE and SBERT_AVAILABLE:
            self._initialize_faiss()
        else:
            print("📝 Using fuzzy matching fallback")
    
    def _load_glossary(self):
        """Charge le glossaire YAML."""
        if not self.glossary_path.exists():
            print(f"⚠️ Glossary not found: {self.glossary_path}")
            return
        
        with open(self.glossary_path, 'r', encoding='utf-8') as f:
            self.glossary = yaml.safe_load(f)
        
        # Extract KPIs
        self.kpis = self.glossary.get('kpis', [])
        
        # Create searchable documents
        self.documents = []
        for kpi in self.kpis:
            # Combine all KPI info into a searchable document
            doc = f"{kpi.get('name', '')} {kpi.get('definition', '')} "
            doc += f"{kpi.get('formula', '')} {kpi.get('interpretation', '')} "
            doc += f"{' '.join(kpi.get('synonyms', []))}"
            self.documents.append(doc.lower())
        
        print(f"✅ Loaded {len(self.kpis)} KPIs from glossary")
    
    def _initialize_faiss(self):
        """Initialise FAISS avec les embeddings."""
        # Check for cached index
        index_file = self.index_path / "faiss.index"
        embeddings_file = self.index_path / "embeddings.pkl"
        
        if index_file.exists() and embeddings_file.exists():
            print("📂 Loading cached FAISS index...")
            self._load_index()
            return
        
        print("🔄 Building FAISS index...")
        
        # Load embedding model
        self.model = SentenceTransformer(self.model_name)
        
        # Generate embeddings
        self.embeddings = self.model.encode(
            self.documents,
            convert_to_numpy=True,
            show_progress_bar=True
        )
        
        # Build FAISS index
        dimension = self.embeddings.shape[1]
        self.index = faiss.IndexFlatL2(dimension)  # L2 distance
        self.index.add(self.embeddings)
        
        # Save index
        self._save_index()
        
        print(f"✅ FAISS index built with {len(self.documents)} documents")
    
    def _save_index(self):
        """Sauvegarde l'index FAISS."""
        self.index_path.mkdir(exist_ok=True)
        
        # Save FAISS index
        faiss.write_index(self.index, str(self.index_path / "faiss.index"))
        
        # Save embeddings and metadata
        with open(self.index_path / "embeddings.pkl", 'wb') as f:
            pickle.dump({
                'embeddings': self.embeddings,
                'documents': self.documents,
                'kpis': self.kpis
            }, f)
        
        print(f"💾 Index saved to {self.index_path}")
    
    def _load_index(self):
        """Charge l'index FAISS depuis le cache."""
        # Load FAISS index
        self.index = faiss.read_index(str(self.index_path / "faiss.index"))
        
        # Load metadata
        with open(self.index_path / "embeddings.pkl", 'rb') as f:
            data = pickle.load(f)
            self.embeddings = data['embeddings']
            self.documents = data['documents']
            self.kpis = data['kpis']
        
        # Load model for query encoding
        self.model = SentenceTransformer(self.model_name)
        
        print(f"✅ Loaded index with {len(self.documents)} documents")
    
    def search(self, query: str, top_k: int = 3) -> List[Tuple[Dict, float]]:
        """
        Recherche les KPIs les plus pertinents pour une question.
        
        Args:
            query: Question en langage naturel
            top_k: Nombre de résultats à retourner
            
        Returns:
            Liste de tuples (KPI, score)
        """
        if FAISS_AVAILABLE and SBERT_AVAILABLE and self.index is not None:
            return self._faiss_search(query, top_k)
        else:
            return self._fuzzy_search(query, top_k)
    
    def _faiss_search(self, query: str, top_k: int) -> List[Tuple[Dict, float]]:
        """Recherche avec FAISS."""
        # Encode query
        query_embedding = self.model.encode([query.lower()])
        
        # Search
        distances, indices = self.index.search(query_embedding, min(top_k, len(self.kpis)))
        
        results = []
        for i, idx in enumerate(indices[0]):
            if idx < len(self.kpis):
                # Convert L2 distance to similarity score (0-1)
                score = 1 / (1 + distances[0][i])
                results.append((self.kpis[idx], score))
        
        return results
    
    def _fuzzy_search(self, query: str, top_k: int) -> List[Tuple[Dict, float]]:
        """Recherche avec fuzzy matching (fallback)."""
        query_lower = query.lower()
        query_words = set(query_lower.split())
        
        scores = []
        for i, doc in enumerate(self.documents):
            doc_words = set(doc.split())
            # Jaccard similarity
            intersection = len(query_words & doc_words)
            union = len(query_words | doc_words)
            score = intersection / union if union > 0 else 0
            scores.append((i, score))
        
        # Sort by score
        scores.sort(key=lambda x: x[1], reverse=True)
        
        results = []
        for idx, score in scores[:top_k]:
            if score > 0:
                results.append((self.kpis[idx], score))
        
        return results
    
    def get_context_for_query(self, query: str, top_k: int = 3) -> str:
        """
        Génère un contexte RAG pour une question.
        
        Args:
            query: Question en langage naturel
            top_k: Nombre de KPIs à inclure
            
        Returns:
            Contexte formaté pour le LLM
        """
        results = self.search(query, top_k)
        
        if not results:
            return "Aucun KPI pertinent trouvé dans le glossaire."
        
        context_parts = ["## KPIs Pertinents du Glossaire:\n"]
        
        for kpi, score in results:
            context_parts.append(f"### {kpi.get('name', 'KPI')}")
            context_parts.append(f"- **Définition**: {kpi.get('definition', 'N/A')}")
            context_parts.append(f"- **Formule**: {kpi.get('formula', 'N/A')}")
            context_parts.append(f"- **Tables**: {', '.join(kpi.get('tables', []))}")
            context_parts.append(f"- **Colonnes**: {', '.join(kpi.get('columns', []))}")
            context_parts.append(f"- **Exemple SQL**: `{kpi.get('sql_example', 'N/A')}`")
            context_parts.append(f"- **Score de pertinence**: {score:.2f}\n")
        
        return "\n".join(context_parts)
    
    def rebuild_index(self):
        """Reconstruit l'index FAISS."""
        if FAISS_AVAILABLE and SBERT_AVAILABLE:
            # Clear cache
            if self.index_path.exists():
                import shutil
                shutil.rmtree(self.index_path)
            
            # Rebuild
            self._initialize_faiss()
            print("✅ Index rebuilt successfully")
        else:
            print("⚠️ FAISS or sentence-transformers not available")


# Singleton instance
_retriever: Optional[FAISSGlossaryRetriever] = None


def get_retriever(glossary_path: str = "hr_business_glossary.yaml") -> FAISSGlossaryRetriever:
    """
    Retourne une instance singleton du retriever.
    """
    global _retriever
    if _retriever is None:
        _retriever = FAISSGlossaryRetriever(glossary_path)
    return _retriever


def search_glossary(query: str, top_k: int = 3) -> List[Tuple[Dict, float]]:
    """
    Recherche dans le glossaire (fonction utilitaire).
    """
    retriever = get_retriever()
    return retriever.search(query, top_k)


def get_rag_context(query: str, top_k: int = 3) -> str:
    """
    Retourne le contexte RAG pour une question.
    """
    retriever = get_retriever()
    return retriever.get_context_for_query(query, top_k)


if __name__ == "__main__":
    # Test
    print("=== Test FAISS Glossary Retriever ===\n")
    
    retriever = FAISSGlossaryRetriever()
    
    test_queries = [
        "Combien de candidats par offre d'emploi?",
        "Quel est le taux d'acceptation?",
        "Délai moyen de recrutement",
        "Nombre d'entretiens par recruteur"
    ]
    
    for query in test_queries:
        print(f"\n📝 Query: {query}")
        print("-" * 50)
        results = retriever.search(query, top_k=2)
        for kpi, score in results:
            print(f"  → {kpi.get('name')} (score: {score:.2f})")
