#!/bin/bash
# Taixing AI Platform - Production Entrypoint
# Auto-migration + startup.
set -e
echo "=== Taixing AI Platform Production Entrypoint ==="
echo "Environment: $ENVIRONMENT"

echo "[1/3] Running PostgreSQL migrations..."
cd /app
alembic upgrade head
echo "  Done."

echo "[2/3] Running Neo4j migrations..."
python3 -c "
import os,sys
sys.path.insert(0,'.')
from neo4j import GraphDatabase
uri=os.environ.get('NEO4J_URI','bolt://localhost:7687')
user=os.environ.get('NEO4J_USER','neo4j')
pwd=os.environ.get('NEO4J_PASSWORD','')
driver=GraphDatabase.driver(uri,auth=(user,pwd))
try:
    with driver.session() as s:
        if os.path.exists('migrations/neo4j/001_neo4j_canonical.cypher'):
            with open('migrations/neo4j/001_neo4j_canonical.cypher') as f:
                for stmt in f.read().split(';'):
                    stmt=stmt.strip()
                    if stmt:
                        try: s.run(stmt)
                        except Exception as e:
                            if 'already exists' not in str(e).lower(): print(f'Warn:{e}')
            print('Neo4j constraints applied.')
        else: print('No Neo4j migration found.')
finally: driver.close()
"
echo "  Done."

echo "[3/3] Checking initial data..."
python3 -c "
import os,sys
sys.path.insert(0,'.')
os.environ['ENVIRONMENT']='production'
from app.core.db import engine
from sqlalchemy import text
with engine.connect() as c:
    r=c.execute(text('SELECT COUNT(*) FROM characters'))
    if r.scalar()==0:
        print('Importing canonical data...')
        from app.core.graph_service import import_all_datasets
        import_all_datasets()
    else: print(f'Data exists ({r.scalar()} chars). Skipping.')
"
echo "  Done."

echo "Starting uvicorn..."
exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 4 --log-level info