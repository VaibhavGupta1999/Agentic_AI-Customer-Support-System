"""Create the database if it doesn't exist."""
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

try:
    # Connect to default postgres database
    conn = psycopg2.connect(
        host='localhost',
        user='postgres',
        password='admin',
        database='postgres'
    )
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cur = conn.cursor()
    
    # Check if database exists
    cur.execute("SELECT 1 FROM pg_database WHERE datname = 'swadesh_ai'")
    exists = cur.fetchone()
    
    if not exists:
        cur.execute('CREATE DATABASE swadesh_ai')
        print('Database "swadesh_ai" created successfully!')
    else:
        print('Database "swadesh_ai" already exists.')
    
    conn.close()
except Exception as e:
    print(f'Error: {e}')
