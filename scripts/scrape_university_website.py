"""
Web scraper for PMAS Arid Agriculture University website
Extracts information and adds to RAG vector store
Run: python scripts/scrape_university_website.py
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
from bs4 import BeautifulSoup
from app.rag.document_processor import DocumentProcessor
from app.rag.vector_store import VectorStore
import time

class UniversityScraper:
    """Scrape PMAS Arid University website"""
    
    def __init__(self, base_url="https://www.uaar.edu.pk"):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def scrape_page(self, url):
        """Scrape a single page"""
        try:
            print(f"  📄 Scraping: {url}")
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style", "nav", "footer"]):
                script.decompose()
            
            # Get text
            text = soup.get_text(separator='\n', strip=True)
            
            # Clean up text
            lines = [line.strip() for line in text.splitlines() if line.strip()]
            clean_text = '\n'.join(lines)
            
            return clean_text
            
        except Exception as e:
            print(f"  ❌ Error scraping {url}: {e}")
            return None
    
    def scrape_multiple_pages(self, urls):
        """Scrape multiple pages"""
        results = []
        
        for url in urls:
            text = self.scrape_page(url)
            if text:
                results.append({
                    'url': url,
                    'content': text
                })
            time.sleep(1)  # Be polite - wait 1 second between requests
        
        return results

def main():
    """Main scraping function"""
    
    print("\n" + "="*60)
    print("WEB SCRAPING - PMAS ARID UNIVERSITY")
    print("="*60 + "\n")
    
    # Initialize
    scraper = UniversityScraper()
    processor = DocumentProcessor(chunk_size=500, chunk_overlap=50)
    store = VectorStore(store_path="vector_store")
    
    # Pages to scrape
    pages_to_scrape = [
        # Main pages
        {
            "url": "https://www.uaar.edu.pk/index.php",
            "category": "homepage"
        },
        {
            "url": "https://www.uaar.edu.pk/about-us.php?content_id=100",
            "category": "about"
        },
        {
            "url": "https://admissions.uaar.edu.pk/admissions/index.php",
            "category": "admissions"
        },
        {
            "url": "https://www.uaar.edu.pk/uims/index.php?dept_id=32",
            "category": "academics"
        },
        # UIIT specific
        {
            "url": "https://www.uaar.edu.pk/uiit/index.php?dept_id=31s",
            "category": "uiit"
        },

        {
            "url": "https://www.uaar.edu.pk/uiit/faculty.php?dept_id=31",
            "category": "uiit/faculty"
        },

        {
            "url": " https://www.uaar.edu.pk/uiit/programs.php?dept_id=31",
            "category": "uiit/degree"
        },

        {
            "url": "https://www.uaar.edu.pk/uiit/notice.php?dept_id=31",
            "category": "uiit/fyp"
        },

        {
            "url": " https://www.uaar.edu.pk/uiit/research.php?dept_id=31",
            "category": "uiit/research"
        },
    ]
    
    print(f"📋 Planned to scrape {len(pages_to_scrape)} pages\n")
    
    all_documents = []
    all_metadata = []
    
    # Scrape each page
    for page_info in pages_to_scrape:
        url = page_info['url']
        category = page_info['category']
        
        text = scraper.scrape_page(url)
        
        if text:
            # Clean and chunk
            clean = processor.clean_text(text)
            chunks = processor.chunk_text(clean)
            
            print(f"  ✅ Extracted {len(clean)} characters")
            print(f"  ✅ Created {len(chunks)} chunks\n")
            
            # Add chunks
            for i, chunk in enumerate(chunks):
                if len(chunk) > 100:  # Only add substantial chunks
                    all_documents.append(chunk)
                    all_metadata.append({
                        "source": "website",
                        "url": url,
                        "category": category,
                        "chunk_index": i
                    })
        
        time.sleep(2)  # Be polite
    
    # Add to vector store
    if all_documents:
        print(f"\n💾 Adding {len(all_documents)} documents to vector store...")
        store.add_documents(all_documents, all_metadata)
        
        # Save
        print("💿 Saving to disk...")
        store.save_index()
        
        # Test
        print("\n" + "="*60)
        print("TESTING SCRAPED DATA")
        print("="*60 + "\n")
        
        test_queries = [
            "Tell me about PMAS Arid University",
            "What programs does UIIT offer?",
            "How do I apply for admission?",
            "What is the fee structure?"
        ]
        
        for query in test_queries:
            print(f"🔍 Query: '{query}'")
            results = store.search(query, k=2)
            
            if results:
                print(f"   Found: {results[0][0][:100]}...")
                print(f"   From: {results[0][2].get('url', 'unknown')}\n")
        
        # Stats
        stats = store.get_stats()
        print("="*60)
        print(f"✅ COMPLETE! Total documents in store: {stats['total_documents']}")
        print("="*60 + "\n")
    else:
        print("⚠️ No data scraped!")

if __name__ == "__main__":
    main()