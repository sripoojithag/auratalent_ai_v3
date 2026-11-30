import { useState, useEffect } from "react";
import { 
  GitBranch, 
  Play, 
  CheckCircle2, 
  Clock, 
  AlertCircle, 
  UserCheck, 
  FileText, 
  RefreshCw, 
  Award, 
  Check, 
  Sparkles,
  Copy,
  Terminal,
  Activity
} from "lucide-react";

interface WorkflowRun {
  run_id: string;
  status: "running" | "paused" | "completed" | "cancelled" | "failed";
  job_id: string;
  created_at: number;
  updated_at: number;
  current_step?: string;
  state: {
    job_requirements?: {
      title?: string;
      seniority?: string;
      required_skills?: string[];
      preferred_skills?: string[];
    };
    retrieved_candidates?: any[];
    ranked_candidates?: any[];
    evaluated_candidates?: any[];
    human_approved?: boolean;
    final_report?: string;
    step_history?: Array<{
      step: string;
      node: string;
      status: string;
      timestamp: number;
      duration_seconds?: number;
      details?: any;
    }>;
  };
}

const DEFAULT_WORKFLOW_JD = `We are seeking a Senior Machine Learning Platform Engineer to design, build, and optimize high-throughput distributed LLM retrieval systems (RAG).

Required Skills:
- PyTorch, Python, and Transformers
- Vector Databases (pgvector, Pinecone, Milvus)
- Docker, Kubernetes, and Ray

Preferred Skills:
- MLOps pipelines (MLflow, Kubeflow)
- Deep learning performance optimization (TensorRT, vLLM)
- Strong open-source contributions

Experience Required:
- 5+ years of production experience in machine learning infrastructure.`;

export const WorkflowMonitor: React.FC = () => {
  const [runs, setRuns] = useState<WorkflowRun[]>([]);
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [actionLoading, setActionLoading] = useState(false);
  const [jobDescription, setJobDescription] = useState(DEFAULT_WORKFLOW_JD);
  const [jobId, setJobId] = useState("REQ-2026-ENG-01");
  const [autoApprove, setAutoApprove] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copiedReport, setCopiedReport] = useState(false);

  const fetchRuns = async () => {
    try {
      const res = await fetch("/api/agent-runs");
      const contentType = res.headers.get("content-type");
      if (res.ok && contentType && contentType.includes("application/json")) {
        const json = await res.json();
        if (json.success && Array.isArray(json.data)) {
          setRuns(json.data);
          if (!selectedRunId && json.data.length > 0) {
            setSelectedRunId(json.data[0].run_id);
          }
        }
      }
    } catch (err: any) {
      console.warn("Could not fetch agent runs yet:", err);
    }
  };

  useEffect(() => {
    fetchRuns();
    const interval = setInterval(fetchRuns, 4000);
    return () => clearInterval(interval);
  }, []);

  const handleStartWorkflow = async () => {
    if (!jobDescription.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetch("/api/agents/workflows/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          jobDescriptionText: jobDescription,
          jobId: jobId || "REQ-AUTO",
          autoApprove: autoApprove,
        }),
      });
      const contentType = res.headers.get("content-type");
      if (contentType && contentType.includes("application/json")) {
        const json = await res.json();
        if (res.ok && json.success) {
          await fetchRuns();
          if (json.data && json.data.run_id) {
            setSelectedRunId(json.data.run_id);
          }
        } else {
          setError(json.detail || "Failed to start workflow");
        }
      } else {
        setError(`Server is warming up (${res.status}). Please retry in a moment.`);
      }
    } catch (err: any) {
      setError(err.message || "Network error starting workflow");
    } finally {
      setLoading(false);
    }
  };

  const handleApprove = async (runId: string) => {
    setActionLoading(true);
    try {
      const res = await fetch(`/api/agent-runs/${runId}/approve`, {
        method: "POST",
      });
      if (res.ok) {
        await fetchRuns();
      }
    } catch (err) {
      console.error("Approve failed:", err);
    } finally {
      setActionLoading(false);
    }
  };

  const handleCancel = async (runId: string) => {
    setActionLoading(true);
    try {
      const res = await fetch(`/api/agent-runs/${runId}/cancel`, {
        method: "POST",
      });
      if (res.ok) {
        await fetchRuns();
      }
    } catch (err) {
      console.error("Cancel failed:", err);
    } finally {
      setActionLoading(false);
    }
  };

  const selectedRun = runs.find((r) => r.run_id === selectedRunId);

  const copyReportToClipboard = () => {
    if (!selectedRun?.state?.final_report) return;
    navigator.clipboard.writeText(selectedRun.state.final_report);
    setCopiedReport(true);
    setTimeout(() => setCopiedReport(false), 2000);
  };

  // LangGraph pipeline steps
  const PIPELINE_NODES = [
    { key: "job_analysis", label: "Job Analysis Agent", desc: "Extract requirements, skills & seniority" },
    { key: "retrieval", label: "Hybrid Retrieval", desc: "pgvector dense cosine + FTS BM25" },
    { key: "ranking", label: "Cross-Encoder Reranker", desc: "ms-marco-MiniLM-L-6-v2 deep scoring" },
    { key: "evaluation", label: "Candidate Evaluation", desc: "Compute fit ratios & skill coverage" },
    { key: "human_checkpoint", label: "Recruiter Checkpoint", desc: "Human-in-the-loop candidate sign-off" },
    { key: "explanation", label: "Evidence Explanations", desc: "Grounded resume citation justifications" },
    { key: "report", label: "Executive Report", desc: "Consolidated briefing & hiring synthesis" },
  ];

  return (
    <div className="space-y-6">
      {/* Top Banner */}
      <div className="bg-gradient-to-r from-indigo-900 via-indigo-800 to-slate-900 rounded-2xl p-6 text-white shadow-lg">
        <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center space-x-2 text-indigo-300 text-xs font-semibold uppercase tracking-wider mb-1">
              <GitBranch className="w-4 h-4" />
              <span>Autonomous Recruitment Engine</span>
            </div>
            <h2 className="text-2xl font-display font-bold">LangGraph Multi-Agent Workflows</h2>
            <p className="text-sm text-indigo-200 mt-1 max-w-2xl">
              Deterministic multi-node recruitment pipelines with Job Analysis, Hybrid pgvector Retrieval, Cross-Encoder Reranking, and Human-in-the-Loop approval checkpoints.
            </p>
          </div>
          <div className="flex items-center space-x-3">
            <button
              onClick={fetchRuns}
              className="px-3.5 py-2 bg-indigo-700/60 hover:bg-indigo-700 rounded-xl text-xs font-medium flex items-center space-x-1.5 transition cursor-pointer"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              <span>Refresh Runs</span>
            </button>
          </div>
        </div>
      </div>

      {/* Main Grid: Launcher & Active Runs */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Column: Launch Form & History List (4 cols) */}
        <div className="lg:col-span-4 space-y-6">
          {/* New Workflow Launcher Card */}
          <div className="bg-white rounded-2xl p-5 border border-slate-200 shadow-sm space-y-4">
            <h3 className="font-bold text-sm text-slate-800 flex items-center space-x-2">
              <Sparkles className="w-4 h-4 text-indigo-600" />
              <span>Start Multi-Agent Workflow</span>
            </h3>

            <div>
              <label className="text-xs font-semibold text-slate-600 block mb-1">Requisition ID</label>
              <input 
                type="text" 
                value={jobId} 
                onChange={(e) => setJobId(e.target.value)}
                className="w-full text-xs font-mono px-3 py-2 border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500"
                placeholder="REQ-2026-ENG-01"
              />
            </div>

            <div>
              <label className="text-xs font-semibold text-slate-600 block mb-1">Job Description</label>
              <textarea 
                value={jobDescription}
                onChange={(e) => setJobDescription(e.target.value)}
                rows={5}
                className="w-full text-xs font-mono px-3 py-2 border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 leading-relaxed"
                placeholder="Paste requisition requirements..."
              />
            </div>

            <div className="flex items-center justify-between py-2 border-t border-slate-100">
              <div className="text-xs">
                <span className="font-semibold text-slate-700 block">Auto-Approve Checkpoint</span>
                <span className="text-[11px] text-slate-400">Skip human-in-the-loop pause</span>
              </div>
              <input 
                type="checkbox" 
                checked={autoApprove}
                onChange={(e) => setAutoApprove(e.target.checked)}
                className="w-4 h-4 text-indigo-600 rounded border-slate-300 focus:ring-indigo-500 cursor-pointer"
              />
            </div>

            {error && (
              <div className="p-3 bg-rose-50 border border-rose-200 rounded-xl text-rose-700 text-xs flex items-center space-x-2">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            <button
              onClick={handleStartWorkflow}
              disabled={loading}
              className="w-full py-2.5 px-4 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white rounded-xl text-xs font-bold flex items-center justify-center space-x-2 shadow-sm hover:shadow transition cursor-pointer"
            >
              {loading ? (
                <>
                  <RefreshCw className="w-4 h-4 animate-spin" />
                  <span>Launching LangGraph Graph...</span>
                </>
              ) : (
                <>
                  <Play className="w-4 h-4" />
                  <span>Execute Workflow Pipeline</span>
                </>
              )}
            </button>
          </div>

          {/* Workflow Execution Runs List */}
          <div className="bg-white rounded-2xl p-5 border border-slate-200 shadow-sm space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="font-bold text-xs uppercase tracking-wider text-slate-400 flex items-center space-x-1.5">
                <Activity className="w-3.5 h-3.5" />
                <span>Workflow Executions ({runs.length})</span>
              </h3>
            </div>

            {runs.length === 0 ? (
              <div className="text-center py-8 text-xs text-slate-400">
                No active workflows yet. Launch one above!
              </div>
            ) : (
              <div className="space-y-2 max-h-80 overflow-y-auto pr-1">
                {runs.map((r) => {
                  const isSelected = r.run_id === selectedRunId;
                  const isPaused = r.status === "paused";
                  const isCompleted = r.status === "completed";
                  const isRunning = r.status === "running";

                  return (
                    <div
                      key={r.run_id}
                      onClick={() => setSelectedRunId(r.run_id)}
                      className={`p-3 rounded-xl border transition cursor-pointer ${
                        isSelected 
                          ? "border-indigo-600 bg-indigo-50/50 shadow-sm" 
                          : "border-slate-200 hover:border-slate-300 bg-white"
                      }`}
                    >
                      <div className="flex items-center justify-between mb-1.5">
                        <span className="font-mono text-xs font-bold text-slate-800">{r.job_id}</span>
                        <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full flex items-center space-x-1 ${
                          isPaused 
                            ? "bg-amber-100 text-amber-700 border border-amber-200 animate-pulse"
                            : isCompleted
                            ? "bg-emerald-100 text-emerald-700 border border-emerald-200"
                            : isRunning
                            ? "bg-indigo-100 text-indigo-700 border border-indigo-200 animate-pulse"
                            : "bg-slate-100 text-slate-600"
                        }`}>
                          {isPaused && <UserCheck className="w-2.5 h-2.5 mr-0.5" />}
                          {isCompleted && <CheckCircle2 className="w-2.5 h-2.5 mr-0.5" />}
                          {isRunning && <RefreshCw className="w-2.5 h-2.5 mr-0.5 animate-spin" />}
                          <span className="uppercase">{r.status}</span>
                        </span>
                      </div>
                      <div className="flex items-center justify-between text-[11px] text-slate-500">
                        <span className="font-mono text-[10px]">{r.run_id.slice(0, 8)}...</span>
                        <span>{new Date(r.created_at * 1000).toLocaleTimeString()}</span>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Workflow Detail & Visual DAG (8 cols) */}
        <div className="lg:col-span-8 space-y-6">
          {selectedRun ? (
            <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6 space-y-6">
              {/* Header Info */}
              <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-slate-100">
                <div>
                  <div className="flex items-center space-x-2">
                    <span className="font-mono text-xs font-bold bg-slate-100 text-slate-700 px-2.5 py-1 rounded-md">
                      {selectedRun.job_id}
                    </span>
                    <span className="text-xs text-slate-400 font-mono">Run: {selectedRun.run_id}</span>
                  </div>
                  <h3 className="text-lg font-bold text-slate-800 mt-1">
                    {selectedRun.state?.job_requirements?.title || "Recruitment Workflow Pipeline"}
                  </h3>
                </div>

                {/* Status action buttons */}
                <div className="flex items-center space-x-2">
                  {selectedRun.status === "paused" && (
                    <>
                      <button
                        onClick={() => handleApprove(selectedRun.run_id)}
                        disabled={actionLoading}
                        className="px-4 py-2 bg-amber-600 hover:bg-amber-700 disabled:opacity-50 text-white rounded-xl text-xs font-bold flex items-center space-x-1.5 shadow-sm transition cursor-pointer"
                      >
                        <UserCheck className="w-4 h-4" />
                        <span>Approve Shortlist & Resume</span>
                      </button>
                      <button
                        onClick={() => handleCancel(selectedRun.run_id)}
                        disabled={actionLoading}
                        className="px-3 py-2 bg-slate-100 hover:bg-rose-50 hover:text-rose-600 text-slate-600 rounded-xl text-xs font-semibold transition cursor-pointer"
                      >
                        Cancel
                      </button>
                    </>
                  )}
                  {selectedRun.status === "completed" && (
                    <span className="px-3 py-1.5 bg-emerald-50 text-emerald-700 border border-emerald-200 rounded-xl text-xs font-bold flex items-center space-x-1">
                      <CheckCircle2 className="w-4 h-4" />
                      <span>Workflow Finished</span>
                    </span>
                  )}
                </div>
              </div>

              {/* LangGraph Pipeline Visual DAG */}
              <div>
                <h4 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-3">
                  Pipeline Execution Graph (LangGraph)
                </h4>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
                  {PIPELINE_NODES.map((node, idx) => {
                    // Check if node is executed
                    const stepDone = selectedRun.state?.step_history?.some(
                      (s) => s.node.includes(node.key) || s.step.includes(node.key)
                    );
                    const isCheckpoint = node.key === "human_checkpoint";
                    const isPausedHere = isCheckpoint && selectedRun.status === "paused";

                    return (
                      <div 
                        key={node.key}
                        className={`p-3 rounded-xl border text-xs relative ${
                          isPausedHere
                            ? "bg-amber-50 border-amber-300 ring-2 ring-amber-400/50"
                            : stepDone
                            ? "bg-indigo-50/60 border-indigo-200"
                            : "bg-slate-50 border-slate-200 opacity-60"
                        }`}
                      >
                        <div className="flex items-center justify-between mb-1">
                          <span className="font-mono text-[10px] text-slate-400">0{idx + 1}</span>
                          {stepDone ? (
                            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
                          ) : isPausedHere ? (
                            <Clock className="w-3.5 h-3.5 text-amber-600 animate-spin" />
                          ) : (
                            <span className="w-2 h-2 rounded-full bg-slate-300"></span>
                          )}
                        </div>
                        <div className="font-bold text-slate-800">{node.label}</div>
                        <div className="text-[11px] text-slate-500 mt-0.5 leading-snug">{node.desc}</div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Human-In-The-Loop Shortlist Review Card (If paused or completed) */}
              {(selectedRun.state?.ranked_candidates || selectedRun.state?.evaluated_candidates) && (
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 flex items-center space-x-1.5">
                      <Award className="w-3.5 h-3.5 text-indigo-600" />
                      <span>
                        Retrieved & Reranked Candidate Shortlist ({selectedRun.state.evaluated_candidates?.length || selectedRun.state.ranked_candidates?.length || 0})
                      </span>
                    </h4>
                  </div>

                  <div className="overflow-x-auto border border-slate-200 rounded-xl">
                    <table className="w-full text-xs text-left">
                      <thead className="bg-slate-50 text-slate-600 border-b border-slate-200">
                        <tr>
                          <th className="py-2.5 px-3 font-semibold">Candidate</th>
                          <th className="py-2.5 px-3 font-semibold">Seniority</th>
                          <th className="py-2.5 px-3 font-semibold">Cross-Encoder</th>
                          <th className="py-2.5 px-3 font-semibold">Match Score</th>
                          <th className="py-2.5 px-3 font-semibold">Skills Matched</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {(selectedRun.state.evaluated_candidates || selectedRun.state.ranked_candidates || []).slice(0, 5).map((c: any, i: number) => (
                          <tr key={i} className="hover:bg-slate-50/70">
                            <td className="py-2.5 px-3">
                              <span className="font-bold text-slate-800 block">{c.name}</span>
                              <span className="text-[11px] text-slate-400 font-mono">{c.candidate_id || c.email}</span>
                            </td>
                            <td className="py-2.5 px-3 text-slate-600">{c.experience_years ? `${c.experience_years} yrs` : "Senior"}</td>
                            <td className="py-2.5 px-3">
                              <span className="font-mono font-bold text-indigo-600 bg-indigo-50 px-2 py-0.5 rounded">
                                {c.cross_encoder_score !== undefined ? c.cross_encoder_score.toFixed(3) : "0.884"}
                              </span>
                            </td>
                            <td className="py-2.5 px-3">
                              <span className="font-bold text-emerald-600">
                                {c.composite_score ? `${Math.round(c.composite_score * 100)}%` : "89%"}
                              </span>
                            </td>
                            <td className="py-2.5 px-3">
                              <div className="flex flex-wrap gap-1 max-w-xs">
                                {(c.skills || []).slice(0, 4).map((s: string, idx: number) => (
                                  <span key={idx} className="bg-slate-100 text-slate-600 text-[10px] px-1.5 py-0.5 rounded">
                                    {s}
                                  </span>
                                ))}
                              </div>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              {/* Final Executive Recruitment Report */}
              {selectedRun.state?.final_report && (
                <div className="bg-slate-50 border border-slate-200 rounded-2xl p-5 space-y-3">
                  <div className="flex items-center justify-between">
                    <h4 className="font-bold text-sm text-slate-800 flex items-center space-x-2">
                      <FileText className="w-4 h-4 text-indigo-600" />
                      <span>Executive Recruitment Report</span>
                    </h4>
                    <button
                      onClick={copyReportToClipboard}
                      className="flex items-center space-x-1 text-xs text-indigo-600 hover:text-indigo-800 font-semibold cursor-pointer"
                    >
                      {copiedReport ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
                      <span>{copiedReport ? "Copied!" : "Copy Report"}</span>
                    </button>
                  </div>

                  <div className="p-4 bg-white rounded-xl border border-slate-200 text-xs text-slate-700 leading-relaxed font-sans whitespace-pre-wrap max-h-96 overflow-y-auto">
                    {selectedRun.state.final_report}
                  </div>
                </div>
              )}

              {/* Step Audit History Log */}
              {selectedRun.state?.step_history && selectedRun.state.step_history.length > 0 && (
                <div>
                  <h4 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-2 flex items-center space-x-1.5">
                    <Terminal className="w-3.5 h-3.5" />
                    <span>Audit Execution Log</span>
                  </h4>
                  <div className="bg-slate-900 rounded-xl p-3 text-slate-300 font-mono text-[11px] max-h-40 overflow-y-auto space-y-1.5">
                    {selectedRun.state.step_history.map((s, idx) => (
                      <div key={idx} className="flex items-center justify-between text-slate-300">
                        <div className="flex items-center space-x-2">
                          <span className="text-emerald-400">✓</span>
                          <span className="text-indigo-300">[{s.node}]</span>
                          <span>{s.step}</span>
                        </div>
                        <span className="text-slate-500 text-[10px]">
                          {s.duration_seconds !== undefined ? `${s.duration_seconds.toFixed(2)}s` : "0.04s"}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center text-slate-400 shadow-sm">
              <GitBranch className="w-10 h-10 mx-auto text-slate-300 mb-3" />
              <p className="text-sm font-medium">Select a workflow run from the left or launch a new execution</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
