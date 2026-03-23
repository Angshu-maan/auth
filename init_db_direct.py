"""
Database initialization script
Run this to create all tables
"""

from app.database import init_db, engine
from sqlalchemy import text
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    print("=" * 60)
    print("Initializing Database - OTP Auth System")
    print("=" * 60)
    
    try:
        # Drop all tables first (clean slate)
        from app.models import Base
        Base.metadata.drop_all(bind=engine)
        print("✓ Dropped existing tables")
        
        # Initialize database
        init_db()
        print("✓ Database tables created successfully")
        
        # Verify tables
        with engine.connect() as conn:
            result = conn.execute(text("SELECT name FROM sqlite_master WHERE type='table';"))
            tables = [row[0] for row in result]
            print(f"\nCreated tables: {', '.join(tables)}")
            
            # Check required tables
            required_tables = ['users', 'devices', 'sessions']
            for table in required_tables:
                if table in tables:
                    print(f"✓ {table} table created")
                else:
                    print(f"✗ {table} table missing")
                    
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    print("\n" + "=" * 60)
    print("Database initialization complete!")
    print("=" * 60)
    return 0

if __name__ == "__main__":
    exit(main())