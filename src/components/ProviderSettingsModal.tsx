import React, { useState, useEffect } from "react";
import { 
  Cpu, 
  Zap, 
  Server, 
  ShieldCheck, 
  RefreshCw, 
  CheckCircle2, 
  AlertTriangle, 
  X, 
  Activity, 
  Clock
} from "lucide-react";

interface ProviderSettingsModalProps {
  isOpen: boolean;
  onClose: () => void;
}

interface ProviderStatusData {
  current_provider: string;
  fallback_provider: string;
  auto_fallback_enabled: boolean;
  gemini: {
    available: boolean;
    model: string;
    embedding_model: string;
    embedding_dim: number;
    latency_ms: number;
    status: string;
  };
  ollama: {
    available: boolean;
    base_url: string;
    model: string;
    embedding_model: string;
    status: string;
  };
  failover_events: Array<{
    timestamp: number;
    from_provider: string;
    to_provider: string;
    reason: string;
  }>;
}

export const ProviderSettingsModal: React.FC<ProviderSettingsModalProps> = ({ isOpen, onClose }) => {
  const [data, setData] = useState<ProviderStatusData | null>(null);
  const [loading, setLoading] = useState(false);
  const [switching, setSwitching] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const fetchStatus = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch("/api/providers/status");
      const contentType = res.headers.get("content-type");
      if (res.ok && contentType && contentType.includes("application/json")) {
        const json = await res.json();
        if (json.success && json.data) {
          setData(json.data);
        } else {
          setError(json.detail || "Failed to load provider status");
        }
      } else {
        setError("Provider service is warming up...");
      }
    } catch (err: any) {
      setError(err.message || "Network error fetching provider status");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (isOpen) {
      fetchStatus();
    }
  }, [isOpen]);

  const handleSwitchProvider = async (target: "gemini" | "ollama") => {
    if (data?.current_provider === target) return;
    setSwitching(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const res = await fetch("/api/providers/select", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          provider: target,
          fallbackProvider: target === "gemini" ? "ollama" : "gemini",
          enableAutoFallback: true,
        }),
      });
      const contentType = res.headers.get("content-type");
      if (res.ok && contentType && contentType.includes("application/json")) {
        const json = await res.json();
        if (json.success) {
          setSuccessMsg(`Switched active provider to ${target.toUpperCase()}`);
          await fetchStatus();
        } else {
          setError(json.detail || "Failed to switch provider");
        }
      } else {
        setError(`Service is warming up (${res.status}).`);
      }
    } catch (err: any) {
      setError(err.message || "Error switching provider");
    } finally {
      setSwitching(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4 overflow-y-auto">
      <div className="bg-white rounded-2xl shadow-2xl border border-slate-200 w-full max-w-2xl max-h-[90vh] flex flex-col overflow-hidden animate-fadeIn">
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-100 bg-slate-50">
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-indigo-100 rounded-xl text-indigo-600">
              <Cpu className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-800">Model Provider & Inference Architecture</h2>
              <p className="text-xs text-slate-500">Gemini Cloud Primary with Local Ollama Fallback & Failover</p>
            </div>
          </div>
          <button 
            onClick={onClose}
            className="p-1.5 rounded-lg text-slate-400 hover:text-slate-600 hover:bg-slate-200/50 transition cursor-pointer"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="p-6 overflow-y-auto space-y-6">
          {error && (
            <div className="flex items-center space-x-2 bg-rose-50 border border-rose-200 text-rose-700 px-4 py-3 rounded-xl text-xs">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}
          {successMsg && (
            <div className="flex items-center space-x-2 bg-emerald-50 border border-emerald-200 text-emerald-700 px-4 py-3 rounded-xl text-xs">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>{successMsg}</span>
            </div>
          )}

          {/* Active Provider Switcher Cards */}
          <div>
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400">Active Inference Engine</h3>
              <button 
                onClick={fetchStatus} 
                disabled={loading}
                className="flex items-center space-x-1 text-xs text-indigo-600 hover:text-indigo-800 font-medium cursor-pointer"
              >
                <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
                <span>Refresh Status</span>
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Gemini Provider */}
              <div 
                onClick={() => handleSwitchProvider("gemini")}
                className={`p-4 rounded-xl border-2 transition-all cursor-pointer relative ${
                  data?.current_provider === "gemini" 
                    ? "border-indigo-600 bg-indigo-50/40 shadow-sm" 
                    : "border-slate-200 hover:border-slate-300 bg-white"
                }`}
              >
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center space-x-2">
                    <Zap className="w-5 h-5 text-amber-500" />
                    <span className="font-bold text-slate-800 text-sm">Google Gemini</span>
                  </div>
                  {data?.current_provider === "gemini" ? (
                    <span className="text-[10px] font-bold bg-indigo-600 text-white px-2 py-0.5 rounded-full flex items-center">
                      <CheckCircle2 className="w-3 h-3 mr-1" /> Active
                    </span>
                  ) : (
                    <span className="text-[10px] text-slate-400 font-medium">{switching ? "Switching..." : "Click to Activate"}</span>
                  )}
                </div>
                <p className="text-xs text-slate-500 mb-3">Cloud production model with fast multi-token throughput and 768-d embeddings.</p>
                <div className="space-y-1 text-[11px] text-slate-600 font-mono bg-white/80 p-2.5 rounded-lg border border-slate-100">
                  <div className="flex justify-between">
                    <span className="text-slate-400">Chat Model:</span>
                    <span className="font-semibold text-slate-700">{data?.gemini.model || "gemini-2.5-flash"}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Embedding:</span>
                    <span className="font-semibold text-slate-700">{data?.gemini.embedding_model || "gemini-embedding-2-preview"}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Dimensions:</span>
                    <span className="font-semibold text-slate-700">768-d</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Status:</span>
                    <span className={data?.gemini.available ? "text-emerald-600 font-semibold" : "text-amber-600 font-semibold"}>
                      {data?.gemini.available ? "Operational" : "Heuristic fallback"}
                    </span>
                  </div>
                </div>
              </div>

              {/* Ollama Local Provider */}
              <div 
                onClick={() => handleSwitchProvider("ollama")}
                className={`p-4 rounded-xl border-2 transition-all cursor-pointer relative ${
                  data?.current_provider === "ollama" 
                    ? "border-indigo-600 bg-indigo-50/40 shadow-sm" 
                    : "border-slate-200 hover:border-slate-300 bg-white"
                }`}
              >
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center space-x-2">
                    <Server className="w-5 h-5 text-emerald-600" />
                    <span className="font-bold text-slate-800 text-sm">Ollama Local</span>
                  </div>
                  {data?.current_provider === "ollama" ? (
                    <span className="text-[10px] font-bold bg-indigo-600 text-white px-2 py-0.5 rounded-full flex items-center">
                      <CheckCircle2 className="w-3 h-3 mr-1" /> Active
                    </span>
                  ) : (
                    <span className="text-[10px] text-slate-400 font-medium">{switching ? "Switching..." : "Click to Activate"}</span>
                  )}
                </div>
                <p className="text-xs text-slate-500 mb-3">Self-hosted on-premises LLM for zero-external egress and air-gapped environments.</p>
                <div className="space-y-1 text-[11px] text-slate-600 font-mono bg-white/80 p-2.5 rounded-lg border border-slate-100">
                  <div className="flex justify-between">
                    <span className="text-slate-400">Base URL:</span>
                    <span className="font-semibold text-slate-700 truncate max-w-[140px]">{data?.ollama.base_url || "http://localhost:11434"}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Chat Model:</span>
                    <span className="font-semibold text-slate-700">{data?.ollama.model || "llama3"}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Embedding:</span>
                    <span className="font-semibold text-slate-700">{data?.ollama.embedding_model || "nomic-embed-text"}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Status:</span>
                    <span className={data?.ollama.available ? "text-emerald-600 font-semibold" : "text-slate-400 font-semibold"}>
                      {data?.ollama.available ? "Online" : "Standby (Local daemon)"}
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Failover & Resilience Architecture */}
          <div className="bg-slate-50 rounded-xl p-4 border border-slate-200">
            <h4 className="text-xs font-bold text-slate-700 uppercase tracking-wider mb-2 flex items-center">
              <ShieldCheck className="w-4 h-4 text-indigo-600 mr-1.5" />
              High Availability & Failover Policy
            </h4>
            <div className="text-xs text-slate-600 space-y-2">
              <div className="flex items-center justify-between py-1 border-b border-slate-200">
                <span>Automatic Failover on Quota/Timeout:</span>
                <span className="font-semibold text-emerald-600 flex items-center">
                  <span className="w-2 h-2 rounded-full bg-emerald-500 mr-1.5 animate-pulse"></span>
                  Enabled
                </span>
              </div>
              <div className="flex items-center justify-between py-1 border-b border-slate-200">
                <span>Vector Space Isolation:</span>
                <span className="font-semibold text-slate-700">Enforced (Never cross-compares different embeddings)</span>
              </div>
              <div className="flex items-center justify-between py-1">
                <span>Reranking Engine:</span>
                <span className="font-semibold text-indigo-600 font-mono">ms-marco-MiniLM-L-6-v2 (Dedicated CPU)</span>
              </div>
            </div>
          </div>

          {/* Failover Events Log */}
          <div>
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-2 flex items-center">
              <Activity className="w-3.5 h-3.5 text-slate-500 mr-1.5" />
              Recent Failover & Routing Events
            </h4>
            {data?.failover_events && data.failover_events.length > 0 ? (
              <div className="space-y-2 max-h-36 overflow-y-auto pr-1">
                {data.failover_events.slice().reverse().map((evt, idx) => (
                  <div key={idx} className="bg-white p-2.5 rounded-lg border border-slate-200 text-xs flex items-center justify-between">
                    <div className="flex items-center space-x-2">
                      <Clock className="w-3.5 h-3.5 text-slate-400" />
                      <span className="font-mono text-slate-500">{new Date(evt.timestamp * 1000).toLocaleTimeString()}</span>
                      <span className="font-medium text-slate-700">{evt.from_provider} → {evt.to_provider}</span>
                    </div>
                    <span className="text-[11px] text-slate-500 italic max-w-xs truncate">{evt.reason}</span>
                  </div>
                ))}
              </div>
            ) : (
              <div className="bg-white p-4 rounded-lg border border-slate-200 text-center text-xs text-slate-400">
                No failover events recorded. All requests dispatched through primary provider.
              </div>
            )}
          </div>
        </div>

        {/* Footer */}
        <div className="px-6 py-3 bg-slate-50 border-t border-slate-100 flex justify-end">
          <button
            onClick={onClose}
            className="px-4 py-2 bg-slate-800 hover:bg-slate-900 text-white rounded-xl text-xs font-semibold cursor-pointer transition"
          >
            Done
          </button>
        </div>
      </div>
    </div>
  );
};
