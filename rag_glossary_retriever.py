#!/usr/bin/env python3
"""
RAG Glossary Retriever with FAISS
Indexes HR business glossary terms and definitions for semantic search
Enables AI to retrieve business context before generating SQL
"""

import os
import sys
import json
import yaml
import pickle
import logging
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from pathlib import Path
from datetime import datetime

# Try importing required packages
try:
    import numpy as np
    import faiss
    from sentence_transformers import SentenceTransformer
except ImportError as e:
    print(f"❌ Missing dependencies: {e}")
    print("Install with: pip install numpy faiss-cpu sentence-transformers")
    sys.exit(1)

# ============================================================================
# LOGGING CONFIGURATION
# ============================================================================

logging.basicConfig(
    level=logging.INFO,
    format='[%(levelname)s] %(asctime)s - %(name)s - %(message)s'
)
logger = logging.getLogger("RAG_Glossary")

# ============================================================================
# DATA STRUCTURES
# ============================================================================

@dataclass
class GlossaryTerm:
    """Represents a single glossary term"""
    id: str
    term: str
    aliases: List[str]
    category: str
    definition: str
    formula: str
    sql_mapping: str
    impact: str
    target: str
    embedding: Optional[np.ndarray] = None

@dataclass
class RetrievalResult:
    """Result of a glossary retrieval"""
    term: str
    term_id: str
    similarity_score: float
    definition: str
    formula: str
    sql_mapping: str
    category: str
    impact: str


class RAGGlossaryRetriever:
    """Semantic search retriever for HR business glossary"""
    
    def __init__(self, 
                 glossary_path: str = None,
                 embedding_model: str = "all-MiniLM-L6-v2",
                 index_path: str = None):
        """
        Initialize RAG Glossary Retriever
        
        Args:
            glossary_path: Path to hr_business_glossary.yaml
            embedding_model: Sentence transformer model to use
            index_path: Path to store/load FAISS index
        """
        self.glossary_path = glossary_path or self._find_glossary()
        self.index_path = index_path or self._get_default_index_path()
        self.embedding_model_name = embedding_model
        
        logger.info(f"Loading embedding model: {embedding_model}")
        self.encoder = SentenceTransformer(embedding_model)
        
        # Storage for terms
        self.terms: Dict[str, GlossaryTerm] = {}
        self.term_ids: List[str] = []  # Maps FAISS index to term IDs
        self.faiss_index: Optional[faiss.IndexFlatL2] = None
        
        # Counters for reporting
        self.retrieval_count = 0
        self.cache_hits = 0
        self.cache_misses = 0
        
        # Load glossary and index
        self._load_glossary()
        self._load_or_create_index()
    
    def _find_glossary(self) -> str:
        """Find glossary file in common locations"""
        possible_paths = [
            "hr_business_glossary.yaml",
            "./bi_rh_project/hr_business_glossary.yaml",
            "../bi_rh_project/hr_business_glossary.yaml",
        ]
        for path in possible_paths:
            if os.path.exists(path):
                return path
        raise FileNotFoundError("hr_business_glossary.yaml not found")
    
    def _get_default_index_path(self) -> str:
        """Get default index storage path"""
        return "./bi_rh_project/.rag_cache/glossary_faiss.index"
    
    def _load_glossary(self) -> None:
        """Load glossary from YAML file"""
        logger.info(f"Loading glossary from: {self.glossary_path}")
        
        with open(self.glossary_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        
        glossary_entries = data.get('glossary', [])
        logger.info(f"Found {len(glossary_entries)} glossary entries")
        
        for entry in glossary_entries:
            term_id = entry.get('id')
            term = GlossaryTerm(
                id=term_id,
                term=entry.get('term', ''),
                aliases=entry.get('aliases', []),
                category=entry.get('category', ''),
                definition=entry.get('definition', ''),
                formula=entry.get('formula', ''),
                sql_mapping=entry.get('sql_mapping', ''),
                impact=entry.get('impact', ''),
                target=entry.get('target', '')
            )
            self.terms[term_id] = term
        
        logger.info(f"✅ Loaded {len(self.terms)} glossary terms")
    
    def _load_or_create_index(self) -> None:
        """Load existing FAISS index or create new one"""
        # Create cache directory if needed
        cache_dir = os.path.dirname(self.index_path)
        os.makedirs(cache_dir, exist_ok=True)
        
        # Check if index exists
        if os.path.exists(self.index_path) and os.path.exists(
            self.index_path.replace('.index', '_metadata.pkl')
        ):
            logger.info("Loading existing FAISS index...")
            self._load_index()
        else:
            logger.info("Creating new FAISS index...")
            self._create_index()
    
    def _load_index(self) -> None:
        """Load FAISS index from disk"""
        try:
            self.faiss_index = faiss.read_index(self.index_path)
            
            # Load metadata
            metadata_path = self.index_path.replace('.index', '_metadata.pkl')
            with open(metadata_path, 'rb') as f:
                metadata = pickle.load(f)
                self.term_ids = metadata['term_ids']
            
            logger.info(f"✅ FAISS Index loaded ({len(self.term_ids)} vectors)")
        except Exception as e:
            logger.warning(f"Failed to load index: {e}. Creating new...")
            self._create_index()
    
    def _create_index(self) -> None:
        """Create FAISS index from glossary terms"""
        logger.info("Building embeddings for glossary terms...")
        
        # Prepare texts for embedding
        texts_to_embed = []
        self.term_ids = []
        
        for term_id, term in self.terms.items():
            # Combine term name, aliases, and definition for embedding
            combined_text = f"{term.term} {' '.join(term.aliases)} {term.definition}"
            texts_to_embed.append(combined_text)
            self.term_ids.append(term_id)
        
        # Generate embeddings
        logger.info(f"Encoding {len(texts_to_embed)} terms...")
        embeddings = self.encoder.encode(
            texts_to_embed,
            show_progress_bar=True,
            convert_to_numpy=True
        )
        
        # Create FAISS index
        dimension = embeddings.shape[1]
        self.faiss_index = faiss.IndexFlatL2(dimension)
        self.faiss_index.add(embeddings.astype(np.float32))
        
        # Save index
        faiss.write_index(self.faiss_index, self.index_path)
        
        # Save metadata
        metadata_path = self.index_path.replace('.index', '_metadata.pkl')
        with open(metadata_path, 'wb') as f:
            pickle.dump({'term_ids': self.term_ids}, f)
        
        logger.info(f"✅ FAISS Index created and saved ({len(embeddings)} vectors)")
    
    def retrieve(self, query: str, top_k: int = 5, threshold: float = 0.5) -> List[RetrievalResult]:
        """
        Retrieve glossary terms matching the query
        
        Args:
            query: Natural language query
            top_k: Number of results to return
            threshold: Similarity threshold (0-1, lower is better for L2)
        
        Returns:
            List of RetrievalResult objects
        """
        self.retrieval_count += 1
        
        logger.debug(f"Query: '{query}'")
        
        # Encode query
        query_embedding = self.encoder.encode(
            query,
            convert_to_numpy=True
        ).reshape(1, -1).astype(np.float32)
        
        # Search FAISS index
        distances, indices = self.faiss_index.search(query_embedding, top_k)
        
        results = []
        for distance, idx in zip(distances[0], indices[0]):
            if idx >= 0 and idx < len(self.term_ids):
                term_id = self.term_ids[idx]
                term = self.terms[term_id]
                
                # Convert L2 distance to similarity score (0-1)
                # Lower distance = higher similarity
                similarity = 1.0 / (1.0 + distance)
                
                if similarity >= threshold:
                    result = RetrievalResult(
                        term=term.term,
                        term_id=term_id,
                        similarity_score=round(similarity, 3),
                        definition=term.definition,
                        formula=term.formula,
                        sql_mapping=term.sql_mapping,
                        category=term.category,
                        impact=term.impact
                    )
                    results.append(result)
        
        logger.info(f"Retrieved {len(results)} terms (threshold: {threshold})")
        return results
    
    def retrieve_by_term_id(self, term_id: str) -> Optional[GlossaryTerm]:
        """Retrieve a specific term by ID"""
        return self.terms.get(term_id)
    
    def retrieve_by_category(self, category: str) -> List[GlossaryTerm]:
        """Retrieve all terms in a category"""
        return [term for term in self.terms.values() if term.category == category]
    
    def search_aliases(self, query: str) -> List[GlossaryTerm]:
        """Search by exact alias match"""
        results = []
        query_lower = query.lower()
        for term in self.terms.values():
            if query_lower in [alias.lower() for alias in term.aliases]:
                results.append(term)
        return results
    
    def get_categories(self) -> List[str]:
        """Get all available categories"""
        return sorted(list(set(term.category for term in self.terms.values())))
    
    def get_statistics(self) -> Dict:
        """Get RAG statistics"""
        return {
            'total_terms': len(self.terms),
            'total_categories': len(self.get_categories()),
            'categories': self.get_categories(),
            'retrievals': self.retrieval_count,
            'embedding_model': self.embedding_model_name,
            'index_path': self.index_path,
            'faiss_index_size': self.faiss_index.ntotal if self.faiss_index else 0,
        }


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def format_retrieval_result(result: RetrievalResult) -> str:
    """Format retrieval result for display"""
    output = []
    output.append(f"📌 Term: {result.term}")
    output.append(f"   ID: {result.term_id}")
    output.append(f"   Category: {result.category}")
    output.append(f"   Similarity: {result.similarity_score}")
    output.append(f"\n📖 Definition:\n{result.definition}")
    output.append(f"\n📐 Formula:\n{result.formula}")
    output.append(f"\n💻 SQL:\n{result.sql_mapping}")
    output.append(f"\n💡 Impact:\n{result.impact}")
    return "\n".join(output)


def print_retrieval_results(results: List[RetrievalResult]) -> None:
    """Print retrieval results in formatted way"""
    if not results:
        print("❌ No results found")
        return
    
    print(f"\n✅ Found {len(results)} matches:\n")
    for i, result in enumerate(results, 1):
        print(f"\n{'='*80}")
        print(f"Result #{i}")
        print(f"{'='*80}")
        print(format_retrieval_result(result))


# ============================================================================
# DEMO & TESTING
# ============================================================================

def demo():
    """Demo the RAG retriever"""
    print("🚀 RAG Glossary Retriever Demo\n")
    
    # Initialize
    retriever = RAGGlossaryRetriever()
    
    # Print statistics
    stats = retriever.get_statistics()
    print(f"📊 Statistics:")
    print(f"   Total terms: {stats['total_terms']}")
    print(f"   Categories: {', '.join(stats['categories'])}\n")
    
    # Test queries
    test_queries = [
        "What is the hiring success rate?",
        "Calculate average time to hire",
        "Which are the most demanded skills?",
        "Active candidates in last 90 days",
        "Interview success definition",
    ]
    
    for query in test_queries:
        print(f"\n{'='*80}")
        print(f"Query: {query}")
        print(f"{'='*80}")
        results = retriever.retrieve(query, top_k=2)
        print_retrieval_results(results)


if __name__ == "__main__":
    demo()
