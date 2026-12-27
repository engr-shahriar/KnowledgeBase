"""pgvector: Postgres-এর ভেতরেই vector।
docker run -d -p 127.0.0.1:5433:5432 -e POSTGRES_PASSWORD=lab pgvector/pgvector:pg18"""
import os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import psycopg
from pgvector import Vector
from pgvector.psycopg import register_vector
from llm import embed
from m07_rag import chunks

rows = chunks(pathlib.Path(__file__).parent.parent / "data/policy")
vectors = embed([r["search"] for r in rows])
with psycopg.connect(os.getenv("PG_URL", "postgresql://postgres:lab@localhost:5433/postgres")) as db:
    db.execute("CREATE EXTENSION IF NOT EXISTS vector")
    register_vector(db)
    db.execute(f"""CREATE TABLE IF NOT EXISTS policy (
        id text PRIMARY KEY, file text, body text, embedding vector({len(vectors[0])}))""")
    db.execute("CREATE INDEX IF NOT EXISTS policy_vec ON policy USING hnsw (embedding vector_cosine_ops)")
    for r, v in zip(rows, vectors):
        db.execute("""INSERT INTO policy VALUES (%s,%s,%s,%s)
                      ON CONFLICT (id) DO UPDATE SET body = EXCLUDED.body, embedding = EXCLUDED.embedding""",
                   (r["id"], r["file"], r["text"], Vector(v)))
    q = Vector(embed(["laptop হারালে কী করব?"])[0])
    for row in db.execute("""SELECT id, round((1 - (embedding <=> %s))::numeric, 3) AS similarity
                             FROM policy ORDER BY embedding <=> %s LIMIT 2""", (q, q)):
        print(row)
