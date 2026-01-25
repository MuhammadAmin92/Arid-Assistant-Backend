import faiss
import numpy as np
import pickle
import os
from typing import List, Dict, Tuple
from sentence_transformers import SentenceTransformer

class VectorStore:
    """FAISS-based vector store for document embeddings"""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2", store_path: str = "vector_store"):
        """Initialize vector store with embedding model"""
        self.model = SentenceTransformer(model_name)
        self.store_path = store_path
        self.dimension = 384  # Default for all-MiniLM-L6-v2
        
        # Initialize FAISS index
        self.index = faiss.IndexFlatL2(self.dimension)
        self.documents = []  # Store original documents
        self.metadata = []   # Store metadata
        
        # Create store directory if it doesn't exist
        os.makedirs(store_path, exist_ok=True)
        
        # Try to load existing index
        self.load_index()
    
    def create_embeddings(self, texts: List[str]) -> np.ndarray:
        """Create embeddings for a list of texts"""
        embeddings = self.model.encode(texts, show_progress_bar=True)
        return np.array(embeddings).astype('float32')
    
    def add_documents(self, texts: List[str], metadata: List[Dict] = None):
        """Add documents to the vector store"""
        if not texts:
            return
        
        # Create embeddings
        embeddings = self.create_embeddings(texts)
        
        # Add to FAISS index
        self.index.add(embeddings)
        
        # Store documents and metadata
        self.documents.extend(texts)
        if metadata:
            self.metadata.extend(metadata)
        else:
            self.metadata.extend([{}] * len(texts))
        
        print(f"✅ Added {len(texts)} documents. Total: {len(self.documents)}")
    
    def search(self, query: str, k: int = 5) -> List[Tuple[str, float, Dict]]:
        """Search for similar documents"""
        if len(self.documents) == 0:
            return []
        
        # Create query embedding
        query_embedding = self.create_embeddings([query])
        
        # Search in FAISS
        distances, indices = self.index.search(query_embedding, k)
        
        # Prepare results
        results = []
        for i, (dist, idx) in enumerate(zip(distances[0], indices[0])):
            if idx < len(self.documents):
                results.append((
                    self.documents[idx],
                    float(dist),
                    self.metadata[idx]
                ))
        
        return results
    
    def save_index(self):
        """Save FAISS index and metadata to disk"""
        try:
            # Save FAISS index
            faiss.write_index(self.index, os.path.join(self.store_path, "index.faiss"))
            
            # Save documents and metadata
            with open(os.path.join(self.store_path, "documents.pkl"), "wb") as f:
                pickle.dump(self.documents, f)
            
            with open(os.path.join(self.store_path, "metadata.pkl"), "wb") as f:
                pickle.dump(self.metadata, f)
            
            print(f"✅ Saved vector store with {len(self.documents)} documents")
        except Exception as e:
            print(f"❌ Error saving index: {e}")
    
    def load_index(self):
        """Load FAISS index and metadata from disk"""
        try:
            index_path = os.path.join(self.store_path, "index.faiss")
            docs_path = os.path.join(self.store_path, "documents.pkl")
            meta_path = os.path.join(self.store_path, "metadata.pkl")
            
            if os.path.exists(index_path):
                self.index = faiss.read_index(index_path)
                
                with open(docs_path, "rb") as f:
                    self.documents = pickle.load(f)
                
                with open(meta_path, "rb") as f:
                    self.metadata = pickle.load(f)
                
                print(f"✅ Loaded vector store with {len(self.documents)} documents")
            else:
                print("ℹ️ No existing vector store found. Starting fresh.")
        except Exception as e:
            print(f"⚠️ Could not load index: {e}")
    
    def clear(self):
        """Clear all documents and reset index"""
        self.index = faiss.IndexFlatL2(self.dimension)
        self.documents = []
        self.metadata = []
        print("✅ Vector store cleared")
    
    def get_stats(self) -> Dict:
        """Get statistics about the vector store"""
        return {
            "total_documents": len(self.documents),
            "index_size": self.index.ntotal,
            "dimension": self.dimension
        }