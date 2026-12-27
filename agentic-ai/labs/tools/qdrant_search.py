"""Qdrant: hybrid নয়, শুধু অর্থ দিয়ে খোঁজা + বিভাগ অনুযায়ী filter।  docker run -p 6333:6333 qdrant/qdrant"""
import os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from qdrant_client import QdrantClient, models
from llm import embed
from m07_rag import chunks

rows = chunks(pathlib.Path(__file__).parent.parent / "data/policy")
vectors = embed([r["search"] for r in rows])
db = QdrantClient(url=os.getenv("QDRANT_URL", "http://localhost:6333"))
if not db.collection_exists("policy"):
    db.create_collection("policy", vectors_config=models.VectorParams(
        size=len(vectors[0]), distance=models.Distance.COSINE))
    db.create_payload_index("policy", "file", models.PayloadSchemaType.KEYWORD)   # filter দ্রুত করতে
db.upsert("policy", wait=True, points=[                                           # একই id = বদলে দেয়
    models.PointStruct(id=i, vector=v, payload={"file": r["file"], "text": r["text"]})
    for i, (r, v) in enumerate(zip(rows, vectors))])
hits = db.query_points("policy", query=embed(["laptop হারালে কী করব?"])[0], limit=2,
                       query_filter=models.Filter(must=[models.FieldCondition(
                           key="file", match=models.MatchValue(value="laptop.md"))])).points
for h in hits:
    print(round(h.score, 3), h.payload["file"], h.payload["text"][:60])
