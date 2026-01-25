"""
Automatically process timetable PDFs and add ALL data to vector store
Run: python scripts/process_timetable_auto.py
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.rag.document_processor import DocumentProcessor
from app.rag.vector_store import VectorStore

def process_timetable_pdfs():
    """Process timetable PDFs automatically"""
    
    print("\n" + "="*60)
    print("AUTO-PROCESSING TIMETABLE PDFs")
    print("="*60 + "\n")
    
    # Initialize
    processor = DocumentProcessor(chunk_size=400, chunk_overlap=50)
    store = VectorStore(store_path="vector_store")
    
    # Clear existing data to start fresh
    print("🗑️  Clearing old data...")
    store.clear()
    
    # Path to timetable PDFs (you need to place your PDFs here)
    pdf_folder = "app/documents/timetables"
    os.makedirs(pdf_folder, exist_ok=True)
    
    # List of timetable files
    timetable_files = [
        "Timetable Morning with TGM Spring 2026 Ver 1.1.pdf",
        "Timetable Evening Spring 2026 Ver 1.1.pdf"
    ]
    
    all_documents = []
    all_metadata = []
    
    # Process each PDF
    for filename in timetable_files:
        filepath = os.path.join(pdf_folder, filename)
        
        if not os.path.exists(filepath):
            print(f"⚠️  File not found: {filepath}")
            print(f"   Please place your timetable PDF in: {pdf_folder}")
            continue
        
        print(f"\n📄 Processing: {filename}")
        
        try:
            # Extract text from PDF
            result = processor.process_document(filepath, doc_type='pdf')
            
            print(f"   ✅ Extracted {len(result['total_text'])} characters")
            print(f"   ✅ Created {result['num_chunks']} chunks")
            
            # Determine shift from filename
            shift = "Morning" if "Morning" in filename else "Evening"
            
            # Add each chunk with metadata
            for i, chunk in enumerate(result['chunks']):
                all_documents.append(chunk)
                all_metadata.append({
                    "source": "timetable",
                    "filename": filename,
                    "shift": shift,
                    "semester": "Spring 2026",
                    "chunk_index": i
                })
        
        except Exception as e:
            print(f"   ❌ Error processing {filename}: {e}")
    
    # Add general university information
    print(f"\n📚 Adding general university information...")
    
    university_info = [
        "PMAS Arid Agriculture University is located in Rawalpindi, Pakistan. It offers programs in Computer Science, Software Engineering, and Information Technology at the University Institute of Information Technology (UIIT).",
        
        "The UIIT offers BS Computer Science (BSCS), BS Software Engineering (BSSE), and BS Information Technology (BETI) programs with both morning and evening shifts. Classes run from 8:00 AM to 1:50 PM for morning shift and 1:00 PM to 6:30 PM for evening shift.",
        
        "Admission to BSCS, BSSE, and BETI programs requires passing an entry test. The admission process usually starts in July each year. Students must have FSc Pre-Engineering or equivalent with at least 50% marks.",
        
        "The university follows a semester system with Spring and Fall semesters. Spring semester typically starts in January and Fall semester starts in August. Each semester is approximately 18 weeks long.",
        
        "For BS Computer Science, students must complete 136 credit hours over 4 years (8 semesters) to graduate. The degree includes core courses, electives, and a final year project.",
        
        "Common courses include Object Oriented Programming, Database Systems, Data Structures and Algorithms, Operating Systems, Computer Networks, Software Engineering, Web Technologies, Artificial Intelligence, Machine Learning, Compiler Construction, and Computer Architecture.",
        
        "Faculty members include Dr. Saqib Majeed (OOP), Dr. Bushra Hamid (Database Systems), Dr. Rubina (Compiler Construction), Dr. Ghulam Mustafa (Parallel Computing, NLP), Dr. Tariq Ali (OOP), Dr. Asif Nawaz (Advanced Programming), Iram Rubab (Database Systems), and many others.",
        
        "Labs are located in different buildings: Lab-101, Lab-102, Lab-203, Lab-204, Lab-205, Lab-206. Theory classes are held in classrooms: CL-101, CL-102, CL-103, CL-201, CL-202, CL-203, CL-204, LT-101, LT-102, LT-201, LT-202, and HRD-Lab.",
        
        "The university offers scholarships including merit-based scholarships for top students, need-based financial aid for students with financial difficulties, and sports scholarships. Contact the financial aid office for more information.",
        
        "Fee structure varies by program. Approximate fees are around 50,000-70,000 PKR per semester for undergraduate programs. Additional charges may apply for lab courses and exam fees.",
        
        "The campus has facilities including computer labs with modern equipment, library with digital resources, sports facilities, cafeteria, auditorium, and student lounges. WiFi is available across campus.",
        
        "For more information, contact: University Institute of Information Technology, PMAS Arid Agriculture University, Shamsabad, Murree Road, Rawalpindi. Website: www.uaar.edu.pk, Phone: +92-51-9292000"
    ]
    
    for info in university_info:
        all_documents.append(info)
        all_metadata.append({
            "source": "university_info",
            "category": "general",
            "type": "static_info"
        })
    
    # Add everything to vector store
    print(f"\n💾 Adding {len(all_documents)} documents to vector store...")
    store.add_documents(all_documents, all_metadata)
    
    # Save to disk
    print("\n💿 Saving to disk...")
    store.save_index()
    
    # Test searches
    print("\n" + "="*60)
    print("TESTING RAG SYSTEM")
    print("="*60 + "\n")
    
    test_queries = [
        "What is the schedule for BSCS-2A on Monday morning?",
        "When does Dr. Bushra Hamid teach Database Systems?",
        "Tell me about the Computer Science program",
        "What are the lab timings?",
        "How much is the fee?",
        "Tell me about admission requirements"
    ]
    
    for query in test_queries:
        print(f"\n🔍 Query: '{query}'")
        results = store.search(query, k=2)
        
        if results:
            print(f"   Top result: {results[0][0][:120]}...")
            print(f"   Source: {results[0][2].get('source', 'unknown')}")
        else:
            print("   ⚠️  No results found")
    
    # Final stats
    stats = store.get_stats()
    print("\n" + "="*60)
    print(f"✅ COMPLETE! Vector store ready with {stats['total_documents']} documents")
    print("="*60 + "\n")
    
    print("📌 Next steps:")
    print("   1. Start your backend: python main.py")
    print("   2. Ask questions about timetables!")
    print("   3. The chatbot will use this data to answer\n")

if __name__ == "__main__":
    process_timetable_pdfs()