import psycopg2
from urllib.parse import unquote
from config import Config

def parse_uri(uri):
    if uri.startswith('postgres://'):
        uri = uri.replace('postgres://', 'postgresql://', 1)
    if not uri.startswith('postgresql://'):
        raise ValueError('Unsupported DB URI for migration: ' + uri)
    parts = uri.replace('postgresql://', '').split('@')
    creds = parts[0].split(':')
    host_db = parts[1].split('/')
    host_port = host_db[0].split(':')
    host = host_port[0]
    port = host_port[1] if len(host_port) > 1 else '5432'
    dbname = host_db[1]
    return {
        'dbname': dbname,
        'user': unquote(creds[0]),
        'password': unquote(creds[1]) if len(creds) > 1 else '',
        'host': host,
        'port': port
    }

def migrate():
    params = parse_uri(Config.SQLALCHEMY_DATABASE_URI)
    conn = psycopg2.connect(**params)
    conn.autocommit = True
    cur = conn.cursor()

    # Create feedback table if not exists
    cur.execute("""
        CREATE TABLE IF NOT EXISTS feedback (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id),
            rating INTEGER NOT NULL,
            message TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            admin_reply TEXT,
            replied_by INTEGER REFERENCES users(id),
            replied_at TIMESTAMP
        );
    """)

    # Create help_requests table if not exists
    cur.execute("""
        CREATE TABLE IF NOT EXISTS help_requests (
            id SERIAL PRIMARY KEY,
            user_id INTEGER NOT NULL REFERENCES users(id),
            message TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status VARCHAR(20) DEFAULT 'open',
            admin_reply TEXT,
            replied_by INTEGER REFERENCES users(id),
            replied_at TIMESTAMP
        );
    """)

    # Ensure columns exist on help_requests
    def ensure_column(table, column, coltype):
        cur.execute("""
            SELECT column_name FROM information_schema.columns 
            WHERE table_name=%s AND column_name=%s
        """, (table, column))
        if cur.fetchone() is None:
            cur.execute(f"ALTER TABLE {table} ADD COLUMN {column} {coltype}")

    ensure_column('help_requests', 'status', "VARCHAR(20) DEFAULT 'open'")
    ensure_column('help_requests', 'admin_reply', 'TEXT')
    ensure_column('help_requests', 'replied_by', 'INTEGER')
    ensure_column('help_requests', 'replied_at', 'TIMESTAMP')

    cur.close()
    conn.close()

if __name__ == '__main__':
    migrate()