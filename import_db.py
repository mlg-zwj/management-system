import os
import sys

try:
    import psycopg2
except ImportError:
    print("Please install psycopg2 to connect to PostgreSQL: pip install psycopg2-binary")
    sys.exit(1)

# Config matching backend/.env.dev defaults
DB_HOST = '127.0.0.1'
DB_PORT = 5432
DB_USER = 'postgres'
DB_PASSWORD = '123456'
DB_NAME = 'ruoyi_fastapi'

SQL_FILE_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), 
    "ruoyi-fastapi-backend", 
    "sql", 
    "full_process_test_seed.sql"
)

def import_sql():
    if not os.path.exists(SQL_FILE_PATH):
        print(f"SQL file not found at: {SQL_FILE_PATH}")
        return

    print("Reading SQL file...")
    with open(SQL_FILE_PATH, 'r', encoding='utf-8') as f:
        sql_content = f.read()

    print(f"Connecting to database {DB_NAME} at {DB_HOST}:{DB_PORT} as {DB_USER}...")
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            dbname=DB_NAME
        )
        # Using autocommit for executing the whole script which might contain drops and creates
        conn.autocommit = True
        cursor = conn.cursor()
        
        print("Executing SQL script. This might take a moment...")
        cursor.execute(sql_content)
        
        print("Successfully imported the SQL file into the database!")
        
    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        if 'cursor' in locals():
            cursor.close()
        if 'conn' in locals():
            conn.close()

if __name__ == "__main__":
    import_sql()
