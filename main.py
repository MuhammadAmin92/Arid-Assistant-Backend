from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routers import auth, chat, admin, voice
import os
from dotenv import load_dotenv
from app.routers import auth, chat, admin, voice, ocr 


load_dotenv()

app = FastAPI(
    title="Arid Assistant API",
    description="Backend API for Arid Assistant - AI-powered university chatbot",
    version="1.0.0"
)

# CORS Configuration - Allow Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("FRONTEND_URL", "http://localhost:3000")],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
app.include_router(admin.router, prefix="/api")
app.include_router(voice.router, prefix="/api")  # Voice router for transcription
app.include_router(ocr.router, prefix="/api")  # Add this line


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Arid Assistant API is running",
        "version": "1.0.0",
        "status": "active"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "database": "connected"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)