# Module 17: Vector Database: pgvector ও Qdrant

[⬅ পূর্ববর্তী: Ollama: নিজের কম্পিউটারে Model](16-ollama-local-models.md) | [Course home](README.md) | [পরবর্তী: Langfuse ও promptfoo: দেখা আর মাপা ➡](18-langfuse-promptfoo.md)

**Level:** Advanced · **সময়:** ২–৩ ঘণ্টা · **Hands-on:** হ্যাঁ

---

## 17.1 🍋 গল্পে বুঝি

Library-তে বই নামের অক্ষর ধরে নয়, **অর্থ ধরে** সাজানো: রান্নার বইয়ের পাশে মসলার বই, দূরে রকেটের বই। "ঝাল কিছু চাই" বললে library-র লোক ঠিক তাকের সামনে নিয়ে যায়। Vector database হলো সেই তাক, আর embedding হলো প্রতিটি বইয়ের তাকের ঠিকানা।

## 17.2 কেন (Engineering reasoning)

[Module 07](07-rag-and-document-agents.md)-এ সব vector memory-তে রেখে একে একে মিলিয়েছি। কয়েক হাজার chunk পর্যন্ত সেটাই ভালো! লাখ ছাড়ালে index দরকার।

**HNSW index** = বন্ধুর বন্ধু ধরে দ্রুত কাছাকাছি পৌঁছানো। খুব দ্রুত, কিন্তু **আনুমানিক**: মাঝে মাঝে সেরাটা বাদ পড়ে।

| | pgvector | Qdrant |
|---|---|---|
| কী | Postgres-এর extension | আলাদা database |
| ভালো | ⭐ আগে থেকেই Postgres আছে; SQL, JOIN, একই backup | বড় আকার, দ্রুত filter, hybrid built-in |
| দাম | খুব বড় হলে tuning | আরেকটা server পাহারা |

**নিয়ম:** Postgres থাকলে pgvector দিয়ে শুরু। মেপে কষ্ট পেলে তবেই Qdrant।

**নিরাপত্তা:** অধিকার যাচাই (`tenant_id`, বিভাগ) খোঁজার **query-র ভেতরে** করুন। "আগে সব আনো, পরে AI-কে বলো গোপনগুলো না দেখাতে" মানে ফাঁস।

## 17.3 Model comparison

| Embedding | কথা |
|---|---|
| OpenAI `text-embedding-3-small` | সহজ শুরু, ১৫৩৬ সংখ্যা |
| Claude, DeepSeek | এই course-এ এদের embedding ব্যবহার করি না; উত্তর লেখায় এরা, খোঁজায় অন্য model |
| Local (Ollama-র embedding model) | গোপন দলিলে |

উত্তরদাতা model বদলালে database একই থাকে। **Embedding model বদলালে সব আবার।** তাই table-এ model-এর নাম লিখে রাখুন।

## 17.4 Exact commands ও config

```bash
docker run -d --name pgv -p 127.0.0.1:5433:5432 -e POSTGRES_PASSWORD=lab pgvector/pgvector:pg18
docker run -d --name qdrant -p 127.0.0.1:6333:6333 -v qdrant_data:/qdrant/storage qdrant/qdrant
pip install "psycopg[binary]==3.3.11" "pgvector==0.5.1" "qdrant-client==1.21.0"
```

| অংশ | কারণ |
|---|---|
| `-d` | পেছনে চলুক |
| `127.0.0.1:5433:5432` | শুধু নিজের কম্পিউটার থেকে; ⭐ Qdrant-এর default-এ password নেই |
| `-v qdrant_data:...` | container মুছলেও data থাকবে |

### pgvector ([`pgvector_search.py`](labs/tools/pgvector_search.py))

```sql
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE policy (id text PRIMARY KEY, file text, body text, embedding vector(1536));
CREATE INDEX ON policy USING hnsw (embedding vector_cosine_ops);
SELECT id, 1 - (embedding <=> $1) AS similarity FROM policy ORDER BY embedding <=> $1 LIMIT 5;
```

| অংশ | কারণ |
|---|---|
| `vector(1536)` | সংখ্যার পরিমাণ, embedding model-এর সাথে হুবহু এক (practice server-এ ২৫৬) |
| `<=>` | cosine দূরত্ব; ছোট = কাছাকাছি |
| `vector_cosine_ops` | index-ও একই দূরত্বের, নইলে index কাজে লাগে না |

### Qdrant ([`qdrant_search.py`](labs/tools/qdrant_search.py))

| অংশ | কারণ |
|---|---|
| `Distance.COSINE` | একই ধারণা |
| `create_payload_index("policy", "file", ...)` | filter দ্রুত |
| `PointStruct(id=...)` | একই id আবার দিলে বদলায়, দুটো হয় না (idempotent) |
| `query_filter` | শুধু অনুমোদিত অংশে খোঁজা |

## 17.5 🧪 Lab

```bash
cd tools
python pgvector_search.py
python qdrant_search.py
```

```
0.309 laptop.md প্রতি ৪ বছর পর কর্মী নতুন laptop পান। Laptop হারালে ২৪ ঘণ্টা
```

(Practice embedding নকল, তাই নম্বর কম। আসল model-এ বেশি হবে।) দ্বিতীয়বার চালান: row বাড়েনি, একই ফল।

### 💥 ভাঙা ১: অন্য মাপের vector

`query=embed([...])[0]` বদলে `query=[0.1]*1536`:

```
Vector dimension error: expected dim: 256, got 1536
```

**সমাধান:** দলিল ও প্রশ্ন একই model-এ। ⚠️ **একই মাপের কিন্তু ভিন্ন** model হলে কোনো error-ই আসবে না, শুধু ফল আবোলতাবোল হবে।

### 💥 ভাঙা ২: Filter ভুলে যাওয়া

`query_filter` মুছে অপ্রাসঙ্গিক প্রশ্ন (`"অফিসে বিড়াল?"`) করুন: তবু ২টা ফল আসে! Vector খোঁজা কখনো "নেই" বলে না, শুধু **সবচেয়ে কাছেরটা** দেয়। **সমাধান:** filter + নিজের data-য় মেপে ঠিক করা ন্যূনতম score + Module 07-এর "জানি না" যাচাই।

## 17.6 ✅ Mini-rubric

- [ ] দুটো database-এই একই প্রশ্নে সঠিক chunk পেয়েছি।
- [ ] দুবার চালিয়েও duplicate হয়নি।
- [ ] দুটো আলাদা `tenant_id` দিয়ে প্রমাণ করেছি একজন অন্যজনের দলিল পায় না।

---

[⬅ পূর্ববর্তী: Ollama: নিজের কম্পিউটারে Model](16-ollama-local-models.md) | [Course home](README.md) | [পরবর্তী: Langfuse ও promptfoo: দেখা আর মাপা ➡](18-langfuse-promptfoo.md)
