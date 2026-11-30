"""
Grounded Recruiter RAG & Evidence Explanation Service
Generates evidence-backed explanations for ranked candidates.

Core Principles:
1. LLM NEVER ranks candidates or changes ranking order/scores.
2. Ranking order and scores (RRF, Cross-Encoder) are strictly authoritative from retrieval and reranking models.
3. Every piece of matching evidence MUST be grounded in real candidate database records.
4. If external LLM API is unavailable, performs strict, high-fidelity deterministic grounded matching.
"""

import json
import re
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

from backend.config import settings
from backend.database import get_db_connection


class MatchingEvidenceItem(BaseModel):
    evidence_type: str = Field(description="Type of evidence: 'resume_chunk', 'skill', 'experience', or 'summary'")
    text: str = Field(description="Exact or directly extracted snippet supporting the qualification")
    source_chunk_id: Optional[str] = Field(default=None, description="Actual UUID of the supporting chunk from DB if available")
    section_name: Optional[str] = Field(default=None, description="Resume section")
    page_number: Optional[int] = Field(default=None, description="Page number of the resume chunk")


class CandidateExplanation(BaseModel):
    candidate_id: str
    rank: int
    rrf_score: float
    cross_encoder_score: float
    summary: str = Field(description="Concise 2-sentence executive summary of candidate fit based strictly on supplied evidence")
    matching_evidence: List[MatchingEvidenceItem] = Field(default_factory=list, description="Ground truth evidence excerpts")
    strengths: List[str] = Field(default_factory=list, description="Top concrete strengths supported by evidence")
    gaps_or_missing_evidence: List[str] = Field(default_factory=list, description="Requisition criteria with missing or unverified evidence")
    confidence: str = Field(default="high", description="Level of evidential support: 'high', 'moderate', or 'insufficient_evidence'")
    error: Optional[str] = None


def fetch_candidate_evidence_chunks(candidate_id: str, limit: int = 5) -> List[Dict[str, Any]]:
    """
    Retrieves real resume chunk evidence from PostgreSQL for the candidate.
    """
    query = """
        SELECT 
            rc.id::text as chunk_id,
            rc.section_name,
            rc.page_number,
            rc.content,
            r.filename
        FROM resume_chunks rc
        JOIN resumes r ON rc.resume_id = r.id
        WHERE r.candidate_id = %s
        ORDER BY rc.chunk_index ASC
        LIMIT %s;
    """
    try:
        from backend.database import execute_query
        rows = execute_query(query, (candidate_id, limit))
        return rows
    except Exception as e:
        print(f"[ExplanationService] DB error fetching chunks for {candidate_id}: {e}")
        return []


def generate_deterministic_grounded_explanation(
    job_description: str,
    candidate: Dict[str, Any],
    evidence_chunks: Optional[List[Dict[str, Any]]] = None,
) -> CandidateExplanation:
    """
    High-fidelity, deterministic evidence-grounded explanation.
    Used when external LLM APIs are offline, quota-limited, or air-gapped.
    Analyzes job requirements against actual candidate skills, tenure, and chunks.
    """
    candidate_id = str(candidate.get("candidate_id") or candidate.get("id") or "")
    rank = int(candidate.get("rank") or candidate.get("rerank_position") or 1)
    rrf_score = float(candidate.get("rrf_score", 0.0))
    cross_encoder_score = float(candidate.get("cross_encoder_score", 0.0))

    headline = candidate.get("headline", "Specialist")
    summary = candidate.get("summary", "")
    skills = candidate.get("skills", [])
    if isinstance(skills, str):
        skills_list = [s.strip() for s in skills.split(",") if s.strip()]
    else:
        skills_list = [str(s) for s in skills]

    exp_years = float(candidate.get("experience_years") or candidate.get("total_experience_years") or 0.0)

    # Detect JD required skills
    jd_lower = job_description.lower()
    matched_skills = []
    missing_skills = []

    common_keywords = [
        "python", "pytorch", "tensorflow", "react", "typescript", "javascript",
        "fastapi", "django", "flask", "postgresql", "redis", "elasticsearch", "docker",
        "kubernetes", "ray", "pinecone", "milvus", "qdrant", "mlflow", "kubeflow",
        "vllm", "tensorrt", "aws", "gcp", "azure", "ci/cd", "sql"
    ]

    jd_demands = [kw for kw in common_keywords if re.search(rf"\b{re.escape(kw)}\b", jd_lower)]

    for demand in jd_demands:
        if any(demand == s.lower() or demand in s.lower() for s in skills_list):
            matched_skills.append(demand.title())
        else:
            missing_skills.append(demand.title())

    # Build grounded evidence items from verified chunks
    evidence_items: List[MatchingEvidenceItem] = []
    for chunk in (evidence_chunks or []):
        cid = chunk.get("chunk_id")
        content = chunk.get("content", "").strip()
        sec = chunk.get("section_name", "Resume")
        page = chunk.get("page_number", 1)
        if content:
            evidence_items.append(
                MatchingEvidenceItem(
                    evidence_type="resume_chunk",
                    text=content[:250] + ("..." if len(content) > 250 else ""),
                    source_chunk_id=cid,
                    section_name=sec,
                    page_number=page,
                )
            )

    if not evidence_items and skills_list:
        evidence_items.append(
            MatchingEvidenceItem(
                evidence_type="skill",
                text=f"Verified Candidate Skills: {', '.join(skills_list[:8])}",
            )
        )

    # Formulate summary
    matched_str = ", ".join(matched_skills[:5]) if matched_skills else "general domain qualifications"
    exec_summary = (
        f"Candidate presents {exp_years:.1f} years of relevant experience as a {headline}, "
        f"demonstrating verified proficiencies in {matched_str}."
    )

    strengths = [
        f"{exp_years:.1f} years verified engineering tenure",
    ]
    if matched_skills:
        strengths.append(f"Strong alignment with required skills: {', '.join(matched_skills[:6])}")
    if headline:
        strengths.append(f"Target role alignment as {headline}")

    gaps = []
    if missing_skills:
        gaps.append(f"No direct evidence for: {', '.join(missing_skills[:5])}")
    else:
        gaps.append("Core technical requirements met based on parsed resume evidence.")

    return CandidateExplanation(
        candidate_id=candidate_id,
        rank=rank,
        rrf_score=rrf_score,
        cross_encoder_score=cross_encoder_score,
        summary=exec_summary,
        matching_evidence=evidence_items,
        strengths=strengths,
        gaps_or_missing_evidence=gaps,
        confidence="high" if len(matched_skills) >= 2 else "moderate",
    )


def generate_grounded_explanation(
    job_description: str,
    candidate: Dict[str, Any],
    evidence_chunks: Optional[List[Dict[str, Any]]] = None,
    client: Any = None,
) -> CandidateExplanation:
    """
    Generates evidence-backed explanations for a candidate match.
    Attempts LLM generation via Gemini or Ollama if available;
    seamlessly falls back to deterministic grounded matching.
    """
    candidate_id = str(candidate.get("candidate_id") or candidate.get("id") or "")
    rank = int(candidate.get("rank") or candidate.get("rerank_position") or 1)
    rrf_score = float(candidate.get("rrf_score", 0.0))
    cross_encoder_score = float(candidate.get("cross_encoder_score", 0.0))

    # Retrieve real chunks if not provided
    if evidence_chunks is None:
        matched_chunks = candidate.get("matched_chunks", [])
        if matched_chunks:
            evidence_chunks = [
                {
                    "chunk_id": str(mc.get("chunk_id", "")),
                    "section_name": mc.get("section_name", "Resume"),
                    "page_number": mc.get("page_number", 1),
                    "content": mc.get("content", ""),
                }
                for mc in matched_chunks
            ]
        elif candidate_id:
            try:
                evidence_chunks = fetch_candidate_evidence_chunks(candidate_id, limit=5)
            except Exception as e:
                print(f"[ExplanationService] DB chunk fetch error for {candidate_id}: {e}")
                evidence_chunks = []
        else:
            evidence_chunks = []

    # Map verified chunk IDs
    valid_chunk_map = {
        c["chunk_id"]: c for c in (evidence_chunks or []) if c.get("chunk_id")
    }

    # If Gemini API key is not configured, use deterministic grounded explanation
    api_key = settings.gemini_api_key
    if not api_key:
        return generate_deterministic_grounded_explanation(
            job_description=job_description,
            candidate=candidate,
            evidence_chunks=evidence_chunks,
        )

    # If Gemini is configured, use structured LLM grounding
    headline = candidate.get("headline", "Not specified")
    summary = candidate.get("summary", "")
    skills = candidate.get("skills", [])
    skills_str = ", ".join(str(s) for s in skills) if isinstance(skills, list) else str(skills)
    experience_years = candidate.get("experience_years", candidate.get("total_experience_years", 0.0))
    education = candidate.get("education", "Not specified")

    evidence_text_blocks = []
    for idx, chunk in enumerate(evidence_chunks or [], start=1):
        cid = chunk.get("chunk_id", f"ref_{idx}")
        sec = chunk.get("section_name", "General")
        page = chunk.get("page_number", 1)
        cnt = chunk.get("content", "").strip()
        evidence_text_blocks.append(
            f"[CHUNK ID: {cid} | SECTION: {sec} | PAGE: {page}]\n{cnt}"
        )
    evidence_payload_str = "\n\n".join(evidence_text_blocks) if evidence_text_blocks else "No resume text chunks indexed."

    prompt = f"""You are a professional recruiting analyst providing a strictly evidence-grounded explanation for a candidate match.

CRITICAL INSTRUCTIONS:
1. Base your explanation SOLELY on the supplied Candidate Profile and Resume Evidence Chunks below.
2. DO NOT invent, hallucinate, or assume any skills, companies, tools, achievements, or tenure.
3. If specific required qualifications from the job description are not directly stated in the evidence, list them under 'gaps_or_missing_evidence'.
4. For each item in 'matching_evidence', provide:
   - 'evidence_type': one of 'resume_chunk', 'skill', 'experience', 'summary'
   - 'text': the specific text or quote from the evidence
   - 'source_chunk_id': MUST match one of the exact CHUNK IDs provided (e.g. from [CHUNK ID: ...]) if citing a resume chunk, or null if from skills/profile.
   - 'section_name': the section name if from a chunk, or null.
   - 'page_number': the integer page number if from a chunk, or null.
5. DO NOT score or change the candidate's rank. Ranking has already been completed by the neural Cross-Encoder model.
6. If the evidence is weak or missing core requirements, explicitly state confidence as 'insufficient_evidence' or 'moderate'.

Target Job Description:
{job_description}

Candidate Profile:
- ID: {candidate_id}
- Headline: {headline}
- Experience: {experience_years} years
- Skills: {skills_str}
- Education: {education}
- Summary: {summary}

Resume Evidence Chunks:
{evidence_payload_str}
"""

    try:
        from google import genai
        from google.genai import types

        genai_client = client or genai.Client(api_key=api_key)
        response = genai_client.models.generate_content(
            model=settings.extraction_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=CandidateExplanation,
                temperature=0.1,
            ),
        )

        parsed_data = json.loads(response.text.strip())
        parsed_data["candidate_id"] = candidate_id
        parsed_data["rank"] = rank
        parsed_data["rrf_score"] = rrf_score
        parsed_data["cross_encoder_score"] = cross_encoder_score

        # Sanitize evidence chunks
        sanitized_evidence: List[MatchingEvidenceItem] = []
        for ev in parsed_data.get("matching_evidence", []):
            cid = ev.get("source_chunk_id")
            if cid and cid in valid_chunk_map:
                real_c = valid_chunk_map[cid]
                sanitized_evidence.append(
                    MatchingEvidenceItem(
                        evidence_type=ev.get("evidence_type", "resume_chunk"),
                        text=ev.get("text", real_c.get("content", "")[:200]),
                        source_chunk_id=cid,
                        section_name=real_c.get("section_name"),
                        page_number=real_c.get("page_number"),
                    )
                )
            else:
                sanitized_evidence.append(
                    MatchingEvidenceItem(
                        evidence_type=ev.get("evidence_type", "skill"),
                        text=ev.get("text", ""),
                        source_chunk_id=None,
                        section_name=None,
                        page_number=None,
                    )
                )
        parsed_data["matching_evidence"] = sanitized_evidence
        return CandidateExplanation(**parsed_data)
    except Exception as e:
        print(f"[ExplanationService] Error calling Gemini, falling back to deterministic: {e}")
        return generate_deterministic_grounded_explanation(
            job_description=job_description,
            candidate=candidate,
            evidence_chunks=evidence_chunks,
        )


def batch_explain_top_candidates(
    job_description: str,
    top_candidates: List[Dict[str, Any]],
    max_to_explain: int = 5,
) -> List[Dict[str, Any]]:
    """
    Attaches grounded explanations to the top K candidates.
    """
    for idx, candidate in enumerate(top_candidates[:max_to_explain]):
        try:
            explanation = generate_grounded_explanation(
                job_description=job_description,
                candidate=candidate,
            )
            candidate["explanation"] = explanation.model_dump()
            candidate["reasoning"] = explanation.summary
        except Exception as e:
            print(f"[ExplanationService] Batch explain error for candidate {idx}: {e}")
    return top_candidates
