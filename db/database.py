import psycopg2
from psycopg2.extras import RealDictCursor
from core.config import settings

def get_db_connection():
    try:
        conn = psycopg2.connect(
            settings.DATABASE_URL,
            cursor_factory=RealDictCursor
        )
        return conn
    except Exception as error:
        print(f"Error connecting to database: {error}")
        raise error

def get_db():
    conn = get_db_connection()
    try:
        yield conn
    finally:
        conn.close()
