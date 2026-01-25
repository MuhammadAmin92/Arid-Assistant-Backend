import psycopg2
from psycopg2.extras import RealDictCursor
from psycopg2.pool import SimpleConnectionPool
import os
from dotenv import load_dotenv

load_dotenv()

# Create connection pool
pool = SimpleConnectionPool(
    1, 20,
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=os.getenv("DB_PORT"),
    database=os.getenv("DB_NAME")
)

def get_db():
    """Get database connection from pool"""
    conn = pool.getconn()
    try:
        yield conn
    finally:
        pool.putconn(conn)

def execute_query(query: str, params: tuple = None, fetch_one: bool = False):
    """Execute a database query"""
    conn = pool.getconn()
    try:
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        cursor.execute(query, params)
        
        # Check if this is a SELECT or RETURNING query
        if cursor.description:  # This means there are results to fetch
            if fetch_one:
                result = cursor.fetchone()
            else:
                result = cursor.fetchall()
        else:
            result = None
        
        conn.commit()
        cursor.close()
        
        print(f"Query executed: {query[:100]}...")
        print(f"Result: {result}")
        
        return result
    except Exception as e:
        conn.rollback()
        print(f"Database error: {type(e).__name__}: {str(e)}")
        print(f"Query: {query}")
        print(f"Params: {params}")
        raise e
    finally:
        pool.putconn(conn)

# Test connection
try:
    conn = pool.getconn()
    cursor = conn.cursor()
    cursor.execute("SELECT version();")
    version = cursor.fetchone()
    print(f"✅ Connected to PostgreSQL: {version[0]}")
    cursor.close()
    pool.putconn(conn)
except Exception as e:
    print(f"❌ Database connection error: {e}")