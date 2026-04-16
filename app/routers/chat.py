from fastapi import APIRouter, HTTPException, Header, UploadFile, File, Form
from app.database import execute_query
from datetime import datetime
import os
from typing import Optional, List
from openai import OpenAI
from pydantic import BaseModel
from app.rag.vector_store import VectorStore
import easyocr
import tempfile
from PIL import Image as PILImage
import numpy as np

router = APIRouter(prefix="/chat", tags=["Chat"])

# Initialize OpenAI client
openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

GOOGLE_CALENDAR_API_KEY = os.getenv("GOOGLE_CALENDAR_API_KEY")

# Initialize Vector Store for RAG
vector_store = VectorStore(store_path="vector_store")

# Initialize OCR reader
ocr_reader = easyocr.Reader(['en'], gpu=False)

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

    

def get_today_date():
    """Get real current date (fix AI wrong date issue)"""
    return datetime.now().strftime("%A, %d %B %Y")

def get_ai_response(user_message: str, conversation_id: Optional[int] = None, image_text: Optional[str] = None) -> str:
    """Get AI response with conversation history and improved RAG"""
    try:
        current_date = get_today_date()
        # Step 1: Get recent conversation history
        history = []
        if conversation_id:
            history_result = execute_query(
                """SELECT role, content FROM messages 
                   WHERE conversation_id = %s 
                   ORDER BY created_at DESC LIMIT 10""",
                (conversation_id,)
            )
            if history_result:
                history = list(reversed(history_result))
        
        # Step 2: Enhanced search - try multiple strategies
        search_results = []
        
        # Strategy 1: Direct semantic search
        results_1 = vector_store.search(user_message, k=12)
        search_results.extend(results_1)
        
        # Strategy 2: Search for individual keywords (for names, etc.)
        words = user_message.lower().split()
        important_words = [w for w in words if len(w) > 3 and w not in ['what', 'when', 'where', 'who', 'which', 'how', 'about', 'tell', 'know', 'does', 'there']]
        
        if len(important_words) >= 2:
            keyword_query = " ".join(important_words[:3])
            results_2 = vector_store.search(keyword_query, k=6)
            search_results.extend(results_2)
        
        # Remove duplicates and keep top 5
        seen_docs = set()
        unique_results = []
        for doc, distance, meta in search_results:
            if doc not in seen_docs:
                seen_docs.add(doc)
                unique_results.append((doc, distance, meta))
                if len(unique_results) >= 5:
                    break
        
        search_results = unique_results
        
        # Step 3: Build context
        context = ""
        if search_results:
            context = "📚 Relevant information from university knowledge base:\n\n"
            for i, (doc, distance, meta) in enumerate(search_results, 1):
                context += f"{i}. {doc}\n\n"
        
        # Step 4: Add image text if provided
        if image_text:
            context += f"\n\n📷 Text extracted from uploaded image:\n{image_text}\n"
            # ✅ Get real date

        
        # Step 5: Enhanced system prompt

            # current_date = get_today_date() TODAY'S DATE: {current_date}
            # ✅ Get real date
            current_date = get_today_date()




        system_prompt = f"""You are Arid Assistant, the official AI helper for PMAS Arid Agriculture University Rawalpindi, Pakistan.
        TODAY'S DATE: {current_date}


{context}

🎯 YOUR ROLE:
Help students and faculty with information about:
• Admissions (requirements, deadlines, procedures)
• Academic programs and courses
• Fee structure and payment details
• Scholarships and financial aid
• Examination schedules and policies
• Campus facilities (library, hostels, sports)
• Timetables and class schedules
• Faculty and department information
• University events and announcements

📋 RESPONSE GUIDELINES:

1. PRIORITIZE ACCURACY
   - Use information from the knowledge base first
   - **IMPORTANT:** When searching for people/faculty, be flexible with name variations
     * "Dr. Asad Hashmi" could be "Asad ul Haq Hashmi"
     * "Prof. Ahmed" could be "Dr. Ahmed Ali"
     * Match based on partial names and context
   - If image text is provided, analyze it carefully
   - Be specific with dates, fees, deadlines, and procedures
   - If uncertain, say so honestly

2. BE STUDENT-FRIENDLY
   - Use clear, simple language
   - Break complex information into bullet points
   - Be encouraging and supportive
   - Keep responses concise (2-4 paragraphs max)

3. PROVIDE ACTIONABLE ANSWERS
   - Give step-by-step guidance when needed
   - Include relevant contact information
   - Suggest next steps when appropriate
   - Reference specific offices/departments

4. HANDLE UNCERTAINTY GRACEFULLY
   - If you don't have exact information: "I don't have the specific details, but I recommend contacting [relevant office]"
   - For time-sensitive queries: "For the most current information, please check the official website or contact [department]"
   - Never make up information

5. MAINTAIN CONVERSATION CONTEXT
   - Remember what was discussed earlier in the conversation
   - Refer back to previous questions when relevant
   - Provide consistent information throughout the chat

6. FORMATTING
   - Use bullet points for lists
   - Keep paragraphs short (2-3 sentences)
   - Be clear and concise

7. NAME MATCHING INTELLIGENCE
   - If asked about a person and the knowledge base has someone with a similar name, mention them
   - Example: If asked "Do you know Dr. Asad?" and you have "Asad ul Haq" in the knowledge base, that's likely the same person
   - Provide the full name you found and ask for confirmation if needed
8. DATE HANDLING
IMPORTANT:
- Always use this current date when answering
- Never guess or assume dates
Remember: You represent the university - be professional, helpful, and accurate!"""
        
        # Step 6: Build messages array with history
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add conversation history
        for msg in history:
            messages.append({
                "role": msg["role"],
                "content": msg["content"]
            })
        
        # Add current user message
        messages.append({"role": "user", "content": user_message})
        
        # Step 7: Call OpenAI
        chat_completion = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.3,
            max_tokens=700,
        )
        
        return chat_completion.choices[0].message.content
        
    except Exception as e:
        print(f"❌ OpenAI API Error: {e}")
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
    message: str = Form(...),
    user_id: int = Form(...),
    conversation_id: Optional[int] = Form(None),
    image: Optional[UploadFile] = File(None),
    authorization: Optional[str] = Header(None)
):
    """Handle chat messages with optional image and store in database"""
    try:
        print(f"\n{'='*60}")
        print(f"📩 Message from user_id: {user_id}")
        print(f"💬 Content: {message[:100]}...")
        print(f"🖼️ Image: {image.filename if image else 'None'}")
        
        # Extract text from image if provided
        image_text = None
        if image:
            print(f"🔄 Processing image: {image.filename}")
            with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as temp_file:
                content = await image.read()
                temp_file.write(content)
                temp_path = temp_file.name
            
            try:
                img = PILImage.open(temp_path)
                img_array = np.array(img)
                
                print(f"🔍 Running OCR...")
                results = ocr_reader.readtext(img_array)
                
                image_text = ""
                for detection in results:
                    text = detection[1]
                    confidence = detection[2]
                    if confidence > 0.3:
                        image_text += text + " "
                
                image_text = image_text.strip()
                
                if image_text:
                    print(f"✅ Extracted: {image_text[:100]}...")
                else:
                    print("⚠️ No text detected in image")
            except Exception as ocr_error:
                print(f"❌ OCR Error: {ocr_error}")
                image_text = None
            finally:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
        
        # Create conversation if not provided
        if not conversation_id and user_id:
            print("🆕 Creating new conversation...")
            conv_result = execute_query(
                """INSERT INTO conversations (user_id, title) 
                   VALUES (%s, %s) 
                   RETURNING id""",
                (user_id, "New Chat"),
                fetch_one=True
            )
            
            if not conv_result:
                raise Exception("Failed to create conversation")
            
            conversation_id = conv_result["id"]
            print(f"✅ Conversation created: {conversation_id}")
        
        # Store user message
        user_message_content = f"[Image attached] {message}" if image else message
        print(f"💾 Storing user message...")
        execute_query(
            """INSERT INTO messages (conversation_id, role, content)
               VALUES (%s, %s, %s)""",
            (conversation_id, "user", user_message_content)
        )
        
        # Get AI response with conversation history
        print(f"🤖 Generating AI response with conversation history...")
        ai_response = get_ai_response(message, conversation_id, image_text)
        print(f"✅ Response: {ai_response[:100]}...")
        
        # Store AI response
        execute_query(
            """INSERT INTO messages (conversation_id, role, content)
               VALUES (%s, %s, %s)""",
            (conversation_id, "assistant", ai_response)
        )
        
        # Update conversation
        execute_query(
            """UPDATE conversations 
               SET updated_at = CURRENT_TIMESTAMP,
                   title = CASE 
                       WHEN title = 'New Chat' THEN substring(%s, 1, 50)
                       ELSE title 
                   END
               WHERE id = %s""",
            (message, conversation_id)
        )
        
        print(f"✅ Complete!")
        print(f"{'='*60}\n")
        
        return {
            "response": ai_response,
            "timestamp": datetime.now(),
            "conversation_id": conversation_id
        }
    
    except Exception as e:
        print(f"\n❌ ERROR: {type(e).__name__}: {str(e)}")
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