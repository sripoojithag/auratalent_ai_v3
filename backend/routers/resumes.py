import uuid
from typing import List
from fastapi import APIRouter, UploadFile, File, HTTPException
import psycopg
from pgvector.psycopg import register_vector
from backend.config import settings
from backend.services.resume_pipeline import process_resume_pdf
from backend.schemas import ResumeUploadResponse, CandidateListResponse, CandidateListItem

router = APIRouter(prefix="/api", tags=["Resumes & Candidates"])

SUPPORTED_EXTENSIONS = (".pdf", ".docx", ".txt", ".md", ".png", ".jpg", ".jpeg")


@router.post("/resumes/upload", response_model=ResumeUploadResponse)
async def upload_resumes(resumes: List[UploadFile] = File(...)):
    if not resumes:
        raise HTTPException(status_code=400, detail="No resume files uploaded.")

    results = []
    errors = []

    for file in resumes:
        try:
            fn_lower = file.filename.lower()
            if not any(fn_lower.endswith(ext) for ext in SUPPORTED_EXTENSIONS):
                errors.append({
                    "filename": file.filename,
                    "error": f"Unsupported format. Allowed formats: {', '.join(SUPPORTED_EXTENSIONS)}"
                })
                continue

            content = await file.read()
            print(f"FastAPI processing real resume upload: {file.filename} ({len(content)} bytes)")
            result = process_resume_pdf(content, file.filename)
            results.append(result)
        except Exception as e:
            print(f"Error processing {file.filename}: {e}")
            errors.append({"filename": file.filename, "error": str(e)})

    return ResumeUploadResponse(
        success=len(results) > 0,
        processedCount=len(results),
        failedCount=len(errors),
        results=results,
        errors=errors,
    )


@router.get("/candidates", response_model=CandidateListResponse)
def get_candidates():
    try:
        with psycopg.connect(settings.conn_info) as conn:
            register_vector(conn)
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT 
                        c.id::text, c.full_name, c.email, c.phone, c.location, c.headline, c.summary, 
                        c.total_experience_years::text, c.created_at::text,
                        r.id::text as resume_id, r.filename, r.file_size_bytes, r.processing_status,
                        COUNT(DISTINCT rc.id)::int as chunk_count,
                        ARRAY_AGG(DISTINCT s.name) FILTER (WHERE s.name IS NOT NULL) as skills
                    FROM candidates c
                    LEFT JOIN resumes r ON r.candidate_id = c.id
                    LEFT JOIN resume_chunks rc ON rc.candidate_id = c.id
                    LEFT JOIN candidate_skills cs ON cs.candidate_id = c.id
                    LEFT JOIN skills s ON s.id = cs.skill_id
                    GROUP BY c.id, r.id
                    ORDER BY c.created_at DESC
                    LIMIT 100;
                    """
                )
                rows = cur.fetchall()
                candidates_list = []
                for row in rows:
                    candidates_list.append(
                        CandidateListItem(
                            id=row[0],
                            full_name=row[1],
                            email=row[2],
                            phone=row[3],
                            location=row[4],
                            headline=row[5],
                            summary=row[6],
                            total_experience_years=row[7],
                            created_at=row[8],
                            resume_id=row[9],
                            filename=row[10],
                            file_size_bytes=row[11],
                            processing_status=row[12],
                            chunk_count=row[13] or 0,
                            skills=row[14] if row[14] else [],
                        )
                    )

                return CandidateListResponse(
                    success=True,
                    candidates=candidates_list,
                )
    except Exception as e:
        print(f"Error fetching candidates: {e}")
        return CandidateListResponse(success=False, candidates=[])


@router.post("/candidates/seed-demo")
def seed_demo_candidates():
    """
    Seeds a rich benchmark candidate pool with diverse skillsets:
    Senior ML Engineers, Frontend Architects, Backend Tech Leads, and Data Engineers.
    Enables immediate testing of hybrid search, cross-encoder reranking, and explainability.
    """
    demo_profiles = [
        {
            "name": "Alex Chen",
            "headline": "Lead ML Infrastructure & Distributed Systems Engineer",
            "experience_years": 7.5,
            "email": "alex.chen.ml@example.com",
            "location": "San Francisco, CA",
            "summary": "Specialist in large-scale model serving, Ray distributed compute, PyTorch optimization, and vector database architectures (pgvector, Milvus). Architected low-latency inference platforms handling 50k QPS.",
            "skills": ["Python", "PyTorch", "Kubernetes", "Ray", "Docker", "vLLM", "TensorRT", "FastAPI", "PostgreSQL", "pgvector", "MLflow"],
            "experiences": [
                {"title": "Staff ML Platform Engineer", "company": "VectorScale AI", "desc": "Led design and rollout of distributed RAG retrieval engine with pgvector and Milvus. Reduced inference latency by 42% using TensorRT and vLLM on Kubernetes and Ray clusters."},
                {"title": "Senior Backend Engineer", "company": "CloudData Corp", "desc": "Designed scalable data pipelines in Python and Go. Deployed multi-tenant Docker microservices on AWS and GCP."}
            ]
        },
        {
            "name": "Samantha Wright",
            "headline": "Senior Full-Stack & UI Systems Architect",
            "experience_years": 6.0,
            "email": "samantha.wright@example.com",
            "location": "Seattle, WA",
            "summary": "Deep expertise in modern React 19, TypeScript, Vite tooling, Tailwind CSS, and resilient state management. Strong track record of architecting interactive data-dense dashboards and accessibility-first design systems.",
            "skills": ["React", "TypeScript", "JavaScript", "Tailwind CSS", "Vite", "Node.js", "Zustand", "Redux", "GraphQL", "Docker"],
            "experiences": [
                {"title": "Principal Frontend Architect", "company": "Apex Visuals", "desc": "Standardized enterprise React/TypeScript component design system across 12 product squads. Cut bundle sizes by 35% with Vite code-splitting."},
                {"title": "Senior Frontend Developer", "company": "Nexus Web", "desc": "Built real-time streaming analytics UI with WebSockets and Tailwind CSS."}
            ]
        },
        {
            "name": "Marcus Johnson",
            "headline": "Staff Distributed Backend & Cloud Lead",
            "experience_years": 8.0,
            "email": "marcus.j.dev@example.com",
            "location": "Austin, TX",
            "summary": "Expert in high-throughput backend services, FastAPI, Asyncio, PostgreSQL query optimization, Redis caching, and zero-downtime Kubernetes deployments.",
            "skills": ["Python", "FastAPI", "PostgreSQL", "Redis", "Docker", "Kubernetes", "AWS", "CI/CD", "Elasticsearch", "SQL"],
            "experiences": [
                {"title": "Backend Engineering Lead", "company": "HyperLink Tech", "desc": "Scaled core Python FastAPI microservices from 2,000 to 80,000 requests per minute with Redis cluster and PostgreSQL indexing."},
                {"title": "Senior Systems Engineer", "company": "DataStream Solutions", "desc": "Engineered automated CI/CD deployment pipelines on AWS EKS with Prometheus monitoring."}
            ]
        },
        {
            "name": "Dr. Elena Rostova",
            "headline": "Senior NLP Research Scientist & LLM Engineer",
            "experience_years": 5.5,
            "email": "elena.rostova.phd@example.com",
            "location": "Boston, MA",
            "summary": "PhD in Computer Science specializing in Information Retrieval, Cross-Encoder reranking, embedding distillation, and semantic evaluation (MRR, NDCG).",
            "skills": ["Python", "PyTorch", "Transformers", "Sentence-Transformers", "Kubernetes", "Docker", "pgvector", "RAG", "vLLM"],
            "experiences": [
                {"title": "Senior NLP Scientist", "company": "CognitiveSearch Inc", "desc": "Trained domain-specific Cross-Encoder rerankers and bi-encoder embedding models for enterprise search. Boosted NDCG@10 by 18% over BM25 baseline."},
                {"title": "Machine Learning Researcher", "company": "MIT AI Lab", "desc": "Published research on dense retrieval efficiency and reciprocal rank fusion."}
            ]
        },
        {
            "name": "Jordan Rivera",
            "headline": "DevOps & MLOps Infrastructure Specialist",
            "experience_years": 4.5,
            "email": "jordan.rivera@example.com",
            "location": "Chicago, IL",
            "summary": "Hands-on MLOps engineer bridging data science and production reliability. Proficient in Kubeflow, MLflow, Ray, Docker, Terraform, and Kubernetes on GCP/AWS.",
            "skills": ["Kubernetes", "Docker", "Python", "MLflow", "Kubeflow", "GCP", "AWS", "CI/CD", "Ray", "Linux"],
            "experiences": [
                {"title": "MLOps Engineer", "company": "OmniAutomate", "desc": "Automated model training and continuous evaluation pipelines using Kubeflow and MLflow. Containerized 30+ microservices on Kubernetes."},
                {"title": "Cloud Infrastructure Engineer", "company": "Apex Cloud", "desc": "Implemented infrastructure-as-code with Terraform and managed multi-region AWS environments."}
            ]
        }
    ]

    seeded_count = 0
    try:
        with psycopg.connect(settings.conn_info) as conn:
            conn.autocommit = True
            register_vector(conn)
            with conn.cursor() as cur:
                for p in demo_profiles:
                    cand_id = str(uuid.uuid4())
                    cur.execute(
                        """
                        INSERT INTO candidates (id, full_name, email, headline, summary, total_experience_years, location, created_at)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())
                        ON CONFLICT (id) DO NOTHING;
                        """,
                        (cand_id, p["name"], p["email"], p["headline"], p["summary"], p["experience_years"], p["location"])
                    )

                    # Resume record
                    resume_id = str(uuid.uuid4())
                    cur.execute(
                        """
                        INSERT INTO resumes (id, candidate_id, filename, file_size_bytes, raw_text, processing_status, created_at)
                        VALUES (%s, %s, %s, 15000, %s, 'completed', NOW())
                        ON CONFLICT (id) DO NOTHING;
                        """,
                        (resume_id, cand_id, f"{p['name'].replace(' ', '_').lower()}_resume.pdf", p["summary"])
                    )

                    # Skills
                    for sk in p["skills"]:
                        skill_id = str(uuid.uuid4())
                        cur.execute(
                            """
                            INSERT INTO skills (id, name, category)
                            VALUES (%s, %s, 'technical')
                            ON CONFLICT (name) DO UPDATE SET name = EXCLUDED.name
                            RETURNING id;
                            """,
                            (skill_id, sk)
                        )
                        ret_id = cur.fetchone()[0]
                        cur.execute(
                            """
                            INSERT INTO candidate_skills (candidate_id, skill_id)
                            VALUES (%s, %s)
                            ON CONFLICT DO NOTHING;
                            """,
                            (cand_id, ret_id)
                        )

                    # Experiences
                    for exp in p["experiences"]:
                        cur.execute(
                            """
                            INSERT INTO experiences (id, candidate_id, title, company, description)
                            VALUES (%s, %s, %s, %s, %s);
                            """,
                            (str(uuid.uuid4()), cand_id, exp["title"], exp["company"], exp["desc"])
                        )

                    # Sample 768-d vector chunks
                    chunk_text = f"{p['headline']}. {p['summary']} Core competencies: {', '.join(p['skills'])}."
                    # Deterministic pseudo-embedding for testing retrieval when external API is offline
                    import hashlib
                    h = hashlib.sha256(chunk_text.encode()).digest()
                    vector_vals = [((h[i % len(h)] / 255.0) - 0.5) for i in range(768)]
                    # Normalize
                    norm = sum(x * x for x in vector_vals) ** 0.5
                    if norm > 0:
                        vector_vals = [x / norm for x in vector_vals]

                    cur.execute(
                        """
                        INSERT INTO resume_chunks (id, resume_id, candidate_id, chunk_index, section_name, page_number, content, embedding)
                        VALUES (%s, %s, %s, 0, 'Profile & Experience', 1, %s, %s);
                        """,
                        (str(uuid.uuid4()), resume_id, cand_id, chunk_text, vector_vals)
                    )
                    seeded_count += 1

        return {
            "success": True,
            "message": f"Successfully seeded {seeded_count} realistic candidate profiles into PostgreSQL with 768-d embeddings.",
            "seededCount": seeded_count,
        }
    except Exception as e:
        print(f"Error seeding demo candidates: {e}")
        raise HTTPException(status_code=500, detail=f"Database seeding error: {str(e)}")
