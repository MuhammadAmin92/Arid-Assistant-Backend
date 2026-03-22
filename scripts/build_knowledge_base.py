"""
Rebuild entire knowledge base with OpenAI embeddings
Run: python scripts/build_knowledge_base.py
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.rag.document_processor import DocumentProcessor
from app.rag.vector_store import VectorStore

def rebuild_knowledge_base():
    """Rebuild complete knowledge base from all sources"""
    
    print("\n" + "="*60)
    print("🔄 REBUILDING KNOWLEDGE BASE WITH OPENAI EMBEDDINGS")
    print("="*60 + "\n")
    
    processor = DocumentProcessor(chunk_size=600, chunk_overlap=100)
    store = VectorStore(store_path="vector_store")
    
    # Clear existing data
    print("🗑️  Clearing old vector store...\n")
    store.clear()
    
    all_documents = []
    all_metadata = []
    
    # ========================================
    # PROCESS DOCUMENTS
    # ========================================
    
    sources = [
        "app/documents/timetables",
        "app/documents/uploads",
        "app/documents/scraped"  # Add scraped web pages
    ]
    
    total_chunks = 0
    
    for source_dir in sources:
        if not os.path.exists(source_dir):
            print(f"⚠️  Directory not found: {source_dir}\n")
            continue
        
        print(f"📂 Processing: {source_dir}")
        files = [f for f in os.listdir(source_dir) if f.endswith(('.pdf', '.docx', '.txt'))]
        
        if not files:
            print(f"   No documents found\n")
            continue
        
        for filename in files:
            filepath = os.path.join(source_dir, filename)
            
            try:
                print(f"   📄 {filename}")
                file_ext = os.path.splitext(filename)[1][1:]
                result = processor.process_document(filepath, doc_type=file_ext)
                
                chunks_count = result['num_chunks']
                total_chunks += chunks_count
                print(f"      ✅ {chunks_count} chunks created")
                
                source_type = "timetable" if "timetable" in source_dir else "uploaded_document"
                
                for i, chunk in enumerate(result['chunks']):
                    all_documents.append(chunk)
                    all_metadata.append({
                        "source": source_type,
                        "filename": filename,
                        "doc_type": file_ext,
                        "chunk_index": i
                    })
                
            except Exception as e:
                print(f"      ❌ Error: {e}")
        
        print()
    
    # ========================================
    # ADD GENERAL INFO
    # ========================================
    
    print("📚 Adding general university information...")
    general_info = [
        "PMAS Arid Agriculture University is a public sector university located in Rawalpindi, Pakistan.",
        "The University Institute of Information Technology (UIIT) offers BS programs in Computer Science, Software Engineering, and Information Technology.",
        "UIIT operates both morning shift (8:00 AM - 1:50 PM) and evening shift (1:00 PM - 6:30 PM).",
        "Admission requirements include FSc Pre-Engineering or equivalent with minimum 50% marks.",
        "The BS Computer Science program is a 4-year degree requiring 136 credit hours.",
        "Faculty members include Dr. Saqib Majeed, Dr. Bushra Hamid, Dr. Rubina, Dr. Ghulam Mustafa, and others.",
        "Campus facilities include modern computer labs, digital library, high-speed internet, and sports complex.",
        "Scholarships available include merit-based, need-based, and sports scholarships.",
        "Fee structure: BS programs cost approximately 50,000-70,000 PKR per semester.",
        "Contact: PMAS Arid Agriculture University, Rawalpindi. Website: www.uaar.edu.pk"
    ]
    
    for info in general_info:
        all_documents.append(info)
        all_metadata.append({
            "source": "general_info",
            "category": "static"
        })
    
    print(f"   ✅ Added {len(general_info)} entries\n")
    
    # ========================================
    # ADD TO VECTOR STORE (WITH OPENAI EMBEDDINGS)
    # ========================================
    
    print("="*60)
    print(f"🚀 Creating embeddings for {len(all_documents)} documents...")
    print("   (This will use OpenAI API - costs ~$0.02)")
    print("="*60 + "\n")
    
    if len(all_documents) == 0:
        print("❌ No documents to process!")
        return
    
    # Add documents (this calls OpenAI embeddings API)
    store.add_documents(all_documents, all_metadata)
    
    print("\n💾 Saving to disk...")
    store.save()
    
    # ========================================
    # TEST THE KNOWLEDGE BASE
    # ========================================
    
    print("\n" + "="*60)
    print("🧪 TESTING KNOWLEDGE BASE")
    print("="*60 + "\n")
    
    test_queries = [
        "Tell me about PMAS Arid University",
        "What programs does UIIT offer?",
        "What are the admission requirements?",
        "Tell me about scholarships"
    ]
    
    for query in test_queries:
        print(f"🔍 Query: '{query}'")
        results = store.search(query, k=2)
        
        if results:
            doc, distance, meta = results[0]
            print(f"   📄 Found: {doc[:100]}...")
            print(f"   📊 Distance: {distance:.4f}")
            print(f"   📌 Source: {meta.get('filename', 'general_info')}\n")
        else:
            print(f"   ⚠️  No results\n")
    
    # ========================================
    # FINAL STATS
    # ========================================
    
    print("="*60)
    print("✅ KNOWLEDGE BASE REBUILT SUCCESSFULLY!")
    print("="*60)
    print(f"📊 Total Documents: {len(store.documents)}")
    print(f"📊 Total Chunks: {total_chunks}")
    print(f"📊 General Info: {len(general_info)}")
    print(f"🔢 Embedding Dimensions: {store.dimension}")
    print(f"🤖 Model: text-embedding-3-small (OpenAI)")
    print("="*60 + "\n")
    
    print("✨ Your chatbot now has better embeddings!")
    print("🚀 Restart backend: python main.py\n")

if __name__ == "__main__":
    try:
        rebuild_knowledge_base()
    except KeyboardInterrupt:
        print("\n\n❌ Interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Error: {e}")
        import traceback
        traceback.print_exc()