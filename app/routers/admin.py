from fastapi import APIRouter, HTTPException, Header, UploadFile, File
from app.database import execute_query
from app.rag.vector_store import VectorStore
from app.rag.document_processor import DocumentProcessor
from typing import Optional
from datetime import datetime, timedelta
import os
import shutil

router = APIRouter(prefix="/admin", tags=["Admin"])

# Initialize vector store and document processor
vector_store = VectorStore(store_path="vector_store")
doc_processor = DocumentProcessor(chunk_size=400, chunk_overlap=50)

def verify_admin(authorization: Optional[str] = Header(None)):
    """Verify if user is admin (basic check for now)"""
    if not authorization:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    # TODO: Decode JWT and check role
    # For now, we'll trust the token exists
    return True

@router.get("/stats")
async def get_admin_stats(authorization: Optional[str] = Header(None)):
    """Get dashboard statistics"""
    try:
        verify_admin(authorization)
        
        # Get total users
        users_result = execute_query(
            "SELECT COUNT(*) as count FROM users",
            fetch_one=True
        )
        total_users = users_result["count"] if users_result else 0
        
        # Get total conversations
        convos_result = execute_query(
            "SELECT COUNT(*) as count FROM conversations",
            fetch_one=True
        )
        total_conversations = convos_result["count"] if convos_result else 0
        
        # Get total messages
        messages_result = execute_query(
            "SELECT COUNT(*) as count FROM messages",
            fetch_one=True
        )
        total_messages = messages_result["count"] if messages_result else 0
        
        # Get vector store stats - FIXED
        documents_in_kb = len(vector_store.documents) if vector_store.documents else 0
        
        # Get admin count
        admin_result = execute_query(
            "SELECT COUNT(*) as count FROM users WHERE role = 'admin'",
            fetch_one=True
        )
        total_admins = admin_result["count"] if admin_result else 0
        
        return {
            "totalUsers": total_users,
            "totalConversations": total_conversations,
            "totalMessages": total_messages,
            "documentsInKB": documents_in_kb,
            "totalAdmins": total_admins
        }
    
    except Exception as e:
        print(f"Error fetching admin stats: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch stats: {str(e)}")

@router.get("/analytics")
async def get_analytics(
    authorization: Optional[str] = Header(None),
    range: str = "7d"
):
    """Get analytics data for the dashboard"""
    try:
        verify_admin(authorization)
        
        # Calculate date range
        if range == "7d":
            start_date = datetime.now() - timedelta(days=7)
            activity_days = 7
        elif range == "30d":
            start_date = datetime.now() - timedelta(days=30)
            activity_days = 30
        else:
            start_date = None
            activity_days = 365
        
        # Build date filter
        date_filter = ""
        date_params = ()
        if start_date:
            date_filter = "WHERE m.created_at >= %s"
            date_params = (start_date,)
        
        # 1. Total Queries (user messages only)
        total_queries_result = execute_query(
            f"""SELECT COUNT(*) as count 
               FROM messages m
               {date_filter}
               AND m.role = 'user'""",
            date_params if start_date else (),
            fetch_one=True
        )
        total_queries = total_queries_result["count"] if total_queries_result else 0
        
        # 2. Active Users
        active_users_result = execute_query(
            f"""SELECT COUNT(DISTINCT c.user_id) as count
               FROM conversations c
               JOIN messages m ON c.id = m.conversation_id
               {date_filter}""",
            date_params if start_date else (),
            fetch_one=True
        )
        active_users = active_users_result["count"] if active_users_result else 0
        
        # 3. Average Response Time (placeholder)
        avg_response_time = 1.2
        
        # 4. Popular Queries (top 10)
        popular_query = f"""SELECT m.content as query, COUNT(*) as count
           FROM messages m
           {date_filter}
           AND m.role = 'user'
           AND LENGTH(m.content) > 10
           GROUP BY m.content
           ORDER BY count DESC
           LIMIT 10"""
        
        popular_queries = execute_query(
            popular_query,
            date_params if start_date else ()
        )
        
        # 5. Daily Activity
        daily_activity_query = f"""SELECT 
               DATE(m.created_at) as date,
               COUNT(*) as messages,
               COUNT(DISTINCT c.user_id) as users
           FROM messages m
           JOIN conversations c ON m.conversation_id = c.id
           WHERE m.created_at >= NOW() - INTERVAL '{activity_days} days'
           GROUP BY DATE(m.created_at)
           ORDER BY date DESC
           LIMIT {activity_days}"""
        
        daily_activity = execute_query(daily_activity_query)
        
        # Format dates
        if daily_activity:
            for day in daily_activity:
                if 'date' in day and day['date']:
                    day['date'] = day['date'].strftime('%Y-%m-%d')
        
        # 6. Top Users
        top_users_query = f"""SELECT 
               u.name,
               u.email,
               COUNT(m.id) as queryCount
           FROM users u
           JOIN conversations c ON u.id = c.user_id
           JOIN messages m ON c.id = m.conversation_id
           {date_filter.replace('WHERE m.', 'WHERE m.')}
           AND m.role = 'user'
           GROUP BY u.id, u.name, u.email
           ORDER BY queryCount DESC
           LIMIT 10"""
        
        top_users = execute_query(
            top_users_query,
            date_params if start_date else ()
        )
        
        return {
            "totalQueries": total_queries,
            "activeUsers": active_users,
            "avgResponseTime": avg_response_time,
            "popularQueries": popular_queries or [],
            "dailyActivity": daily_activity or [],
            "topUsers": top_users or []
        }
        
    except Exception as e:
        print(f"Error fetching analytics: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch analytics: {str(e)}")

@router.get("/recent-users")
async def get_recent_users(authorization: Optional[str] = Header(None), limit: int = 10):
    """Get recently registered users"""
    try:
        verify_admin(authorization)
        
        users = execute_query(
            """SELECT id, name, email, role, created_at 
               FROM users 
               ORDER BY created_at DESC 
               LIMIT %s""",
            (limit,)
        )
        
        return users or []
    
    except Exception as e:
        print(f"Error fetching recent users: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch users: {str(e)}")

@router.get("/recent-conversations")
async def get_recent_conversations(authorization: Optional[str] = Header(None), limit: int = 10):
    """Get recent conversations"""
    try:
        verify_admin(authorization)
        
        conversations = execute_query(
            """SELECT c.id, c.title, c.created_at, c.updated_at, 
                      u.name as user_name, u.email as user_email,
                      (SELECT COUNT(*) FROM messages WHERE conversation_id = c.id) as message_count
               FROM conversations c
               JOIN users u ON c.user_id = u.id
               ORDER BY c.updated_at DESC 
               LIMIT %s""",
            (limit,)
        )
        
        return conversations or []
    
    except Exception as e:
        print(f"Error fetching recent conversations: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch conversations: {str(e)}")

@router.get("/popular-queries")
async def get_popular_queries(authorization: Optional[str] = Header(None), limit: int = 10):
    """Get most asked questions"""
    try:
        verify_admin(authorization)
        
        # Get user messages (queries)
        queries = execute_query(
            """SELECT content, COUNT(*) as frequency
               FROM messages 
               WHERE role = 'user'
               GROUP BY content 
               ORDER BY frequency DESC 
               LIMIT %s""",
            (limit,)
        )
        
        return queries or []
    
    except Exception as e:
        print(f"Error fetching popular queries: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch queries: {str(e)}")

@router.get("/users")
async def get_all_users(authorization: Optional[str] = Header(None)):
    """Get all users"""
    try:
        verify_admin(authorization)
        
        users = execute_query(
            "SELECT id, name, email, role, created_at FROM users ORDER BY created_at DESC"
        )
        
        return users or []
    except Exception as e:
        print(f"Error fetching users: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch users: {str(e)}")

@router.put("/users/{user_id}/role")
async def update_user_role(
    user_id: int,
    role_data: dict,
    authorization: Optional[str] = Header(None)
):
    """Update user role (make admin or remove admin)"""
    try:
        verify_admin(authorization)
        
        new_role = role_data.get("role")
        if new_role not in ["user", "admin"]:
            raise HTTPException(status_code=400, detail="Invalid role. Must be 'user' or 'admin'")
        
        execute_query(
            "UPDATE users SET role = %s WHERE id = %s",
            (new_role, user_id)
        )
        
        return {"success": True, "message": f"User role updated to {new_role}"}
    except Exception as e:
        print(f"Error updating user role: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to update role: {str(e)}")

@router.delete("/users/{user_id}")
async def delete_user(user_id: int, authorization: Optional[str] = Header(None)):
    """Delete a user"""
    try:
        verify_admin(authorization)
        
        # Check if user exists
        user = execute_query(
            "SELECT id FROM users WHERE id = %s",
            (user_id,),
            fetch_one=True
        )
        
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Delete user (conversations and messages will cascade)
        execute_query(
            "DELETE FROM users WHERE id = %s",
            (user_id,)
        )
        
        return {"success": True, "message": "User deleted successfully"}
    except Exception as e:
        print(f"Error deleting user: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to delete user: {str(e)}")

@router.post("/upload-document")
async def upload_document(
    file: UploadFile = File(...),
    authorization: Optional[str] = Header(None)
):
    """Upload and process a document"""
    try:
        verify_admin(authorization)
        
        # Validate file type
        allowed_extensions = [".pdf", ".docx", ".txt"]
        file_ext = os.path.splitext(file.filename)[1].lower()
        
        if file_ext not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file type. Allowed: {', '.join(allowed_extensions)}"
            )
        
        # Create uploads directory if not exists
        upload_dir = "app/documents/uploads"
        os.makedirs(upload_dir, exist_ok=True)
        
        # Save file
        file_path = os.path.join(upload_dir, file.filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        print(f"📁 Saved file: {file_path}")
        
        # Process document
        print(f"🔄 Processing document...")
        result = doc_processor.process_document(file_path, doc_type=file_ext[1:])
        
        # Add to vector store
        print(f"💾 Adding {result['num_chunks']} chunks to vector store...")
        documents = result['chunks']
        metadata = [
            {
                "source": "uploaded_document",
                "filename": file.filename,
                "doc_type": file_ext[1:],
                "chunk_index": i
            }
            for i in range(len(documents))
        ]
        
        vector_store.add_documents(documents, metadata)
        vector_store.save()  # FIXED: Changed from save_index() to save()
        
        print(f"✅ Document processed successfully!")
        
        return {
            "success": True,
            "message": f"Document '{file.filename}' uploaded and processed successfully",
            "chunks_added": result['num_chunks'],
            "total_documents": len(vector_store.documents)  # FIXED: Direct access instead of get_stats()
        }
        
    except HTTPException as he:
        raise he
    except Exception as e:
        print(f"❌ Upload error: {e}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@router.get("/activity-stats")
async def get_activity_stats(authorization: Optional[str] = Header(None)):
    """Get activity statistics by day"""
    try:
        verify_admin(authorization)
        
        # Messages per day (last 7 days)
        activity = execute_query(
            """SELECT DATE(created_at) as date, COUNT(*) as count
               FROM messages 
               WHERE created_at >= NOW() - INTERVAL '7 days'
               GROUP BY DATE(created_at)
               ORDER BY date DESC"""
        )
        
        return activity or []
    
    except Exception as e:
        print(f"Error fetching activity stats: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch activity: {str(e)}")