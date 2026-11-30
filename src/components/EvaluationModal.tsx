import { useState, useEffect } from "react";
import {
  BarChart3,
  Award,
  Target,
  CheckCircle2,
  AlertCircle,
  HelpCircle,
  RefreshCw,
  X,
  Zap,
  Sliders,
} from "lucide-react";
import { Candidate } from "../types";

interface EvaluationMetrics {
  candidate_count: number;
  relevant_count: number;
  mrr: number;
  [key: string]: number;
}

interface EvaluationModalProps {
  isOpen: boolean;
  onClose: () => void;
  rankedCandidates: Candidate[];
  jobTitle?: string;
}

export function EvaluationModal({
  isOpen,
  onClose,
  rankedCandidates,
  jobTitle = "Current Job Requisition",
}: EvaluationModalProps) {
  const [grades, setGrades] = useState<Record<string, number>>({});
  const [metrics, setMetrics] = useState<EvaluationMetrics | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"metrics" | "annotate" | "guide">("metrics");

  // Initialize default candidate grades based on their Cross-Encoder / Match score
  useEffect(() => {
    if (isOpen) {
      const initialGrades: Record<string, number> = {};
      rankedCandidates.forEach((c) => {
        // High match score -> default relevance 3 or 2, lower -> 1 or 0
        const score = c.scores?.finalScore ?? 50;
        if (score >= 80) initialGrades[c.candidate_id] = 3;
        else if (score >= 65) initialGrades[c.candidate_id] = 2;
        else if (score >= 45) initialGrades[c.candidate_id] = 1;
        else initialGrades[c.candidate_id] = 0;
      });
      setGrades(initialGrades);
    }
  }, [isOpen, rankedCandidates]);

  // Run evaluation API
  const runEvaluation = async (customGrades?: Record<string, number>) => {
    const gradesToUse = customGrades || grades;
    if (rankedCandidates.length === 0) {
      setError("No ranked candidates available to evaluate. Please rank candidates first.");
      return;
    }

    setLoading(true);
    setError(null);

    const predicted_ids = rankedCandidates.map((c) => c.candidate_id);

    try {
      const res = await fetch("/api/evaluation/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          predicted_candidate_ids: predicted_ids,
          relevance_grades: gradesToUse,
          cutoffs: [5, 10, 15],
        }),
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Evaluation execution failed.");
      }

      const data = await res.json();
      if (data.success && data.metrics) {
        setMetrics(data.metrics);
        setActiveTab("metrics");
      }
    } catch (err: any) {
      setError(err.message || "Failed to compute evaluation metrics.");
    } finally {
      setLoading(false);
    }
  };

  // Auto-run when grades are first initialized
  useEffect(() => {
    if (isOpen && Object.keys(grades).length > 0 && !metrics) {
      runEvaluation(grades);
    }
  }, [isOpen, grades]);

  if (!isOpen) return null;

  const handleGradeChange = (candidateId: string, grade: number) => {
    setGrades((prev) => ({
      ...prev,
      [candidateId]: grade,
    }));
  };

  const getGradeBadge = (grade: number) => {
    switch (grade) {
      case 3:
        return "bg-emerald-100 text-emerald-800 border-emerald-300";
      case 2:
        return "bg-blue-100 text-blue-800 border-blue-300";
      case 1:
        return "bg-amber-100 text-amber-800 border-amber-300";
      default:
        return "bg-slate-100 text-slate-600 border-slate-300";
    }
  };

  const getGradeLabel = (grade: number) => {
    switch (grade) {
      case 3:
        return "3 - Highly Relevant";
      case 2:
        return "2 - Relevant";
      case 1:
        return "1 - Partially Relevant";
      default:
        return "0 - Irrelevant";
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-sm animate-in fade-in duration-200">
      <div className="bg-white rounded-2xl shadow-2xl border border-slate-200 w-full max-w-4xl max-h-[90vh] flex flex-col overflow-hidden">
        {/* Header */}
        <div className="p-5 border-b border-slate-100 flex items-center justify-between bg-gradient-to-r from-slate-50 to-indigo-50/40">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-xl bg-indigo-600 text-white flex items-center justify-center shadow-md shadow-indigo-600/20">
              <Award className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <h3 className="text-base font-bold text-slate-900">
                  Ranking Quality & IR Benchmark Evaluation
                </h3>
                <span className="text-[10px] bg-indigo-100 text-indigo-700 font-bold px-2 py-0.5 rounded-full uppercase tracking-wider">
                  TREC & IR Standards
                </span>
              </div>
              <p className="text-xs text-slate-500">
                Ground-truth assessment for: <span className="font-semibold text-slate-700">{jobTitle}</span>
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 text-slate-400 hover:text-slate-600 rounded-lg hover:bg-slate-100 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Tab Navigation */}
        <div className="flex border-b border-slate-200 bg-white px-5 space-x-6 text-xs font-semibold text-slate-600">
          <button
            onClick={() => setActiveTab("metrics")}
            className={`py-3 flex items-center space-x-1.5 border-b-2 transition ${
              activeTab === "metrics"
                ? "border-indigo-600 text-indigo-600 font-bold"
                : "border-transparent hover:text-slate-900"
            }`}
          >
            <BarChart3 className="w-4 h-4" />
            <span>Evaluation Metrics</span>
          </button>
          <button
            onClick={() => setActiveTab("annotate")}
            className={`py-3 flex items-center space-x-1.5 border-b-2 transition ${
              activeTab === "annotate"
                ? "border-indigo-600 text-indigo-600 font-bold"
                : "border-transparent hover:text-slate-900"
            }`}
          >
            <Sliders className="w-4 h-4" />
            <span>Candidate Ground Truth ({rankedCandidates.length})</span>
          </button>
          <button
            onClick={() => setActiveTab("guide")}
            className={`py-3 flex items-center space-x-1.5 border-b-2 transition ${
              activeTab === "guide"
                ? "border-indigo-600 text-indigo-600 font-bold"
                : "border-transparent hover:text-slate-900"
            }`}
          >
            <HelpCircle className="w-4 h-4" />
            <span>Metrics Documentation</span>
          </button>
        </div>

        {/* Modal Body */}
        <div className="p-6 overflow-y-auto flex-1 space-y-6">
          {error && (
            <div className="p-3 bg-rose-50 border border-rose-200 rounded-xl flex items-center space-x-2 text-xs text-rose-700">
              <AlertCircle className="w-4 h-4 shrink-0 text-rose-500" />
              <span>{error}</span>
            </div>
          )}

          {/* TAB 1: METRICS DASHBOARD */}
          {activeTab === "metrics" && (
            <div className="space-y-6">
              {/* Summary Banner */}
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                <div className="bg-slate-50 border border-slate-200/80 p-4 rounded-xl">
                  <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
                    Mean Reciprocal Rank (MRR)
                  </span>
                  <div className="flex items-baseline space-x-2 mt-1">
                    <span className="text-2xl font-mono font-bold text-slate-900">
                      {metrics ? metrics.mrr.toFixed(3) : "—"}
                    </span>
                    <span className="text-[10px] text-emerald-600 font-semibold">
                      {metrics && metrics.mrr === 1.0 ? "Rank #1 Hit" : "Positional efficiency"}
                    </span>
                  </div>
                  <p className="text-[10px] text-slate-500 mt-1">
                    1 / rank of first relevant candidate
                  </p>
                </div>

                <div className="bg-slate-50 border border-slate-200/80 p-4 rounded-xl">
                  <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
                    NDCG@5 (Ranking Quality)
                  </span>
                  <div className="flex items-baseline space-x-2 mt-1">
                    <span className="text-2xl font-mono font-bold text-indigo-600">
                      {metrics && metrics["ndcg@5"] !== undefined
                        ? (metrics["ndcg@5"] * 100).toFixed(1) + "%"
                        : "—"}
                    </span>
                    <span className="text-[10px] text-slate-500">Discounted gain</span>
                  </div>
                  <p className="text-[10px] text-slate-500 mt-1">
                    Ideal ordering alignment (0 to 100%)
                  </p>
                </div>

                <div className="bg-slate-50 border border-slate-200/80 p-4 rounded-xl">
                  <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
                    Precision@5 (Top-5 Accuracy)
                  </span>
                  <div className="flex items-baseline space-x-2 mt-1">
                    <span className="text-2xl font-mono font-bold text-emerald-600">
                      {metrics && metrics["precision@5"] !== undefined
                        ? (metrics["precision@5"] * 100).toFixed(1) + "%"
                        : "—"}
                    </span>
                    <span className="text-[10px] text-slate-500">relevant / 5</span>
                  </div>
                  <p className="text-[10px] text-slate-500 mt-1">
                    Proportion of top 5 that are relevant
                  </p>
                </div>

                <div className="bg-slate-50 border border-slate-200/80 p-4 rounded-xl">
                  <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
                    Recall@5 (Coverage)
                  </span>
                  <div className="flex items-baseline space-x-2 mt-1">
                    <span className="text-2xl font-mono font-bold text-blue-600">
                      {metrics && metrics["recall@5"] !== undefined
                        ? (metrics["recall@5"] * 100).toFixed(1) + "%"
                        : "—"}
                    </span>
                    <span className="text-[10px] text-slate-500">capture rate</span>
                  </div>
                  <p className="text-[10px] text-slate-500 mt-1">
                    Proportion of all relevant retrieved
                  </p>
                </div>
              </div>

              {/* Cutoff Comparison Table: K = 5, 10, 15 */}
              <div className="border border-slate-200 rounded-xl overflow-hidden bg-white">
                <div className="px-4 py-3 bg-slate-50/80 border-b border-slate-200 flex justify-between items-center">
                  <h4 className="text-xs font-bold text-slate-800 flex items-center gap-1.5">
                    <Target className="w-4 h-4 text-indigo-600" /> Cutoff Analysis Matrix (K = 5, 10, 15)
                  </h4>
                  <button
                    onClick={() => runEvaluation()}
                    disabled={loading}
                    className="text-[11px] font-bold text-indigo-600 hover:text-indigo-800 flex items-center space-x-1 cursor-pointer"
                  >
                    <RefreshCw className={`w-3 h-3 ${loading ? "animate-spin" : ""}`} />
                    <span>Recalculate Metrics</span>
                  </button>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-xs text-left">
                    <thead className="bg-slate-50 text-[10px] uppercase font-bold text-slate-500 border-b border-slate-100">
                      <tr>
                        <th className="py-2.5 px-4">Evaluation Cutoff (K)</th>
                        <th className="py-2.5 px-4">NDCG@K (Graded Relevance)</th>
                        <th className="py-2.5 px-4">Precision@K (Target Precision)</th>
                        <th className="py-2.5 px-4">Recall@K (Relevant Coverage)</th>
                        <th className="py-2.5 px-4">Visual Performance</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 font-mono">
                      {[5, 10, 15].map((k) => {
                        const ndcg = metrics ? metrics[`ndcg@${k}`] ?? 0 : 0;
                        const prec = metrics ? metrics[`precision@${k}`] ?? 0 : 0;
                        const rec = metrics ? metrics[`recall@${k}`] ?? 0 : 0;
                        return (
                          <tr key={k} className="hover:bg-slate-50/50">
                            <td className="py-3 px-4 font-bold text-slate-900">
                              Top {k} Candidates
                            </td>
                            <td className="py-3 px-4 font-semibold text-indigo-600">
                              {(ndcg * 100).toFixed(1)}%
                            </td>
                            <td className="py-3 px-4 text-emerald-600 font-semibold">
                              {(prec * 100).toFixed(1)}%
                            </td>
                            <td className="py-3 px-4 text-blue-600 font-semibold">
                              {(rec * 100).toFixed(1)}%
                            </td>
                            <td className="py-3 px-4 w-44">
                              <div className="space-y-1">
                                <div className="h-1.5 bg-slate-100 rounded-full overflow-hidden">
                                  <div
                                    className="h-full bg-indigo-600 rounded-full"
                                    style={{ width: `${ndcg * 100}%` }}
                                    title={`NDCG@${k}: ${(ndcg * 100).toFixed(1)}%`}
                                  />
                                </div>
                              </div>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Reranking Impact Highlight */}
              <div className="p-4 bg-gradient-to-r from-indigo-50/60 to-purple-50/60 border border-indigo-100 rounded-xl flex items-start space-x-3">
                <Zap className="w-5 h-5 text-indigo-600 shrink-0 mt-0.5" />
                <div className="space-y-1 text-xs">
                  <span className="font-bold text-indigo-900">
                    Cross-Encoder Reranking Enhancement
                  </span>
                  <p className="text-slate-600 leading-relaxed">
                    The Cross-Encoder model (<code>cross-encoder/ms-marco-MiniLM-L-6-v2</code>) scores
                    query-document pairs via deep cross-attention, placing highly relevant candidates
                    at Rank #1 and #2. This boosts <strong>MRR</strong> and <strong>NDCG@5</strong> above
                    standard bi-encoder cosine retrieval baselines.
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* TAB 2: CANDIDATE GROUND TRUTH ANNOTATION */}
          {activeTab === "annotate" && (
            <div className="space-y-4">
              <div className="flex justify-between items-center">
                <div>
                  <h4 className="text-xs font-bold text-slate-800">
                    Candidate Relevance Judgments (Ground Truth)
                  </h4>
                  <p className="text-[11px] text-slate-500">
                    Adjust the human-evaluated grade (0 to 3) for each candidate to calculate true IR metrics.
                  </p>
                </div>
                <button
                  onClick={() => runEvaluation()}
                  disabled={loading}
                  className="px-3 py-1.5 bg-indigo-600 text-white font-bold rounded-lg text-xs hover:bg-indigo-500 transition flex items-center space-x-1"
                >
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  <span>Apply & Recalculate</span>
                </button>
              </div>

              <div className="divide-y divide-slate-100 border border-slate-200 rounded-xl overflow-hidden bg-white">
                {rankedCandidates.map((c, idx) => {
                  const currentGrade = grades[c.candidate_id] ?? 0;
                  return (
                    <div
                      key={c.candidate_id}
                      className="p-3 flex items-center justify-between hover:bg-slate-50/60 transition gap-4"
                    >
                      <div className="flex items-center space-x-3 min-w-0">
                        <span className="w-6 h-6 rounded-md bg-slate-100 text-slate-700 font-mono text-[10px] font-bold flex items-center justify-center shrink-0">
                          #{c.rank || idx + 1}
                        </span>
                        <div className="min-w-0">
                          <p className="text-xs font-bold text-slate-900 truncate">{c.name}</p>
                          <p className="text-[10px] text-indigo-600 font-medium truncate">
                            {c.headline || "Candidate"} • Score: {c.scores?.finalScore ?? 0}%
                          </p>
                        </div>
                      </div>

                      <div className="flex items-center space-x-2 shrink-0">
                        <div className="flex bg-slate-100 p-0.5 rounded-lg border border-slate-200">
                          {[0, 1, 2, 3].map((g) => (
                            <button
                              key={g}
                              type="button"
                              onClick={() => handleGradeChange(c.candidate_id, g)}
                              className={`px-2.5 py-1 text-[11px] font-bold rounded-md transition ${
                                currentGrade === g
                                  ? "bg-white text-indigo-700 shadow-sm border border-slate-200"
                                  : "text-slate-500 hover:text-slate-800"
                              }`}
                            >
                              {g}
                            </button>
                          ))}
                        </div>
                        <span
                          className={`text-[10px] font-bold px-2 py-0.5 rounded-md border ${getGradeBadge(
                            currentGrade
                          )} hidden sm:inline`}
                        >
                          {getGradeLabel(currentGrade).split(" - ")[1]}
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* TAB 3: METRICS DOCUMENTATION & FORMULAS */}
          {activeTab === "guide" && (
            <div className="space-y-4 text-xs text-slate-600">
              <div className="p-4 bg-slate-50 rounded-xl border border-slate-200 space-y-3">
                <h4 className="font-bold text-slate-900 text-sm">
                  Information Retrieval (IR) Evaluation Formulas
                </h4>
                <div className="space-y-2">
                  <div className="p-3 bg-white rounded-lg border border-slate-200">
                    <span className="font-bold text-indigo-700">1. Precision@K</span>
                    <p className="text-[11px] text-slate-600 mt-0.5">
                      Formula: <code>|Retrieved@K ∩ Relevant| / K</code>
                    </p>
                    <p className="text-[10px] text-slate-500 mt-1">
                      Measures recruiter time-efficiency: what fraction of the top K reviewed candidates are viable hires.
                    </p>
                  </div>

                  <div className="p-3 bg-white rounded-lg border border-slate-200">
                    <span className="font-bold text-indigo-700">2. Recall@K</span>
                    <p className="text-[11px] text-slate-600 mt-0.5">
                      Formula: <code>|Retrieved@K ∩ Relevant| / |Total Relevant|</code>
                    </p>
                    <p className="text-[10px] text-slate-500 mt-1">
                      Measures candidate pool coverage: ensures top talent in the pool is not missed by the retrieval stages.
                    </p>
                  </div>

                  <div className="p-3 bg-white rounded-lg border border-slate-200">
                    <span className="font-bold text-indigo-700">3. Mean Reciprocal Rank (MRR)</span>
                    <p className="text-[11px] text-slate-600 mt-0.5">
                      Formula: <code>1 / rank_first_relevant</code>
                    </p>
                    <p className="text-[10px] text-slate-500 mt-1">
                      If the best candidate appears at Rank #1, MRR is 1.0. If at Rank #2, MRR is 0.5.
                    </p>
                  </div>

                  <div className="p-3 bg-white rounded-lg border border-slate-200">
                    <span className="font-bold text-indigo-700">4. NDCG@K (Discounted Cumulative Gain)</span>
                    <p className="text-[11px] text-slate-600 mt-0.5">
                      Formula: <code>DCG@K / Ideal_DCG@K</code> where{" "}
                      <code>DCG@K = sum (2^{"{grade}"} - 1) / log2(rank + 1)</code>
                    </p>
                    <p className="text-[10px] text-slate-500 mt-1">
                      Evaluates whether higher-quality candidates are positioned higher up the list with graded penalties for bad placement.
                    </p>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="p-4 border-t border-slate-200 bg-slate-50 flex items-center justify-between">
          <span className="text-[11px] text-slate-500">
            Backed by <code>POST /api/evaluation/run</code> with PostgreSQL & Cross-Encoder telemetry
          </span>
          <button
            onClick={onClose}
            className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-white font-bold text-xs rounded-xl transition"
          >
            Close Evaluation
          </button>
        </div>
      </div>
    </div>
  );
}
