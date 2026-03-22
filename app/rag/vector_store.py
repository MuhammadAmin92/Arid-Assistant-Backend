import faiss
import numpy as np
import pickle
import os
from openai import OpenAI
from typing import List, Tuple
from dotenv import load_dotenv

# Load environment variables at the top
load_dotenv()

class VectorStore:
    def __init__(self, store_path: str = "vector_store"):
        self.store_path = store_path
        self.index = None
        self.documents = []
        self.metadata = []
        self.dimension = 1536  # OpenAI embedding dimension
        
        # Initialize OpenAI client
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in environment variables!")
        
        self.client = OpenAI(api_key=api_key)
        print(f"✅ OpenAI client initialized")
        
        # Load existing index if available
        self.load()
    
    def get_embedding(self, text: str) -> List[float]:
        """Get embedding from OpenAI"""
        try:
            response = self.client.embeddings.create(
                model="text-embedding-3-small",
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            print(f"❌ Error getting embedding: {e}")
            return [0.0] * self.dimension
    
    def add_documents(self, documents: List[str], metadata: List[dict] = None):
        """Add documents to the vector store"""
        print(f"📚 Adding {len(documents)} documents...")
        
        # Get embeddings for all documents
        embeddings = []
        for i, doc in enumerate(documents):
            if i % 10 == 0:
                print(f"⏳ Processing document {i+1}/{len(documents)}...")
            emb = self.get_embedding(doc)
            embeddings.append(emb)
        
        embeddings_array = np.array(embeddings).astype('float32')
        
        # Create or update FAISS index
        if self.index is None:
            self.index = faiss.IndexFlatL2(self.dimension)
        
        self.index.add(embeddings_array)
        self.documents.extend(documents)
        
        if metadata:
            self.metadata.extend(metadata)
        else:
            self.metadata.extend([{}] * len(documents))
        
        print(f"✅ Added {len(documents)} documents. Total: {len(self.documents)}")
    
    def search(self, query: str, k: int = 5) -> List[Tuple[str, float, dict]]:
        """Search for similar documents"""
        if self.index is None or len(self.documents) == 0:
            print("⚠️ No documents in vector store")
            return []
        
        # Get query embedding
        query_embedding = np.array([self.get_embedding(query)]).astype('float32')
        
        # Search
        k = min(k, len(self.documents))
        distances, indices = self.index.search(query_embedding, k)
        
        results = []
        for idx, distance in zip(indices[0], distances[0]):
            if idx < len(self.documents):
                results.append((
                    self.documents[idx],
                    float(distance),
                    self.metadata[idx] if idx < len(self.metadata) else {}
                ))
        
        return results
    
    def save(self):
        """Save index and documents to disk"""
        os.makedirs(self.store_path, exist_ok=True)
        
        if self.index is not None:
            faiss.write_index(self.index, f"{self.store_path}/faiss.index")
        
        with open(f"{self.store_path}/documents.pkl", "wb") as f:
            pickle.dump(self.documents, f)
        
        with open(f"{self.store_path}/metadata.pkl", "wb") as f:
            pickle.dump(self.metadata, f)
        
        print(f"💾 Saved vector store to {self.store_path}")
    
    def load(self):
        """Load index and documents from disk"""
        try:
            if os.path.exists(f"{self.store_path}/faiss.index"):
                self.index = faiss.read_index(f"{self.store_path}/faiss.index")
                print(f"✅ Loaded FAISS index")
            
            if os.path.exists(f"{self.store_path}/documents.pkl"):
                with open(f"{self.store_path}/documents.pkl", "rb") as f:
                    self.documents = pickle.load(f)
                print(f"✅ Loaded {len(self.documents)} documents")
            
            if os.path.exists(f"{self.store_path}/metadata.pkl"):
                with open(f"{self.store_path}/metadata.pkl", "rb") as f:
                    self.metadata = pickle.load(f)
        except Exception as e:
            print(f"⚠️ Could not load existing index: {e}")
    
    def clear(self):
        """Clear the vector store"""
        self.index = None
        self.documents = []
        self.metadata = []
        print("🗑️ Cleared vector store")