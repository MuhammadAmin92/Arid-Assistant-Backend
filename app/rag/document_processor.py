import os
from typing import List, Dict
from pypdf import PdfReader
from docx import Document as DocxDocument
import re

class DocumentProcessor:
    """Process and chunk documents for RAG"""
    
    def __init__(self, chunk_size: int = 500, chunk_overlap: int = 50):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
    
    def extract_text_from_pdf(self, file_path: str) -> str:
        """Extract text from PDF file"""
        try:
            reader = PdfReader(file_path)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
            return text
        except Exception as e:
            print(f"Error reading PDF: {e}")
            return ""
    
    def extract_text_from_docx(self, file_path: str) -> str:
        """Extract text from DOCX file"""
        try:
            doc = DocxDocument(file_path)
            text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
            return text
        except Exception as e:
            print(f"Error reading DOCX: {e}")
            return ""
    
    def extract_text_from_txt(self, file_path: str) -> str:
        """Extract text from TXT file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            print(f"Error reading TXT: {e}")
            return ""
    
    def clean_text(self, text: str) -> str:
        """Clean extracted text"""
        # Remove multiple spaces
        text = re.sub(r'\s+', ' ', text)
        # Remove special characters but keep basic punctuation
        text = re.sub(r'[^\w\s.,;:!?()-]', '', text)
        return text.strip()
    
    def chunk_text(self, text: str) -> List[str]:
        """Split text into chunks with overlap"""
        words = text.split()
        chunks = []
        
        for i in range(0, len(words), self.chunk_size - self.chunk_overlap):
            chunk = ' '.join(words[i:i + self.chunk_size])
            if chunk:
                chunks.append(chunk)
        
        return chunks
    
    def process_document(self, file_path: str, doc_type: str = None) -> Dict:
        """Process a document and return chunks with metadata"""
        
        # Determine file type
        if doc_type is None:
            ext = os.path.splitext(file_path)[1].lower()
            doc_type = ext[1:]  # Remove the dot
        
        # Extract text based on file type
        if doc_type == 'pdf':
            text = self.extract_text_from_pdf(file_path)
        elif doc_type in ['docx', 'doc']:
            text = self.extract_text_from_docx(file_path)
        elif doc_type == 'txt':
            text = self.extract_text_from_txt(file_path)
        else:
            raise ValueError(f"Unsupported file type: {doc_type}")
        
        # Clean and chunk text
        clean = self.clean_text(text)
        chunks = self.chunk_text(clean)
        
        return {
            "filename": os.path.basename(file_path),
            "doc_type": doc_type,
            "total_text": clean,
            "chunks": chunks,
            "num_chunks": len(chunks)
        }
    
    def process_timetable(self, text: str) -> List[Dict]:
        """Process timetable and extract structured information"""
        # Extract class schedules
        lines = text.split('\n')
        schedules = []
        
        for line in lines:
            # Look for class entries with time, subject, teacher, room
            if any(keyword in line for keyword in ['BSCS', 'BSSE', 'BETI', 'MS', 'PhD']):
                schedules.append({
                    "raw_text": line,
                    "type": "timetable_entry"
                })
        
        return schedules