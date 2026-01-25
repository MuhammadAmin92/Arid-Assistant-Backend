from fastapi import APIRouter, HTTPException, Header
from app.database import execute_query
from datetime import datetime
import os
from typing import Optional, List
from groq import Groq
from pydantic import BaseModel
from app.rag.vector_store import VectorStore

router = APIRouter(prefix="/chat", tags=["Chat"])

# Initialize Groq client
groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# Initialize Vector Store for RAG
vector_store = VectorStore(store_path="vector_store")

# Pydantic models
class ChatMessage(BaseModel):
    message: str
    user_id: Optional[int] = None
    conversation_id: Optional[int] = None

class ChatResponse(BaseModel):
    response: str
    timestamp: datetime
    conversation_id: int

class ConversationCreate(BaseModel):
    user_id: int
    title: Optional[str] = "New Chat"

class ConversationResponse(BaseModel):
    id: int
    user_id: int
    title: str
    created_at: datetime
    updated_at: datetime
    last_message: Optional[str] = None

class MessageResponse(BaseModel):
    id: int
    conversation_id: int
    role: str
    content: str
    created_at: datetime

def get_ai_response(user_message: str) -> str:
    """Get AI response using RAG + Groq API"""
    try:
        # Step 1: Search relevant context from vector store
        search_results = vector_store.search(user_message, k=3)
        
        # Step 2: Build context from search results
        context = ""
        if search_results:
            context = "Relevant information from university database:\n\n"
            for i, (doc, distance, meta) in enumerate(search_results, 1):
                context += f"{i}. {doc}\n\n"
        
        # Step 3: Create enhanced system prompt with context
        system_prompt = f"""You are Arid Assistant, a helpful AI assistant for PMAS Arid Agriculture University in Rawalpindi, Pakistan.

{context}

Your role is to help students and faculty with:
- Class schedules and timetables
- Course information and teachers
- Admission information and procedures
- Examination schedules and policies
- Fee structures and payment information
- Scholarship opportunities
- Campus facilities and resources
- General university policies and regulations

Use the provided context to answer questions accurately. If the information is in the context, reference it. If not, provide general guidance and suggest contacting the relevant department.

Be friendly, professional, and concise."""
        
        # Step 4: Call Groq API with enhanced context
        chat_completion = groq_client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            model="llama-3.3-70b-versatile",
            temperature=0.7,
            max_tokens=500,
        )
        
        return chat_completion.choices[0].message.content
        
    except Exception as e:
        print(f"Groq API Error: {e}")
        return "I apologize, but I'm having trouble processing your request right now. Please try again in a moment."

@router.post("/conversations", response_model=ConversationResponse)
async def create_conversation(conv: ConversationCreate):
    """Create a new conversation"""
    try:
        result = execute_query(
            """INSERT INTO conversations (user_id, title) 
               VALUES (%s, %s) 
               RETURNING id, user_id, title, created_at, updated_at""",
            (conv.user_id, conv.title),
            fetch_one=True
        )
        return {**result, "last_message": None}
    except Exception as e:
        print(f"Error creating conversation: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create conversation: {str(e)}")

@router.get("/conversations/{user_id}", response_model=List[ConversationResponse])
async def get_user_conversations(user_id: int):
    """Get all conversations for a user"""
    try:
        conversations = execute_query(
            """SELECT c.id, c.user_id, c.title, c.created_at, c.updated_at,
                      (SELECT content FROM messages WHERE conversation_id = c.id ORDER BY created_at DESC LIMIT 1) as last_message
               FROM conversations c
               WHERE c.user_id = %s
               ORDER BY c.updated_at DESC""",
            (user_id,)
        )
        return conversations or []
    except Exception as e:
        print(f"Error fetching conversations: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch conversations: {str(e)}")

@router.get("/conversations/{conversation_id}/messages", response_model=List[MessageResponse])
async def get_conversation_messages(conversation_id: int):
    """Get all messages in a conversation"""
    try:
        messages = execute_query(
            """SELECT id, conversation_id, role, content, created_at
               FROM messages
               WHERE conversation_id = %s
               ORDER BY created_at ASC""",
            (conversation_id,)
        )
        return messages or []
    except Exception as e:
        print(f"Error fetching messages: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch messages: {str(e)}")

@router.post("/message", response_model=ChatResponse)
async def send_message(
    chat: ChatMessage,
    authorization: Optional[str] = Header(None)
):
    """Handle chat messages and store in database"""
    try:
        print(f"\n{'='*60}")
        print(f"Received message from user_id: {chat.user_id}, conversation_id: {chat.conversation_id}")
        print(f"Message: {chat.message}")
        
        # Create conversation if not provided
        if not chat.conversation_id and chat.user_id:
            print("Creating new conversation...")
            conv_result = execute_query(
                """INSERT INTO conversations (user_id, title) 
                   VALUES (%s, %s) 
                   RETURNING id""",
                (chat.user_id, "New Chat"),
                fetch_one=True
            )
            
            if not conv_result:
                print("ERROR: execute_query returned None!")
                raise Exception("Failed to create conversation - no result returned")
            
            conversation_id = conv_result["id"]
            print(f"✅ Created conversation with id: {conversation_id}")
        else:
            conversation_id = chat.conversation_id
            print(f"Using existing conversation: {conversation_id}")
        
        # Store user message
        print(f"Storing user message...")
        execute_query(
            """INSERT INTO messages (conversation_id, role, content)
               VALUES (%s, %s, %s)""",
            (conversation_id, "user", chat.message)
        )
        print(f"✅ User message stored")
        
        # Get AI response with RAG
        print(f"Getting AI response with RAG...")
        ai_response = get_ai_response(chat.message)
        print(f"✅ AI response received: {ai_response[:100]}...")
        
        # Store AI response
        print(f"Storing AI response...")
        execute_query(
            """INSERT INTO messages (conversation_id, role, content)
               VALUES (%s, %s, %s)""",
            (conversation_id, "assistant", ai_response)
        )
        print(f"✅ AI response stored")
        
        # Update conversation timestamp and title if it's the first message
        print(f"Updating conversation...")
        execute_query(
            """UPDATE conversations 
               SET updated_at = CURRENT_TIMESTAMP,
                   title = CASE 
                       WHEN title = 'New Chat' THEN substring(%s, 1, 50)
                       ELSE title 
                   END
               WHERE id = %s""",
            (chat.message, conversation_id)
        )
        print(f"✅ Conversation updated")
        
        response_data = {
            "response": ai_response,
            "timestamp": datetime.now(),
            "conversation_id": conversation_id
        }
        print(f"✅ Returning response with conversation_id: {conversation_id}")
        print(f"{'='*60}\n")
        
        return response_data
    
    except Exception as e:
        print(f"\n❌ ERROR in send_message: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Chat processing failed: {str(e)}")

@router.delete("/conversations/{conversation_id}")
async def delete_conversation(conversation_id: int):
    """Delete a conversation and all its messages"""
    try:
        execute_query(
            "DELETE FROM conversations WHERE id = %s",
            (conversation_id,)
        )
        return {"success": True, "message": "Conversation deleted"}
    except Exception as e:
        print(f"Error deleting conversation: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete conversation: {str(e)}")