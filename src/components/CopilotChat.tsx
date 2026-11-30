import { useState, useRef, useEffect } from "react";
import {
  Send,
  Sparkles,
  User,
  ChevronDown,
  ChevronUp,
  Bot,
  FileText,
  Clock,
} from "lucide-react";

interface Citation {
  ref_id: string;
  candidate_id: string;
  candidate_name: string;
  chunk_id: string;
  section_name: string;
  page_number: number;
  snippet: string;
}

interface Message {
  id: string;
  sender: "user" | "copilot";
  text: string;
  intent?: string;
  citations?: Citation[];
  candidates?: Array<{ candidate_id: string; name: string; headline: string }>;
  provider?: string;
  latencyMs?: number;
  timestamp: string;
}

interface CopilotChatProps {
  jobDescription?: string;
}

export function CopilotChat({ jobDescription }: CopilotChatProps) {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: "welcome",
      sender: "copilot",
      text: "Hello! I am your AuraTalent Recruiter Copilot. Ask me anything about candidates in the database, compare profiles, check skill gaps, or find specific technical expertise grounded in resume evidence.",
      timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [conversationId] = useState(() => `conv_${Math.random().toString(36).substring(2, 9)}`);
  const [expandedCitation, setExpandedCitation] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const SUGGESTED_QUERIES = [
    "Find candidates with PyTorch and distributed training experience",
    "Which candidates have worked with FastAPI and PostgreSQL?",
    "Compare the top two candidates for this requisition",
    "What core skills are missing from shortlisted candidates?",
  ];

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const handleSend = async (queryText?: string) => {
    const textToSend = (queryText || input).trim();
    if (!textToSend || loading) return;

    const userMsg: Message = {
      id: `usr_${Date.now()}`,
      sender: "user",
      text: textToSend,
      timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    };

    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoading(true);

    try {
      const res = await fetch("/api/copilot/query", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          query: textToSend,
          conversationId,
          jobDescriptionContext: jobDescription,
        }),
      });

      const contentType = res.headers.get("content-type");
      if (!res.ok || !contentType || !contentType.includes("application/json")) {
        throw new Error(`Server returned status ${res.status}. The backend may be starting up.`);
      }

      const data = await res.json();
      const botMsg: Message = {
        id: `bot_${Date.now()}`,
        sender: "copilot",
        text: data.answer || "No response received.",
        intent: data.intent,
        citations: data.evidence_citations || [],
        candidates: data.referenced_candidates || [],
        provider: data.provider_used,
        latencyMs: data.latency_ms,
        timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      };

      setMessages((prev) => [...prev, botMsg]);
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        {
          id: `err_${Date.now()}`,
          sender: "copilot",
          text: `Error connecting to Copilot: ${err.message || "Please check backend status."}`,
          timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-[750px] bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
      {/* Copilot Header */}
      <div className="p-4 px-6 border-b border-slate-200 bg-gradient-to-r from-slate-50 via-indigo-50/30 to-white flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <div className="w-10 h-10 rounded-xl bg-indigo-600 text-white flex items-center justify-center shadow-md shadow-indigo-600/20">
            <Bot className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <h3 className="font-bold text-sm text-slate-900">AuraTalent Recruiter Copilot</h3>
              <span className="text-[10px] bg-emerald-100 text-emerald-800 font-bold px-2 py-0.5 rounded-full flex items-center gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse"></span>
                RAG Grounded
              </span>
            </div>
            <p className="text-xs text-slate-500">
              Conversational talent discovery with evidence-based resume citations
            </p>
          </div>
        </div>

        <div className="flex items-center space-x-2 text-xs text-slate-500">
          <span className="font-mono text-[10px] bg-slate-100 text-slate-600 px-2 py-1 rounded-md border border-slate-200">
            Session: {conversationId.slice(0, 10)}
          </span>
        </div>
      </div>

      {/* Suggested Quick Queries */}
      <div className="px-6 py-2.5 bg-slate-50 border-b border-slate-100 flex items-center gap-2 overflow-x-auto no-scrollbar">
        <span className="text-[11px] font-bold text-slate-500 flex items-center gap-1 shrink-0">
          <Sparkles className="w-3 h-3 text-indigo-600" /> Prompts:
        </span>
        {SUGGESTED_QUERIES.map((q, idx) => (
          <button
            key={idx}
            onClick={() => handleSend(q)}
            disabled={loading}
            className="text-[11px] bg-white hover:bg-indigo-50 hover:text-indigo-700 text-slate-600 border border-slate-200 px-3 py-1 rounded-full whitespace-nowrap transition cursor-pointer shrink-0 disabled:opacity-50"
          >
            {q}
          </button>
        ))}
      </div>

      {/* Messages Scroll Area */}
      <div className="flex-1 overflow-y-auto p-6 space-y-5 bg-slate-50/40">
        {messages.map((m) => (
          <div
            key={m.id}
            className={`flex flex-col ${m.sender === "user" ? "items-end" : "items-start"}`}
          >
            <div
              className={`max-w-[85%] rounded-2xl p-4 shadow-sm text-xs leading-relaxed ${
                m.sender === "user"
                  ? "bg-indigo-600 text-white rounded-br-none"
                  : "bg-white text-slate-800 border border-slate-200/90 rounded-bl-none space-y-3"
              }`}
            >
              {/* Sender label & meta */}
              <div className="flex items-center justify-between text-[10px] opacity-75 mb-1 gap-4 font-mono">
                <span className="font-bold flex items-center gap-1">
                  {m.sender === "user" ? (
                    <>
                      <User className="w-3 h-3" /> Recruiter
                    </>
                  ) : (
                    <>
                      <Bot className="w-3 h-3 text-indigo-600" /> Copilot
                      {m.provider && <span className="text-slate-400">({m.provider})</span>}
                    </>
                  )}
                </span>
                <span>{m.timestamp}</span>
              </div>

              {/* Message text with whitespace formatting */}
              <div className="whitespace-pre-wrap">{m.text}</div>

              {/* Referenced Candidate Cards (if returned) */}
              {m.candidates && m.candidates.length > 0 && (
                <div className="pt-2 border-t border-slate-100 flex flex-wrap gap-2">
                  {m.candidates.map((c) => (
                    <div
                      key={c.candidate_id}
                      className="bg-indigo-50/80 border border-indigo-100 rounded-lg p-2 text-[11px] flex items-center space-x-2"
                    >
                      <User className="w-3.5 h-3.5 text-indigo-600" />
                      <div>
                        <p className="font-bold text-slate-900">{c.name}</p>
                        <p className="text-[10px] text-indigo-700">{c.headline}</p>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {/* Grounded Evidence Citations */}
              {m.citations && m.citations.length > 0 && (
                <div className="pt-2 border-t border-slate-100 space-y-1.5">
                  <div className="flex items-center justify-between text-[10px] font-bold uppercase tracking-wider text-slate-400">
                    <span className="flex items-center gap-1">
                      <FileText className="w-3 h-3 text-indigo-600" /> Resume Evidence Citations ({m.citations.length})
                    </span>
                    {m.latencyMs && (
                      <span className="font-mono text-slate-400 flex items-center gap-0.5">
                        <Clock className="w-2.5 h-2.5" /> {m.latencyMs}ms
                      </span>
                    )}
                  </div>
                  <div className="space-y-1">
                    {m.citations.map((c) => {
                      const isExpanded = expandedCitation === c.chunk_id;
                      return (
                        <div
                          key={c.chunk_id}
                          className="bg-slate-50 border border-slate-200 rounded-lg p-2 text-[11px]"
                        >
                          <div
                            onClick={() => setExpandedCitation(isExpanded ? null : c.chunk_id)}
                            className="flex items-center justify-between cursor-pointer font-medium text-slate-700 hover:text-indigo-600"
                          >
                            <span className="font-bold text-indigo-700">
                              [{c.ref_id}] {c.candidate_name} — {c.section_name} (Page {c.page_number})
                            </span>
                            {isExpanded ? (
                              <ChevronUp className="w-3.5 h-3.5 text-slate-400" />
                            ) : (
                              <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
                            )}
                          </div>
                          {isExpanded && (
                            <p className="mt-1.5 text-[10px] text-slate-600 italic bg-white p-2 rounded border border-slate-100">
                              "{c.snippet}"
                            </p>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}
            </div>
          </div>
        ))}

        {loading && (
          <div className="flex items-center space-x-2 text-xs text-indigo-600 font-semibold p-3 bg-white rounded-xl border border-indigo-100 max-w-sm animate-pulse">
            <Sparkles className="w-4 h-4 animate-spin text-indigo-600" />
            <span>Retrieving resume chunks & Cross-Encoder evidence...</span>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input Bar */}
      <div className="p-4 bg-white border-t border-slate-200">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleSend();
          }}
          className="flex items-center space-x-2"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about candidate backgrounds, compare technical stacks, missing skills..."
            disabled={loading}
            className="flex-1 bg-slate-50 border border-slate-200 rounded-xl px-4 py-2.5 text-xs text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 focus:border-indigo-500 transition"
          />
          <button
            type="submit"
            disabled={!input.trim() || loading}
            className="bg-indigo-600 hover:bg-indigo-500 disabled:bg-slate-200 disabled:text-slate-400 text-white font-bold p-2.5 rounded-xl transition cursor-pointer shadow-sm shadow-indigo-600/20"
          >
            <Send className="w-4 h-4" />
          </button>
        </form>
      </div>
    </div>
  );
}
