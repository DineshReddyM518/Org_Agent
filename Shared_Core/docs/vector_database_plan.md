# Vector Database Plan — Org_Agent (Future Phase)

## 1. Current State

No vector database exists yet. The foundation uses SQLite only for structured data
(agents, tasks, approvals, outputs, knowledge records). All code is Python standard
library only — no external dependencies.

## 2. Hardware Constraints

- **CPU:** Intel i3
- **RAM:** 8 GB
- **OS:** Windows 11
- **No GPU** — CPU-only embeddings
- **No paid API required** — local-first design

These constraints rule out heavy vector databases (Pinecone, Milvus, Weaviate with
Docker, etc.) and favor lightweight, CPU-friendly, embedded options.

## 3. Candidate Options

| Option | Type | Pros | Cons | Fit for i3/8GB |
|---|---|---|---|---|
| **sqlite-vec** | SQLite extension | Zero new deps if using Python sqlite3 with extension; data stays in existing `.db`; ACID; tiny footprint | Requires compiling/loading SQLite extension; fewer hosted options | ⭐⭐⭐⭐⭐ Best fit |
| **Chroma** | Embedded vector DB | Python-native, easy API, persistent storage | Additional dependency (~50MB+); more memory overhead | ⭐⭐⭐⭐ |
| **FAISS** | Library (Facebook) | Very fast CPU search, minimal deps | No built-in persistence layer (you manage index files); no metadata filtering built-in | ⭐⭐⭐ |
| **pgvector** | PostgreSQL extension | Production-grade if PostgreSQL already in use | Requires PostgreSQL server; too heavy for i3/8GB local-first | ⭐⭐ |

## 4. Recommended: sqlite-vec

**Rationale:**
- Already using SQLite (`org_agent.db`) — no new database server
- Extension loads into existing SQLite connection
- Minimal memory footprint
- Supports cosine similarity, L2 distance, dot product
- Can store embeddings alongside existing task/knowledge records
- ACID transactions with existing data

**Proposed schema addition:**

```sql
CREATE TABLE IF NOT EXISTS knowledge_embeddings (
    embedding_id TEXT PRIMARY KEY,
    knowledge_id TEXT NOT NULL REFERENCES knowledge_records(knowledge_id),
    embedding BLOB NOT NULL,           -- serialized float32 vector
    model_name TEXT NOT NULL,          -- e.g., "sentence-transformers/all-MiniLM-L6-v2"
    dimensions INTEGER NOT NULL,       -- e.g., 384
    created_at TEXT NOT NULL,
    FOREIGN KEY(knowledge_id) REFERENCES knowledge_records(knowledge_id)
);
CREATE INDEX IF NOT EXISTS idx_knowledge_embeddings_knowledge_id ON knowledge_embeddings(knowledge_id);
```

**Proposed usage in RC11 (Team Performance) or RC12 (Budget & Profitability):**
- Semantic search over knowledge records (SOPs, policies, past reports)
- Similar-task retrieval for RC01 target plans
- Duplicate detection for new role proposals

## 5. Embedding Model (CPU-Friendly)

| Model | Dimensions | Size | Quality | Speed (CPU) |
|---|---|---|---|---|
| `all-MiniLM-L6-v2` | 384 | ~80 MB | Good | Fast |
| `all-MiniLM-L12-v2` | 384 | ~120 MB | Better | Moderate |
| `bge-small-en-v1.5` | 384 | ~33 MB | Good | Fast |

**Recommendation:** `all-MiniLM-L6-v2` (sentence-transformers) — best balance of quality and speed on i3/8GB.

## 6. Implementation Roadmap

### Phase 6a — Research & Prototype
- Evaluate `sqlite-vec` Python wheel availability for Windows
- Test embedding generation with `sentence-transformers` on sample sale data
- Benchmark query latency on i3/8GB with 1K–10K vectors

### Phase 6b — Integration
- Add `knowledge_embeddings` table to schema
- Add `search_knowledge(query, top_k=5)` method to Repository
- Wire into RC11/RC12 role agents for semantic retrieval

### Phase 6c — Production
- Determine embedding refresh strategy (when source data changes)
- Add similarity threshold tuning
- Document retrieval behavior for audit

## 7. Out of Scope for This Phase

- No real-time embedding pipeline
- No LLM integration (foundation is rule-based only)
- No vector database server (embedded only)
- No GPU acceleration

## 8. Decision Gate

Vector database work begins only after:
1. RC01 and RC02 are fully operational (governance gates passed)
2. User explicitly approves adding `sentence-transformers` and `sqlite-vec` dependencies
3. Hardware test confirms acceptable latency on i3/8GB

## 9. References

- `Shared_Core/governance/knowledge_statuses.json` — knowledge record statuses
- `Shared_Core/database/schema.sql` — existing schema to extend
- `Key_Role_AI/RC01_Sales_Planning_Target_Setting/specification/RC01_SPECIFICATION.md` — RC01 references knowledge records
