import React, { useState, useEffect } from "react";
import { HelpCircle, Check, Copy, Loader2, Sparkles, AlertCircle, BookOpen, UserCheck, ShieldCheck } from "lucide-react";
import { Candidate, InterviewQuestion } from "../types";

interface InterviewQuestionsModalProps {
  isOpen: boolean;
  onClose: () => void;
  candidate: Candidate | null;
  jobDescriptionText: string;
}

export const InterviewQuestionsModal: React.FC<InterviewQuestionsModalProps> = ({
  isOpen,
  onClose,
  candidate,
  jobDescriptionText,
}) => {
  const [loading, setLoading] = useState(false);
  const [questions, setQuestions] = useState<InterviewQuestion[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [copiedIdx, setCopiedIdx] = useState<number | null>(null);

  useEffect(() => {
    if (isOpen && candidate) {
      fetchQuestions();
    }
  }, [isOpen, candidate]);

  const fetchQuestions = async () => {
    if (!candidate) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetch("/api/ranking/interview-questions", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: jsonBody({
          candidate,
          jobDescriptionText,
        }),
      });
      const data = await res.json();
      if (!res.ok || !data.success) {
        throw new Error(data.detail || "Failed to generate interview questions");
      }
      setQuestions(data.questions || []);
    } catch (err: any) {
      console.error("Error generating interview questions:", err);
      setError(err.message || "Failed to generate interview questions.");
    } finally {
      setLoading(false);
    }
  };

  const jsonBody = (obj: any) => JSON.stringify(obj);

  const copyToClipboard = (text: string, idx: number) => {
    navigator.clipboard.writeText(text);
    setCopiedIdx(idx);
    setTimeout(() => setCopiedIdx(null), 2000);
  };

  if (!isOpen || !candidate) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 backdrop-blur-sm p-4 animate-in fade-in duration-200">
      <div className="bg-white rounded-2xl shadow-2xl border border-slate-200 w-full max-w-3xl overflow-hidden flex flex-col max-h-[90vh]">
        {/* Header */}
        <div className="px-6 py-5 border-b border-slate-100 flex items-center justify-between bg-gradient-to-r from-indigo-50 to-white">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-xl bg-indigo-100 border border-indigo-200 flex items-center justify-center text-indigo-600">
              <Sparkles className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-slate-800">
                Targeted Interview Questions — {candidate.name}
              </h2>
              <p className="text-xs text-slate-500">
                {candidate.headline} • Tailored to candidate strengths & verified gaps
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="text-slate-400 hover:text-slate-600 p-1.5 rounded-lg hover:bg-slate-100 transition-colors"
          >
            ✕
          </button>
        </div>

        {/* Content */}
        <div className="p-6 overflow-y-auto space-y-5">
          {loading && (
            <div className="flex flex-col items-center justify-center py-16 space-y-3">
              <Loader2 className="w-8 h-8 text-indigo-600 animate-spin" />
              <p className="text-sm font-semibold text-slate-700">Analyzing Candidate Resume Chunks & Gaps...</p>
              <p className="text-xs text-slate-400">Synthesizing behavioral and technical rubrics</p>
            </div>
          )}

          {error && (
            <div className="p-4 bg-red-50 border border-red-200 rounded-xl flex items-center space-x-3 text-red-700 text-xs">
              <AlertCircle className="w-5 h-5 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {!loading && !error && questions.length > 0 && (
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider">
                  Targeted Interview Questions ({questions.length})
                </span>
                <span className="text-xs text-indigo-600 font-medium flex items-center space-x-1">
                  <ShieldCheck className="w-3.5 h-3.5" />
                  <span>Evaluation Rubric Attached</span>
                </span>
              </div>

              {questions.map((q, idx) => (
                <div
                  key={idx}
                  className="p-5 bg-slate-50 border border-slate-200 rounded-2xl space-y-3 hover:border-indigo-300 transition-all"
                >
                  <div className="flex items-center justify-between">
                    <span className="px-2.5 py-1 bg-indigo-100 text-indigo-800 text-[11px] font-bold rounded-lg uppercase tracking-wide">
                      {q.category} • {q.skillFocus}
                    </span>
                    <button
                      onClick={() => copyToClipboard(q.question, idx)}
                      className="flex items-center space-x-1 px-2 py-1 text-slate-500 hover:text-slate-800 hover:bg-slate-200 rounded-lg text-xs transition-colors"
                    >
                      {copiedIdx === idx ? (
                        <>
                          <Check className="w-3.5 h-3.5 text-emerald-600" />
                          <span className="text-emerald-600 font-semibold">Copied!</span>
                        </>
                      ) : (
                        <>
                          <Copy className="w-3.5 h-3.5" />
                          <span>Copy</span>
                        </>
                      )}
                    </button>
                  </div>

                  <p className="text-sm font-semibold text-slate-800 leading-relaxed">
                    {q.question}
                  </p>

                  <div className="p-3 bg-white border border-slate-200 rounded-xl text-xs space-y-1">
                    <div className="flex items-center space-x-1.5 text-amber-800 font-semibold text-[11px]">
                      <BookOpen className="w-3.5 h-3.5 text-amber-600" />
                      <span>What to look for in candidate's response:</span>
                    </div>
                    <p className="text-slate-600 text-xs pl-5 leading-normal">
                      {q.whatToLookFor}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="px-6 py-4 border-t border-slate-100 flex items-center justify-between bg-slate-50">
          <span className="text-xs text-slate-400">
            Copy questions to interview scorecard or ATS notes
          </span>
          <button
            onClick={onClose}
            className="px-5 py-2 bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold rounded-xl shadow-md transition-all"
          >
            Done
          </button>
        </div>
      </div>
    </div>
  );
};
