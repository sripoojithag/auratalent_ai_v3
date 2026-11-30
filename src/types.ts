export interface CareerHistoryItem {
  title: string;
  company: string;
  description: string;
}

export interface BehavioralSignals {
  github_stars: number;
  github_commits_last_year: number;
  recruiter_response_rate: number;
}

export interface CandidateScores {
  semanticScore: number;
  skillScore: number;
  careerScore: number;
  behavioralScore: number;
  crossEncoderScore?: number;
  rawCrossEncoderScore?: number;
  relativeCrossEncoderScore?: number;
  finalScore?: number;
}

export interface MatchingEvidenceItem {
  evidence_type: string;
  text: string;
  source_chunk_id?: string | null;
  section_name?: string | null;
  page_number?: number | null;
}

export interface GroundedExplanation {
  candidate_id: string;
  rank: number;
  rrf_score: number;
  cross_encoder_score: number;
  summary: string;
  matching_evidence: MatchingEvidenceItem[];
  strengths: string[];
  gaps_or_missing_evidence: string[];
  confidence: string;
  error?: string;
}

export interface Candidate {
  candidate_id: string;
  name: string;
  original_name?: string;
  headline: string;
  experience_years: number;
  education: string;
  skills: string[];
  scores: CandidateScores;
  behavioral_signals: BehavioralSignals;
  career_history: CareerHistoryItem[];
  cross_encoder_score?: number;
  raw_cross_encoder_score?: number;
  relative_cross_encoder_score?: number;
  rrf_score?: number;
  rank?: number;
  reasoning?: string;
  email?: string;
  phone?: string;
  location?: string;
  summary?: string;
  isAnonymized?: boolean;
  explanation?: GroundedExplanation;
}

export interface PipelineTelemetry {
  totalCandidates: number;
  stage1CandidatesCount: number;
  stage1TimeMs: number;
  stage2TimeMs: number;
  stage3CandidatesCount?: number;
  stage3RerankTimeMs?: number;
  phase5RerankLatencyMs?: number;
  phase6ExplanationLatencyMs?: number;
  rerankerModel?: string;
  totalTimeMs: number;
  modelUsed: string;
  blindScreeningEnabled?: boolean;
  weights: {
    semantic: number;
    skills: number;
    career: number;
    behavioral: number;
  };
}

export interface PipelineResults {
  topCandidates: Candidate[];
  parsedFeatures: {
    text?: string;
    requiredSkills: string[];
    preferredSkills: string[];
    experienceYearsRequired: number;
    domainKeywords: string[];
  };
  telemetry: PipelineTelemetry;
}

export interface InterviewQuestion {
  category: string;
  skillFocus: string;
  question: string;
  whatToLookFor: string;
}
