"""
Test script for RAG components
Run this from the backend root directory: python test_rag.py
"""

import sys
from app.rag.document_processor import DocumentProcessor
from app.rag.vector_store import VectorStore

def test_document_processor():
    """Test document processing"""
    print("\n" + "="*60)
    print("TESTING DOCUMENT PROCESSOR")
    print("="*60 + "\n")
    
    processor = DocumentProcessor(chunk_size=200, chunk_overlap=20)
    
    # Test with sample text
    sample_text = """
    PMAS Arid Agriculture University Rawalpindi offers various undergraduate and graduate programs.
    The university has multiple departments including Computer Science, Software Engineering, and Information Technology.
    Admission process starts in July every year. Students need to pass the entry test to get admission.
    The fee structure varies by program. BS CS program costs approximately 100,000 PKR per semester.
    Scholarships are available for merit-based and need-based students.
    """
    
    print("Sample text:")
    print(sample_text[:200] + "...\n")
    
    # Clean and chunk
    clean = processor.clean_text(sample_text)
    chunks = processor.chunk_text(clean)
    
    print(f"✅ Cleaned text length: {len(clean)} characters")
    print(f"✅ Number of chunks: {len(chunks)}")
    print(f"\nFirst chunk:\n{chunks[0][:150]}...\n")
    
    return True

def test_vector_store():
    """Test vector store"""
    print("\n" + "="*60)
    print("TESTING VECTOR STORE")
    print("="*60 + "\n")
    
    print("Initializing vector store (this may take a moment)...")
    store = VectorStore(store_path="test_vector_store")
    
    # Sample documents
    documents = [
        "PMAS Arid Agriculture University is located in Rawalpindi, Pakistan.",
        "The university offers BS CS, BS SE, and BS IT programs.",
        "Admission process requires passing an entry test with minimum 50% marks.",
        "Fee for BS CS is approximately 100,000 PKR per semester.",
        "Scholarships are available for students with financial need or high merit.",
        "The Computer Science department has excellent faculty members.",
        "Students must complete 136 credit hours to graduate from BS CS.",
        "Final year project is mandatory for all students.",
    ]
    
    metadata = [
        {"source": "university_info", "category": "general"},
        {"source": "programs", "category": "academics"},
        {"source": "admissions", "category": "admissions"},
        {"source": "fees", "category": "finance"},
        {"source": "scholarships", "category": "finance"},
        {"source": "faculty", "category": "academics"},
        {"source": "requirements", "category": "academics"},
        {"source": "requirements", "category": "academics"},
    ]
    
    print(f"Adding {len(documents)} documents to vector store...")
    store.add_documents(documents, metadata)
    
    # Test search
    queries = [
        "How much is the fee for computer science?",
        "What are the admission requirements?",
        "Tell me about scholarships"
    ]
    
    print("\n" + "-"*60)
    print("TESTING SEARCH")
    print("-"*60 + "\n")
    
    for query in queries:
        print(f"\n🔍 Query: '{query}'")
        results = store.search(query, k=3)
        
        print(f"Found {len(results)} results:\n")
        for i, (doc, distance, meta) in enumerate(results, 1):
            print(f"{i}. [Distance: {distance:.4f}] {doc[:80]}...")
            print(f"   Metadata: {meta}\n")
    
    # Save index
    print("\n" + "-"*60)
    store.save_index()
    
    # Get stats
    stats = store.get_stats()
    print(f"\n📊 Vector Store Stats:")
    print(f"   Total documents: {stats['total_documents']}")
    print(f"   Index size: {stats['index_size']}")
    print(f"   Dimension: {stats['dimension']}")
    
    return True

def main():
    """Run all tests"""
    print("\n" + "🚀"*30)
    print("RAG SYSTEM TEST")
    print("🚀"*30)
    
    try:
        # Test 1: Document Processor
        if test_document_processor():
            print("✅ Document Processor test PASSED\n")
        
        # Test 2: Vector Store
        if test_vector_store():
            print("✅ Vector Store test PASSED\n")
        
        print("\n" + "="*60)
        print("🎉 ALL TESTS PASSED!")
        print("="*60 + "\n")
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()