import io
import csv
import json
import re
import time
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field

from backend.config import settings
from backend.services.hybrid_retrieval import execute_hybrid_retrieval
from backend.services.reranker_service import (
    CrossEncoderReranker,
    get_reranker,
    rerank_candidates_with_cross_encoder,
    TOP_K_RERANK_LIMIT,
)
from backend.services.explanation_service import (
    generate_grounded_explanation,
    batch_explain_top_candidates,
    CandidateExplanation,
)

router = APIRouter(prefix="/api", tags=["Ranking & Compatibility"])

COMMON_SKILLS_LIST = [
    "python", "pytorch", "tensorflow", "kubernetes", "docker", "ray", "pinecone", "milvus", "qdrant",
    "react", "typescript", "javascript", "fastapi", "django", "flask", "postgresql", "redis", "elasticsearch",
    "mlflow", "kubeflow", "vllm", "tensorrt", "aws", "gcp", "azure", "ci/cd", "go", "rust", "c++", "java"
]


def parse_job_description(text: str) -> Dict[str, Any]:
    text_lower = text.lower()
    exp_required = 0

    m = re.search(r"(\d+)\+?\s*(?:-\s*\d+\s*)?\s*(?:years?|yrs?)\b", text_lower)
    if m:
        exp_required = int(m.group(1))

    required_skills = []
    preferred_skills = []
    pref_section = ""
    if "preferred" in text_lower:
        pref_split = text_lower.split("preferred")
        pref_section = pref_split[1]

    for skill in COMMON_SKILLS_LIST:
        pattern = rf"\b{re.escape(skill)}\b"
        if re.search(pattern, text_lower):
            if pref_section and re.search(pattern, pref_section):
                preferred_skills.append(skill)
            else:
                required_skills.append(skill)

    domain_keywords = []
    for kw in ["distributed", "rag", "retrieval", "mlops", "microservices", "latency", "throughput", "pipeline"]:
        if kw in text_lower:
            domain_keywords.append(kw)

    return {
        "experienceYearsRequired": exp_required,
        "requiredSkills": required_skills,
        "preferredSkills": preferred_skills,
        "domainKeywords": domain_keywords
    }


class RankRequest(BaseModel):
    jobDescriptionText: str
    topKRetrieval: Optional[int] = 50
    useGeminiEmbedding: Optional[bool] = True
    enableCrossEncoder: Optional[bool] = True
    enableExplanations: Optional[bool] = False
    anonymize: Optional[bool] = False  # Blind Screening DEI Mode
    weights: Optional[Dict[str, float]] = Field(
        default_factory=lambda: {"semantic": 0.5, "skills": 0.25, "career": 0.15, "behavioral": 0.10}
    )


class ExplainRequest(BaseModel):
    candidate: Dict[str, Any]
    jobDescriptionText: str
    evidenceChunks: Optional[List[Dict[str, Any]]] = None


class InterviewQuestionsRequest(BaseModel):
    candidate: Dict[str, Any]
    jobDescriptionText: str


class ExportRequest(BaseModel):
    candidates: List[Dict[str, Any]]
    format: Optional[str] = "csv"  # csv, json, markdown
    jobTitle: Optional[str] = "Talent Match Shortlist"


@router.post("/init-model")
def init_model():
    """Confirms model, embedding, and cross-encoder are initialized."""
    try:
        get_reranker().get_model()
        return {"success": True, "status": "loaded", "crossEncoderModel": "cross-encoder/ms-marco-MiniLM-L-6-v2"}
    except Exception as e:
        print(f"Error warming cross encoder in /api/init-model: {e}")
        return {"success": False, "status": "error", "error": str(e)}


@router.post("/rank")
def rank_candidates(req: RankRequest):
    """
    Dual-Stage Retrieval and Neural Reranking Pipeline:
    1. Parse hard eligibility filters (minimum required experience)
    2. Stage 1: Hybrid Retrieval (PostgreSQL FTS + pgvector dense + RRF) -> Up to 50 candidates
    3. Stage 2: Cross-Encoder Reranking -> Top 15 precision-ranked candidates
    4. Grounded Explanations (evidence validation against resume chunks)
    5. Optional Blind Screening Mode (DEI candidate anonymization)
    """
    total_start_time = time.time()
    if not req.jobDescriptionText or not req.jobDescriptionText.strip():
        raise HTTPException(status_code=400, detail="Job description text is required.")

    parsed_features = parse_job_description(req.jobDescriptionText)
    min_exp = float(parsed_features.get("experienceYearsRequired", 0))

    # Stage 1: Hybrid Retrieval
    retrieval_start = time.time()
    top_k = min(req.topKRetrieval or 50, 50)
    try:
        retrieval_output = execute_hybrid_retrieval(
            job_description_text=req.jobDescriptionText,
            min_experience_years=min_exp,
            top_k=top_k,
            use_gemini_embedding=req.useGeminiEmbedding if req.useGeminiEmbedding is not None else True,
        )
    except Exception as e:
        print(f"Error in Hybrid Retrieval: {e}")
        raise HTTPException(status_code=500, detail=f"Hybrid retrieval failed: {str(e)}")

    retrieval_latency_ms = int((time.time() - retrieval_start) * 1000)
    retrieved_candidates = retrieval_output["topCandidates"]
    telemetry = retrieval_output["telemetry"]
    telemetry["retrievalLatencyMs"] = retrieval_latency_ms

    # Stage 2: Cross-Encoder Reranking
    final_candidates = retrieved_candidates
    rerank_telemetry: Dict[str, Any] = {}
    rerank_latency_ms = 0

    if req.enableCrossEncoder and retrieved_candidates:
        rerank_start = time.time()
        try:
            final_candidates, rerank_telemetry = rerank_candidates_with_cross_encoder(
                job_description=req.jobDescriptionText,
                candidates=retrieved_candidates,
                top_k=TOP_K_RERANK_LIMIT,
            )
        except Exception as e:
            print(f"Error in Cross-Encoder Reranking: {e}")
            raise HTTPException(status_code=500, detail=f"Cross-encoder reranking failed: {str(e)}")
        rerank_latency_ms = int((time.time() - rerank_start) * 1000)
    elif len(retrieved_candidates) > TOP_K_RERANK_LIMIT:
        final_candidates = retrieved_candidates[:TOP_K_RERANK_LIMIT]

    telemetry["rerankLatencyMs"] = rerank_latency_ms

    # Optional Grounded Explanations
    explanation_latency_ms = 0
    if req.enableExplanations and final_candidates:
        explanation_start = time.time()
        try:
            final_candidates = batch_explain_top_candidates(
                job_description=req.jobDescriptionText,
                top_candidates=final_candidates,
            )
        except Exception as e:
            print(f"Non-fatal error generating explanations in /rank: {e}")
        explanation_latency_ms = int((time.time() - explanation_start) * 1000)

    telemetry["explanationLatencyMs"] = explanation_latency_ms

    # Optional Blind Screening / Diversity Mode (Anonymization)
    if req.anonymize:
        for idx, cand in enumerate(final_candidates, start=1):
            cand["original_name"] = cand.get("name")
            cand["name"] = f"Candidate #{cand.get('rank', idx)} (Anonymized)"
            cand["email"] = "anonymized@candidate.eval"
            cand["phone"] = "XXX-XXX-XXXX"
            cand["location"] = "Anonymized Region"
            cand["isAnonymized"] = True
            # Clean reasoning text from names
            if cand.get("reasoning") and cand.get("original_name"):
                cand["reasoning"] = cand["reasoning"].replace(cand["original_name"], cand["name"])

    total_latency_ms = int((time.time() - total_start_time) * 1000)
    telemetry["totalLatencyMs"] = total_latency_ms
    telemetry["totalTimeMs"] = total_latency_ms
    telemetry["blindScreeningEnabled"] = bool(req.anonymize)

    w = req.weights or {"semantic": 0.5, "skills": 0.25, "career": 0.15, "behavioral": 0.10}
    telemetry["weights"] = w
    telemetry["stage1CandidatesCount"] = telemetry["lexicalCount"] + telemetry["vectorCount"]
    telemetry["stage1TimeMs"] = telemetry.get("lexicalTimeMs", 0)
    telemetry["stage2TimeMs"] = telemetry.get("vectorTimeMs", 0)
    telemetry["stage3CandidatesCount"] = len(final_candidates)
    telemetry["stage3RerankTimeMs"] = rerank_telemetry.get("rerankTimeMs", rerank_latency_ms)
    telemetry["rerankerModel"] = rerank_telemetry.get("modelName", "cross-encoder/ms-marco-MiniLM-L-6-v2")
    telemetry["totalCandidates"] = telemetry.get("totalCandidates", 0)

    return {
        "success": True,
        "data": {
            "topCandidates": final_candidates,
            "parsedFeatures": parsed_features,
            "telemetry": telemetry,
        }
    }


@router.post("/explain")
def explain_candidate(req: ExplainRequest):
    candidate = req.candidate
    jd_text = req.jobDescriptionText

    if not candidate or not jd_text:
        raise HTTPException(status_code=400, detail="Missing candidate or job description")

    explanation_start = time.time()
    explanation = generate_grounded_explanation(
        job_description=jd_text,
        candidate=candidate,
        evidence_chunks=req.evidenceChunks,
    )
    explanation_time_ms = int((time.time() - explanation_start) * 1000)

    return {
        "success": True,
        "reasoning": explanation.summary,
        "explanation": explanation.model_dump(),
        "latencyMs": explanation_time_ms,
    }


@router.post("/ranking/interview-questions")
def generate_interview_questions(req: InterviewQuestionsRequest):
    """
    Generates targeted interview questions tailored to candidate qualifications,
    verifying claimed strengths and exploring identified skill gaps.
    """
    candidate = req.candidate
    jd_text = req.jobDescriptionText
    headline = candidate.get("headline", "Engineer")
    skills = candidate.get("skills", [])
    if isinstance(skills, str):
        skills_list = [s.strip() for s in skills.split(",") if s.strip()]
    else:
        skills_list = [str(s) for s in skills]

    exp_years = float(candidate.get("experience_years") or candidate.get("total_experience_years") or 0.0)

    # Determine overlaps and gaps
    parsed = parse_job_description(jd_text)
    req_skills = parsed.get("requiredSkills", [])
    matched_skills = [s for s in skills_list if any(s.lower() == r.lower() for r in req_skills)]
    missing_skills = [r for r in req_skills if not any(s.lower() == r.lower() for s in skills_list)]

    questions = []

    # 1. Technical Deep-Dive on Verified Skill
    if matched_skills:
        primary_skill = matched_skills[0]
        questions.append({
            "category": "Technical Architecture",
            "skillFocus": primary_skill,
            "question": f"In your experience with {primary_skill}, can you describe the most complex technical challenge you solved, including architectural tradeoffs and how you monitored system throughput in production?",
            "whatToLookFor": f"Concrete metrics, understanding of internal runtime/memory patterns in {primary_skill}, handling edge cases and failure modes."
        })

    # 2. Skill Gap Exploration
    if missing_skills:
        gap_skill = missing_skills[0]
        questions.append({
            "category": "Skill Gap & Adaptability",
            "skillFocus": gap_skill,
            "question": f"This position heavily utilizes {gap_skill}. What comparable technologies have you worked with, and how do you approach learning and deploying unfamiliar tooling in high-reliability environments?",
            "whatToLookFor": f"Demonstrated learning velocity, clear conceptual mapping from adjacent tools, and honest assessment of current expertise."
        })
    else:
        questions.append({
            "category": "Scalability & Distributed Systems",
            "skillFocus": "System Design",
            "question": "Walk me through how you would architect a high-throughput, fault-tolerant ingestion and retrieval pipeline designed to scale from 1,000 to 100,000 QPS with sub-50ms latency.",
            "whatToLookFor": "Decoupling with message queues, sharding strategies, caching layers, and database bottleneck identification."
        })

    # 3. Behavioral / Leadership & Trade-offs
    questions.append({
        "category": "Cross-Functional Collaboration",
        "skillFocus": "Decision Making",
        "question": f"Given your {exp_years:.1f} years of engineering experience, tell me about a time when product requirements conflicted with technical excellence or deadlines. How did you negotiate and deliver?",
        "whatToLookFor": "Pragmatism, transparent communication with product/business stakeholders, and managing technical debt responsibly."
    })

    return {
        "success": True,
        "candidateId": candidate.get("candidate_id") or candidate.get("id"),
        "candidateName": candidate.get("name"),
        "matchedSkillsCount": len(matched_skills),
        "missingSkillsCount": len(missing_skills),
        "questions": questions,
    }


@router.post("/ranking/export")
def export_shortlist(req: ExportRequest):
    """
    Exports candidate ranking results in CSV, JSON, or formatted Markdown.
    """
    fmt = (req.format or "csv").lower()
    candidates = req.candidates

    if fmt == "json":
        return Response(
            content=json.dumps(candidates, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": "attachment; filename=auratalent_candidates.json"}
        )

    elif fmt == "markdown":
        lines = [
            f"# {req.jobTitle}",
            f"*Generated by AuraTalent AI 2.0 on {time.strftime('%Y-%m-%d %H:%M:%S')}*",
            "",
            "| Rank | Candidate | Headline | Experience | Final Score | Cross-Encoder | Skills |",
            "|---|---|---|---|---|---|---|"
        ]
        for c in candidates:
            sc = c.get("scores", {})
            sk = ", ".join(c.get("skills", [])[:5])
            lines.append(
                f"| #{c.get('rank', 1)} | **{c.get('name', 'N/A')}** | {c.get('headline', 'N/A')} | {c.get('experience_years', 0)} yrs | {sc.get('finalScore', 0):.1f}% | {c.get('cross_encoder_score', 0):.3f} | {sk} |"
            )
        lines.append("")
        lines.append("## Candidate Grounded Summaries")
        for c in candidates:
            lines.append(f"### #{c.get('rank', 1)}: {c.get('name')} ({c.get('headline')})")
            lines.append(f"- **Executive Reasoning:** {c.get('reasoning', 'No reasoning recorded.')}")
            if c.get("scores"):
                lines.append(f"- **Composite Match Score:** {c['scores'].get('finalScore', 0):.1f}%")
            lines.append("")

        return Response(
            content="\n".join(lines),
            media_type="text/markdown",
            headers={"Content-Disposition": "attachment; filename=auratalent_shortlist.md"}
        )

    else:
        # Default CSV export
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "Rank", "Candidate ID", "Name", "Headline", "Experience Years",
            "Education", "Skills", "Final Score", "Cross-Encoder Score", "RRF Score",
            "Reasoning"
        ])

        for c in candidates:
            scores = c.get("scores", {})
            writer.writerow([
                c.get("rank", ""),
                c.get("candidate_id", ""),
                c.get("name", ""),
                c.get("headline", ""),
                c.get("experience_years", ""),
                c.get("education", ""),
                ", ".join(c.get("skills", [])),
                scores.get("finalScore", ""),
                c.get("cross_encoder_score", ""),
                c.get("rrf_score", ""),
                c.get("reasoning", "")
            ])

        return Response(
            content=output.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=auratalent_candidates.csv"}
        )


@router.post("/export-csv")
def export_csv_legacy(payload: Dict[str, Any]):
    """Backward compatible CSV endpoint."""
    return export_shortlist(ExportRequest(candidates=payload.get("candidates", []), format="csv"))
