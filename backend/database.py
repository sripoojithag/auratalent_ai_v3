import time
from typing import Optional, List, Dict, Any
import psycopg
from pgvector.psycopg import register_vector
from backend.config import settings

_pool = None


def get_connection_pool():
    """
    Returns a singleton connection pool if psycopg_pool is available,
    otherwise returns None.
    """
    global _pool
    if _pool is not None:
        return _pool

    try:
        from psycopg_pool import ConnectionPool
        _pool = ConnectionPool(
            conninfo=settings.conn_info,
            min_size=1,
            max_size=10,
            timeout=10,
            kwargs={"autocommit": True},
        )
        return _pool
    except Exception as e:
        # Fallback to direct connections if pool isn't available
        return None


def get_db_connection():
    """
    Creates and yields a psycopg3 database connection with pgvector registered.
    Ensures safe resource cleanup and transactional semantics.
    """
    pool = get_connection_pool()
    if pool:
        with pool.connection() as conn:
            register_vector(conn)
            yield conn
    else:
        conn = psycopg.connect(settings.conn_info)
        register_vector(conn)
        try:
            yield conn
        finally:
            conn.close()


def execute_query(query: str, params: tuple = None) -> List[Dict[str, Any]]:
    """
    Helper to execute a single query safely and return rows as dictionaries.
    """
    try:
        with psycopg.connect(settings.conn_info) as conn:
            register_vector(conn)
            with conn.cursor() as cur:
                cur.execute(query, params)
                if cur.description:
                    columns = [desc[0] for desc in cur.description]
                    return [dict(zip(columns, row)) for row in cur.fetchall()]
                return []
    except Exception as e:
        print(f"[DB execute_query error] {e}")
        return []


def init_db() -> Dict[str, Any]:
    """
    Idempotent schema initialization:
    - Enables pgvector extension
    - Creates candidates, resumes, resume_chunks, skills, candidate_skills, experiences, educations tables
    - Creates HNSW vector index and full-text search indexes
    - Creates workflow_runs and copilot_sessions tables for multi-agent persistence
    """
    result = {"success": False, "messages": []}
    try:
        with psycopg.connect(settings.conn_info) as conn:
            conn.autocommit = True
            with conn.cursor() as cur:
                # 1. Enable pgvector
                try:
                    cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
                    result["messages"].append("pgvector extension ensured.")
                except Exception as ext_err:
                    result["messages"].append(f"pgvector extension note: {ext_err}")

                register_vector(conn)

                # 2. Candidates table
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS candidates (
                        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        full_name VARCHAR(255) NOT NULL,
                        email VARCHAR(255),
                        phone VARCHAR(50),
                        location VARCHAR(255),
                        headline VARCHAR(255),
                        summary TEXT,
                        total_experience_years NUMERIC(4, 1) DEFAULT 0.0,
                        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                    );
                """)

                # 3. Resumes table
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS resumes (
                        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        candidate_id UUID REFERENCES candidates(id) ON DELETE CASCADE,
                        filename VARCHAR(255) NOT NULL,
                        file_size_bytes BIGINT DEFAULT 0,
                        file_path VARCHAR(512),
                        file_hash VARCHAR(64) UNIQUE,
                        raw_text TEXT,
                        processing_status VARCHAR(50) DEFAULT 'completed',
                        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                    );
                """)

                # 4. Resume chunks table with 768-dim vector
                cur.execute(f"""
                    CREATE TABLE IF NOT EXISTS resume_chunks (
                        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        resume_id UUID REFERENCES resumes(id) ON DELETE CASCADE,
                        candidate_id UUID REFERENCES candidates(id) ON DELETE CASCADE,
                        chunk_index INT NOT NULL,
                        section_name VARCHAR(100) DEFAULT 'General',
                        page_number INT DEFAULT 1,
                        content TEXT NOT NULL,
                        embedding vector({settings.embedding_dimensions}),
                        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                    );
                """)

                # 5. Skills and candidate_skills
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS skills (
                        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        name VARCHAR(100) UNIQUE NOT NULL,
                        category VARCHAR(50) DEFAULT 'technical'
                    );
                """)

                cur.execute("""
                    CREATE TABLE IF NOT EXISTS candidate_skills (
                        candidate_id UUID REFERENCES candidates(id) ON DELETE CASCADE,
                        skill_id UUID REFERENCES skills(id) ON DELETE CASCADE,
                        PRIMARY KEY (candidate_id, skill_id)
                    );
                """)

                # 6. Experiences and Educations
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS experiences (
                        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        candidate_id UUID REFERENCES candidates(id) ON DELETE CASCADE,
                        title VARCHAR(255) NOT NULL,
                        company VARCHAR(255) NOT NULL,
                        start_date VARCHAR(50),
                        end_date VARCHAR(50),
                        description TEXT
                    );
                """)

                cur.execute("""
                    CREATE TABLE IF NOT EXISTS educations (
                        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        candidate_id UUID REFERENCES candidates(id) ON DELETE CASCADE,
                        degree VARCHAR(255),
                        institution VARCHAR(255),
                        field_of_study VARCHAR(255),
                        graduation_year VARCHAR(50)
                    );
                """)

                # 7. Workflow runs and Copilot sessions for multi-agent persistence
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS workflow_runs (
                        run_id VARCHAR(64) PRIMARY KEY,
                        job_id VARCHAR(64),
                        job_description TEXT NOT NULL,
                        status VARCHAR(50) DEFAULT 'running',
                        current_step VARCHAR(50),
                        state_json JSONB,
                        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                        updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                    );
                """)

                cur.execute("""
                    CREATE TABLE IF NOT EXISTS copilot_sessions (
                        session_id VARCHAR(64) PRIMARY KEY,
                        messages JSONB DEFAULT '[]'::jsonb,
                        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                        updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                    );
                """)

                # 8. Indexes for HNSW vector cosine search and Full-Text Search
                try:
                    cur.execute("""
                        CREATE INDEX IF NOT EXISTS resume_chunks_embedding_idx 
                        ON resume_chunks USING hnsw (embedding vector_cosine_ops);
                    """)
                    result["messages"].append("HNSW vector index ensured.")
                except Exception as hnsw_err:
                    result["messages"].append(f"HNSW index note: {hnsw_err}")

                try:
                    cur.execute("""
                        CREATE INDEX IF NOT EXISTS candidates_fts_idx 
                        ON candidates USING gin(to_tsvector('english', COALESCE(full_name, '') || ' ' || COALESCE(headline, '') || ' ' || COALESCE(summary, '')));
                    """)
                    cur.execute("""
                        CREATE INDEX IF NOT EXISTS resume_chunks_fts_idx 
                        ON resume_chunks USING gin(to_tsvector('english', COALESCE(content, '')));
                    """)
                    result["messages"].append("Full-text search GIN indexes ensured.")
                except Exception as fts_err:
                    result["messages"].append(f"FTS indexes note: {fts_err}")

                result["success"] = True
                result["messages"].append("Database schema initialized successfully.")
    except Exception as e:
        result["messages"].append(f"Database initialization error: {e}")

    return result
