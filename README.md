# Arid Assistant - AI Chatbot for PMAS Arid Agriculture University

An intelligent chatbot built with RAG (Retrieval-Augmented Generation) to help students and faculty with university-related queries.

## 👥 Team
- **Syed Jarrar Haider Sherazi** (22-ARID-725)
- **Muhammad Amin** (22-ARID-663)
- **Supervisor:** Ms. Irum Rubab

## 🚀 Features
- AI-powered chat with RAG for accurate answers
- Voice input (Whisper)
- Image OCR support
- Admin dashboard with analytics
- User management
- Document upload and processing
- Conversation history
- Multimodal support (text, voice, image)

## 🛠️ Tech Stack

### Backend
- FastAPI (Python)
- PostgreSQL
- OpenAI GPT-4o-mini
- FAISS Vector Database
- Faster-Whisper (Voice)
- EasyOCR (Image text extraction)

### Frontend
- Next.js 13+
- Tailwind CSS
- TypeScript
- React

## 📋 Prerequisites
- Python 3.9+
- Node.js 16+
- PostgreSQL 14+
- OpenAI API Key

## 🔧 Installation

### 1. Clone the repository
```bash
git clone https://github.com/YOUR_USERNAME/arid-assistant.git
cd arid-assistant
```

### 2. Backend Setup
```bash
# Create virtual environment
python -m venv arid-env

# Activate virtual environment
# Windows:
arid-env\Scripts\activate
# Mac/Linux:
source arid-env/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Database Setup
```bash
# Create PostgreSQL database
createdb arid_assistant

# Run database initialization
python scripts/init_database.py
```

### 4. Environment Variables
```bash
# Copy example env file
cp .env.example .env

# Edit .env and add your API keys
```

Required variables:
- `OPENAI_API_KEY` - Get from https://platform.openai.com
- `DATABASE_URL` - Your PostgreSQL connection string
- `SECRET_KEY` - Generate a random secret key

### 5. Build Knowledge Base
```bash
# Process documents and create vector store
python scripts/build_knowledge_base.py
```

### 6. Frontend Setup
```bash
# Navigate to frontend directory (if separate)
cd frontend

# Install dependencies
npm install

# Create .env.local
cp .env.example .env.local
```

### 7. Run the Application

**Backend:**
```bash
python main.py
# Runs on http://localhost:8000
```

**Frontend:**
```bash
npm run dev
# Runs on http://localhost:3000
```

## 📁 Project Structure
```
arid-assistant/
├── app/
│   ├── routers/          # API routes
│   ├── rag/              # RAG system
│   ├── documents/        # Document storage
│   └── database.py       # Database connection
├── scripts/              # Utility scripts
├── frontend/             # Next.js frontend (if separate)
├── requirements.txt
├── main.py
└── README.md
```

## 🎯 Usage

### For Students
1. Register/Login
2. Ask questions about university
3. Use voice input or upload images
4. View conversation history

### For Admins
1. Login with admin credentials
2. Access admin dashboard
3. Manage users and documents
4. View analytics

## 🔑 Default Admin Credentials

After running `init_database.py`:
- Email: `admin@arid.edu.pk`
- Password: `admin123`

**⚠️ Change these immediately in production!**

## 📊 API Documentation

Once running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## 🤝 Contributing

This is an FYP project. For queries, contact the team members.

## 📄 License

Educational project for PMAS Arid Agriculture University.

## 🙏 Acknowledgments

- PMAS Arid Agriculture University
- Ms. Irum Rubab (Supervisor)
- OpenAI for API access
