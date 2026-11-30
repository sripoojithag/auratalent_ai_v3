import React, { useState, useRef } from "react";
import { Upload, FileText, CheckCircle2, AlertCircle, Loader2, Sparkles, User, Database, FileSpreadsheet } from "lucide-react";

interface UploadedCandidateResult {
  candidateId: string;
  resumeId: string;
  fullName: string;
  headline: string;
  totalExperienceYears: number;
  extractedSkillsCount: number;
  chunksCount: number;
  totalPages: number;
  status: "completed" | "failed";
  error?: string;
}

interface ResumeUploadModalProps {
  isOpen: boolean;
  onClose: () => void;
  onUploadSuccess: () => void;
}

const ALLOWED_EXTS = [".pdf", ".docx", ".txt", ".md", ".png", ".jpg", ".jpeg"];

function isAllowedFile(name: string): boolean {
  const n = name.toLowerCase();
  return ALLOWED_EXTS.some(ext => n.endsWith(ext));
}

export const ResumeUploadModal: React.FC<ResumeUploadModalProps> = ({ isOpen, onClose, onUploadSuccess }) => {
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  const [isSeeding, setIsSeeding] = useState(false);
  const [seedMessage, setSeedMessage] = useState<string | null>(null);
  const [uploadResults, setUploadResults] = useState<UploadedCandidateResult[]>([]);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  if (!isOpen) return null;

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      const files = Array.from(e.target.files).filter(f => isAllowedFile(f.name));
      setSelectedFiles(files);
      setUploadResults([]);
      setUploadError(null);
      setSeedMessage(null);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    if (e.dataTransfer.files) {
      const files = Array.from(e.dataTransfer.files).filter(f => isAllowedFile(f.name));
      setSelectedFiles(files);
      setUploadResults([]);
      setUploadError(null);
      setSeedMessage(null);
    }
  };

  const handleUpload = async () => {
    if (selectedFiles.length === 0) return;
    setIsUploading(true);
    setUploadError(null);
    setSeedMessage(null);

    const formData = new FormData();
    selectedFiles.forEach((file: File) => {
      formData.append("resumes", file);
    });

    try {
      const response = await fetch("/api/resumes/upload", {
        method: "POST",
        body: formData,
      });

      const data = await response.json();
      if (!response.ok || !data.success) {
        throw new Error(data.detail || data.errors?.[0]?.error || "Upload failed");
      }

      setUploadResults(data.results || []);
      onUploadSuccess();
    } catch (err: any) {
      console.error("Resume ingestion error:", err);
      setUploadError(err.message || "Failed to process resume files");
    } finally {
      setIsUploading(false);
    }
  };

  const handleSeedDemoPool = async () => {
    setIsSeeding(true);
    setUploadError(null);
    setSeedMessage(null);

    try {
      const res = await fetch("/api/candidates/seed-demo", {
        method: "POST",
      });
      const data = await res.json();
      if (!res.ok || !data.success) {
        throw new Error(data.detail || "Failed to seed demo candidate pool");
      }
      setSeedMessage(data.message || `Successfully seeded ${data.seededCount} diverse candidates.`);
      onUploadSuccess();
    } catch (err: any) {
      console.error("Demo seeding error:", err);
      setUploadError(err.message || "Failed to seed demo candidates");
    } finally {
      setIsSeeding(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 backdrop-blur-sm p-4 animate-in fade-in duration-200">
      <div className="bg-white rounded-2xl shadow-2xl border border-slate-200 w-full max-w-2xl overflow-hidden flex flex-col max-h-[90vh]">
        {/* Header */}
        <div className="px-6 py-5 border-b border-slate-100 flex items-center justify-between bg-gradient-to-r from-slate-50 to-white">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-xl bg-blue-50 border border-blue-200 flex items-center justify-center text-blue-600">
              <Upload className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-slate-800">Resume Ingestion & Candidate Pool</h2>
              <p className="text-xs text-slate-500">Supports PDF, Word (.docx), and plain text (.txt, .md) with pgvector indexing</p>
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
          {/* Demo Seed Banner */}
          <div className="p-4 rounded-xl bg-indigo-50/70 border border-indigo-100 flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <Sparkles className="w-5 h-5 text-indigo-600 shrink-0" />
              <div>
                <h4 className="text-sm font-semibold text-indigo-900">Need immediate benchmark candidates?</h4>
                <p className="text-xs text-indigo-700">Seed 5 realistic engineering candidates (ML Lead, Frontend Architect, Backend Lead, NLP Scientist, DevOps) with 768-d embeddings.</p>
              </div>
            </div>
            <button
              onClick={handleSeedDemoPool}
              disabled={isSeeding || isUploading}
              className="px-3.5 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold rounded-lg shadow-sm transition-all disabled:opacity-50 shrink-0 flex items-center space-x-1.5"
            >
              {isSeeding ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Database className="w-3.5 h-3.5" />}
              <span>{isSeeding ? "Seeding..." : "Seed Demo Pool"}</span>
            </button>
          </div>

          {seedMessage && (
            <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-xl flex items-center space-x-2 text-emerald-800 text-xs">
              <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
              <span>{seedMessage}</span>
            </div>
          )}

          {/* Drag & Drop Upload Zone */}
          <div
            onDragOver={(e) => e.preventDefault()}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
            className="border-2 border-dashed border-slate-300 hover:border-blue-500 hover:bg-blue-50/40 rounded-xl p-8 text-center cursor-pointer transition-all flex flex-col items-center justify-center space-y-3 group"
          >
            <input
              type="file"
              ref={fileInputRef}
              onChange={handleFileChange}
              multiple
              accept=".pdf,.docx,.txt,.md,.png,.jpg,.jpeg"
              className="hidden"
            />
            <div className="w-12 h-12 rounded-full bg-slate-100 group-hover:bg-blue-100 group-hover:text-blue-600 text-slate-500 flex items-center justify-center transition-colors">
              <Upload className="w-6 h-6" />
            </div>
            <div>
              <p className="text-sm font-semibold text-slate-700">
                Click to browse or drag and drop candidate resumes
              </p>
              <p className="text-xs text-slate-400 mt-1">
                Accepted: .pdf, .docx, .txt, .md, .png, .jpg (Auto-OCR enabled)
              </p>
            </div>
          </div>

          {/* Selected Files List */}
          {selectedFiles.length > 0 && (
            <div className="space-y-2">
              <div className="flex items-center justify-between text-xs font-medium text-slate-600">
                <span>Selected Files ({selectedFiles.length})</span>
                <button
                  onClick={() => setSelectedFiles([])}
                  className="text-red-500 hover:text-red-700"
                >
                  Clear all
                </button>
              </div>
              <div className="max-h-36 overflow-y-auto space-y-1.5 pr-1">
                {selectedFiles.map((file, idx) => (
                  <div
                    key={idx}
                    className="flex items-center justify-between px-3 py-2 bg-slate-50 border border-slate-200 rounded-lg text-xs"
                  >
                    <div className="flex items-center space-x-2 truncate">
                      <FileText className="w-4 h-4 text-blue-500 shrink-0" />
                      <span className="truncate font-medium text-slate-700">{file.name}</span>
                    </div>
                    <span className="text-slate-400 text-[11px] shrink-0 ml-2">
                      {(file.size / 1024).toFixed(1)} KB
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Error message */}
          {uploadError && (
            <div className="p-3 bg-red-50 border border-red-200 rounded-xl flex items-center space-x-2 text-red-700 text-xs">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{uploadError}</span>
            </div>
          )}

          {/* Results Summary */}
          {uploadResults.length > 0 && (
            <div className="space-y-2 pt-2 border-t border-slate-100">
              <div className="text-xs font-semibold text-slate-700 flex items-center space-x-1">
                <CheckCircle2 className="w-4 h-4 text-emerald-500" />
                <span>Successfully Ingested ({uploadResults.length})</span>
              </div>
              <div className="max-h-48 overflow-y-auto space-y-2 pr-1">
                {uploadResults.map((res, i) => (
                  <div key={i} className="p-3 bg-slate-50 border border-slate-200 rounded-xl space-y-1">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-bold text-slate-800">{res.fullName}</span>
                      <span className="text-emerald-600 font-semibold">{res.extractedSkillsCount} skills parsed</span>
                    </div>
                    <div className="text-[11px] text-slate-500">{res.headline} • {res.totalExperienceYears} yrs experience</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="px-6 py-4 border-t border-slate-100 flex items-center justify-between bg-slate-50">
          <span className="text-xs text-slate-400">
            {selectedFiles.length} file{selectedFiles.length === 1 ? "" : "s"} selected
          </span>
          <div className="flex items-center space-x-3">
            <button
              onClick={onClose}
              className="px-4 py-2 border border-slate-300 hover:bg-white text-slate-700 text-xs font-semibold rounded-xl transition-colors"
            >
              Close
            </button>
            <button
              onClick={handleUpload}
              disabled={selectedFiles.length === 0 || isUploading}
              className="px-5 py-2 bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold rounded-xl shadow-md transition-all disabled:opacity-50 flex items-center space-x-1.5"
            >
              {isUploading ? (
                <>
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  <span>Ingesting & Embedding...</span>
                </>
              ) : (
                <>
                  <Upload className="w-3.5 h-3.5" />
                  <span>Start Ingestion</span>
                </>
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
