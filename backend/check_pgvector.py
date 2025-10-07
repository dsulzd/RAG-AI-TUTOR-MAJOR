"""
Check if pgvector extension is available in the database
and enable it if needed
"""

import psycopg2
from app.models.database import DB_PARAMS
import sys

def check_and_enable_pgvector():
    """Check if pgvector extension is available and enable it"""
    try:
        print("Connecting to database...")
        conn = psycopg2.connect(**DB_PARAMS)
        cursor = conn.cursor()
        
        # Check if pgvector extension exists
        print("\n1. Checking for pgvector extension...")
        cursor.execute("""
            SELECT * FROM pg_available_extensions 
            WHERE name = 'vector';
        """)
        result = cursor.fetchone()
        
        if not result:
            print("❌ pgvector extension is NOT available in this PostgreSQL instance")
            print("\nTo install pgvector, you need to:")
            print("1. Install pgvector on your PostgreSQL server")
            print("2. Or use a PostgreSQL instance with pgvector pre-installed")
            print("3. Docker option: docker run -d -p 5532:5432 ankane/pgvector")
            cursor.close()
            conn.close()
            sys.exit(1)
        
        print("✅ pgvector extension is available")
        
        # Check if pgvector extension is enabled
        print("\n2. Checking if pgvector is enabled...")
        cursor.execute("""
            SELECT * FROM pg_extension WHERE extname = 'vector';
        """)
        result = cursor.fetchone()
        
        if result:
            print("✅ pgvector extension is already enabled")
        else:
            print("⚙️  Enabling pgvector extension...")
            cursor.execute("CREATE EXTENSION IF NOT EXISTS vector;")
            conn.commit()
            print("✅ pgvector extension enabled successfully")
        
        # Verify it works
        print("\n3. Verifying pgvector functionality...")
        cursor.execute("SELECT '[1,2,3]'::vector;")
        print("✅ pgvector is working correctly")
        
        cursor.close()
        conn.close()
        
        print("\n" + "="*50)
        print("✅ Database is ready for the RAG Tutor application!")
        print("="*50)
        print("\nYou can now run:")
        print("  python migrations\\init_db.py")
        
        return True
        
    except psycopg2.Error as e:
        print(f"\n❌ Database error: {e}")
        print("\nPlease check:")
        print(f"- Database is running at {DB_PARAMS['host']}:{DB_PARAMS['port']}")
        print(f"- Database '{DB_PARAMS['dbname']}' exists")
        print(f"- User '{DB_PARAMS['user']}' has proper permissions")
        return False
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        return False

if __name__ == "__main__":
    print("="*50)
    print("pgvector Extension Checker")
    print("="*50)
    print(f"\nDatabase: {DB_PARAMS['dbname']}")
    print(f"Host: {DB_PARAMS['host']}:{DB_PARAMS['port']}")
    print(f"User: {DB_PARAMS['user']}\n")
    
    success = check_and_enable_pgvector()
    sys.exit(0 if success else 1)
