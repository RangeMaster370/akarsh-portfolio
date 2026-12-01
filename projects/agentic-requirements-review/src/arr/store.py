"""Vector stores with one interface: exact in-memory search (NumPy) and pgvector in PostgreSQL (HNSW index).

Both return (id, cosine similarity) pairs, optionally filtered by project (a metadata filter).
"""
from __future__ import annotations

import numpy as np


class MemoryStore:
    name = "memory (exact, NumPy)"

    def __init__(self, dim: int):
        self.dim, self.ids, self.proj, self.mat = dim, [], [], np.zeros((0, dim), np.float32)

    def upsert(self, ids, projects, vectors):
        self.ids += list(ids)
        self.proj += list(projects)
        self.mat = np.vstack([self.mat, np.asarray(vectors, np.float32)])

    def search(self, vector, k=10, project=None):
        sims = self.mat @ np.asarray(vector, np.float32)
        order = np.argsort(-sims)
        out = []
        for i in order:
            if project is not None and self.proj[i] != project:
                continue
            out.append((self.ids[i], float(sims[i])))
            if len(out) == k:
                break
        return out


class PgVectorStore:
    """PostgreSQL + pgvector. Cosine distance operator <=>, HNSW index with vector_cosine_ops."""
    name = "pgvector (HNSW, cosine)"

    def __init__(self, dsn: str, dim: int, table: str = "requirement_chunks", ef_search: int = 100):
        import psycopg
        from pgvector.psycopg import register_vector
        self.dim, self.table = dim, table
        self.conn = psycopg.connect(dsn, autocommit=True)
        self.conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        register_vector(self.conn)
        self.conn.execute(f"DROP TABLE IF EXISTS {table}")
        self.conn.execute(f"CREATE TABLE {table} (id text PRIMARY KEY, project int NOT NULL, embedding vector({dim}) NOT NULL)")
        self.conn.execute(f"SET hnsw.ef_search = {int(ef_search)}")

    def upsert(self, ids, projects, vectors):
        with self.conn.cursor() as cur:
            cur.executemany(
                f"INSERT INTO {self.table} (id, project, embedding) VALUES (%s, %s, %s) "
                f"ON CONFLICT (id) DO UPDATE SET embedding = EXCLUDED.embedding, project = EXCLUDED.project",
                [(i, int(p), np.asarray(v, np.float32)) for i, p, v in zip(ids, projects, vectors)])
        self.conn.execute(f"CREATE INDEX IF NOT EXISTS {self.table}_hnsw ON {self.table} "
                          f"USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64)")
        self.conn.execute(f"CREATE INDEX IF NOT EXISTS {self.table}_project ON {self.table} (project)")

    def search(self, vector, k=10, project=None):
        v = np.asarray(vector, np.float32)
        if project is None:
            rows = self.conn.execute(
                f"SELECT id, 1 - (embedding <=> %s) FROM {self.table} ORDER BY embedding <=> %s LIMIT %s",
                (v, v, k)).fetchall()
        else:
            rows = self.conn.execute(
                f"SELECT id, 1 - (embedding <=> %s) FROM {self.table} WHERE project = %s "
                f"ORDER BY embedding <=> %s LIMIT %s", (v, int(project), v, k)).fetchall()
        return [(r[0], float(r[1])) for r in rows]

    def close(self):
        self.conn.close()


def make_store(dim: int, dsn: str | None = None):
    if dsn:
        return PgVectorStore(dsn, dim)
    return MemoryStore(dim)
