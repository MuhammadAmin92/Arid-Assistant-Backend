from fastapi import APIRouter, HTTPException, status
from app.models import UserSignup, UserLogin, UserResponse, Token, SuccessResponse
from app.database import execute_query
from app.auth import verify_password, get_password_hash, create_access_token
from datetime import timedelta
import os

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/signup", response_model=SuccessResponse)
async def signup(user: UserSignup):
    """Register a new user"""
    try:
        # Check if user already exists
        existing_user = execute_query(
            "SELECT * FROM users WHERE email = %s",
            (user.email,),
            fetch_one=True
        )
        
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # Hash password (bcrypt with 10 rounds, matching Next.js)
        hashed_password = get_password_hash(user.password)
        
        # Insert new user with default role 'user'
        execute_query(
            "INSERT INTO users (name, email, password, role) VALUES (%s, %s, %s, %s)",
            (user.name, user.email, hashed_password, 'user')
        )
        
        return {"success": True, "message": "User registered successfully"}
    
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Signup failed: {str(e)}"
        )

@router.post("/login", response_model=dict)
async def login(user: UserLogin):
    """Login user and return JWT token with role"""
    try:
        # Find user by email (now includes role)
        db_user = execute_query(
            "SELECT id, name, email, password, role FROM users WHERE email = %s",
            (user.email,),
            fetch_one=True
        )
        
        if not db_user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        # Verify password
        if not verify_password(user.password, db_user["password"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        # Create JWT token
        access_token_expires = timedelta(minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30)))
        access_token = create_access_token(
            data={
                "sub": db_user["email"], 
                "user_id": db_user["id"],
                "role": db_user.get("role", "user")  # Include role in token
            },
            expires_delta=access_token_expires
        )
        
        return {
            "success": True,
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "id": db_user["id"],
                "name": db_user["name"],
                "email": db_user["email"],
                "role": db_user.get("role", "user")  # Return role to frontend
            }
        }
    
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Login failed: {str(e)}"
        )

@router.get("/me", response_model=UserResponse)
async def get_current_user(token: str):
    """Get current logged-in user from token"""
    from app.auth import decode_token
    
    payload = decode_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )
    
    email = payload.get("sub")
    user = execute_query(
        "SELECT id, name, email, role FROM users WHERE email = %s",
        (email,),
        fetch_one=True
    )
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return user