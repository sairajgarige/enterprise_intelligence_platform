import React, { useCallback, useEffect, useState } from "react";
import { Eye, FileUp, RefreshCw, Trash2, X } from "lucide-react";
import {
  deleteDocument,
  getDocumentChunks,
  listDocuments,
  uploadDocument,
} from "../api/rag";
import { StatusBadge } from "../components/StatusBadge";
import { useAuth } from "../context/AuthContext";
import { ASSIGNABLE_ROLES } from "../types/auth";
import type { DocumentChunkItem, DocumentItem } from "../types/rag";

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export const DocumentsPage: React.FC = () => {
  const { hasPermission } = useAuth();
  const canWrite = hasPermission("documents:write");

  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [chunkSize, setChunkSize] = useState(600);
  const [chunkOverlap, setChunkOverlap] = useState(100);
  const [selectedRoles, setSelectedRoles] = useState<string[]>([]);

  const [inspectDoc, setInspectDoc] = useState<DocumentItem | null>(null);
  const [chunks, setChunks] = useState<DocumentChunkItem[]>([]);

  const loadDocs = useCallback(async () => {
    setLoading(true);
    try {
      const items = await listDocuments();
      setDocuments(items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load documents.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadDocs();
  }, [loadDocs]);

  // Auto-poll while any document is queued or processing.
  useEffect(() => {
    const hasPending = documents.some((d) => d.status === "uploaded" || d.status === "processing");
    if (!hasPending) return;
    const timer = window.setInterval(() => {
      void loadDocs();
    }, 2500);
    return () => window.clearInterval(timer);
  }, [documents, loadDocs]);

  const toggleRole = (role: string) => {
    setSelectedRoles((prev) =>
      prev.includes(role) ? prev.filter((r) => r !== role) : [...prev, role]
    );
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setError(null);
    setMessage(null);
    setUploading(true);
    try {
      const doc = await uploadDocument({
        file,
        title: title.trim() || undefined,
        allowedRoles: selectedRoles,
        chunkSize,
        chunkOverlap,
      });
      setMessage(`Uploaded "${doc.title}". Background extraction and embedding started.`);
      setFile(null);
      setTitle("");
      setSelectedRoles([]);
      await loadDocs();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (doc: DocumentItem) => {
    setError(null);
    setMessage(null);
    try {
      await deleteDocument(doc.id);
      setMessage(`Deleted "${doc.title}" and its vector chunks.`);
      if (inspectDoc?.id === doc.id) setInspectDoc(null);
      await loadDocs();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Delete failed.");
    }
  };

  const handleInspect = async (doc: DocumentItem) => {
    setError(null);
    try {
      const items = await getDocumentChunks(doc.id);
      setInspectDoc(doc);
      setChunks(items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load chunks.");
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-semibold tracking-tight text-slate-900">
            Enterprise Knowledge Base
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            Upload PDF, DOCX, TXT, CSV, or XLSX files for tenant-isolated chunking and semantic indexing.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void loadDocs()}
          disabled={loading}
          className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >
          <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}
      {message && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          {message}
        </div>
      )}

      {canWrite && (
        <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          <div className="flex items-center gap-2">
            <FileUp className="h-4 w-4 text-indigo-600" />
            <h3 className="text-sm font-semibold text-slate-900">Upload Document</h3>
          </div>
          <form onSubmit={handleUpload} className="mt-4 space-y-4">
            <div className="grid gap-4 md:grid-cols-2">
              <div>
                <label htmlFor="docFile" className="block text-xs font-medium text-slate-600">
                  File (.pdf, .docx, .txt, .csv, .xlsx)
                </label>
                <input
                  id="docFile"
                  type="file"
                  required
                  accept=".pdf,.docx,.txt,.csv,.xlsx"
                  onChange={(e) => setFile(e.target.files?.[0] ?? null)}
                  className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm file:mr-3 file:rounded-md file:border-0 file:bg-indigo-50 file:px-3 file:py-1 file:text-xs file:font-medium file:text-indigo-700"
                />
              </div>
              <div>
                <label htmlFor="docTitle" className="block text-xs font-medium text-slate-600">
                  Display title (optional)
                </label>
                <input
                  id="docTitle"
                  type="text"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="Q4 Security Policy"
                  className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div>
                <label htmlFor="chunkSize" className="block text-xs font-medium text-slate-600">
                  Chunk size (chars)
                </label>
                <input
                  id="chunkSize"
                  type="number"
                  min={100}
                  max={4000}
                  value={chunkSize}
                  onChange={(e) => setChunkSize(Number(e.target.value))}
                  className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                />
              </div>
              <div>
                <label htmlFor="chunkOverlap" className="block text-xs font-medium text-slate-600">
                  Overlap (chars)
                </label>
                <input
                  id="chunkOverlap"
                  type="number"
                  min={0}
                  max={1000}
                  value={chunkOverlap}
                  onChange={(e) => setChunkOverlap(Number(e.target.value))}
                  className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                />
              </div>
              <div className="sm:col-span-2">
                <span className="block text-xs font-medium text-slate-600">
                  Restrict to roles (leave unchecked for entire organization)
                </span>
                <div className="mt-1.5 flex flex-wrap gap-2">
                  {ASSIGNABLE_ROLES.map((r) => (
                    <label
                      key={r.value}
                      className={`inline-flex cursor-pointer items-center gap-1.5 rounded-md border px-2 py-1 text-xs ${
                        selectedRoles.includes(r.value)
                          ? "border-indigo-500 bg-indigo-50 text-indigo-700"
                          : "border-slate-200 bg-slate-50 text-slate-600"
                      }`}
                    >
                      <input
                        type="checkbox"
                        className="sr-only"
                        checked={selectedRoles.includes(r.value)}
                        onChange={() => toggleRole(r.value)}
                      />
                      {r.label}
                    </label>
                  ))}
                </div>
              </div>
            </div>

            <button
              type="submit"
              disabled={!file || uploading}
              className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {uploading ? "Uploading & queuing…" : "Upload & Index"}
            </button>
          </form>
        </section>
      )}

      <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="border-b border-slate-100 px-6 py-4">
          <h3 className="text-sm font-semibold text-slate-900">
            Authorized Documents ({documents.length})
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-200 text-sm">
            <thead className="bg-slate-50 text-left text-xs font-medium uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-5 py-3">Document</th>
                <th className="px-5 py-3">Size</th>
                <th className="px-5 py-3">Chunks</th>
                <th className="px-5 py-3">Access</th>
                <th className="px-5 py-3">Status</th>
                <th className="px-5 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {documents.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-5 py-10 text-center text-xs text-slate-500">
                    No documents indexed yet. Upload a supported file above to enable RAG answers.
                  </td>
                </tr>
              ) : (
                documents.map((doc) => (
                  <tr key={doc.id}>
                    <td className="px-5 py-3.5">
                      <p className="font-medium text-slate-900">{doc.title}</p>
                      <p className="font-mono text-xs text-slate-500">{doc.filename}</p>
                      {doc.error_message && (
                        <p className="mt-1 text-xs text-rose-600">{doc.error_message}</p>
                      )}
                    </td>
                    <td className="whitespace-nowrap px-5 py-3.5 text-xs text-slate-600">
                      {formatBytes(doc.size_bytes)}
                    </td>
                    <td className="px-5 py-3.5 text-xs font-medium text-slate-700 tabular-nums">
                      {doc.chunk_count}
                    </td>
                    <td className="px-5 py-3.5 text-xs text-slate-600">
                      {doc.allowed_roles.length === 0
                        ? "All org roles"
                        : doc.allowed_roles.join(", ")}
                    </td>
                    <td className="px-5 py-3.5">
                      <StatusBadge status={doc.status} />
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <div className="inline-flex items-center gap-2">
                        {doc.status === "indexed" && (
                          <button
                            type="button"
                            onClick={() => void handleInspect(doc)}
                            className="inline-flex items-center gap-1 rounded px-2 py-1 text-xs font-medium text-indigo-600 hover:bg-indigo-50"
                          >
                            <Eye className="h-3.5 w-3.5" />
                            Chunks
                          </button>
                        )}
                        {canWrite && (
                          <button
                            type="button"
                            onClick={() => void handleDelete(doc)}
                            className="inline-flex items-center gap-1 rounded px-2 py-1 text-xs font-medium text-rose-600 hover:bg-rose-50"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                            Delete
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>

      {inspectDoc && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="flex max-h-[85vh] w-full max-w-3xl flex-col overflow-hidden rounded-xl bg-white shadow-xl">
            <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
              <div>
                <h3 className="text-sm font-semibold text-slate-900">
                  Chunks — {inspectDoc.title}
                </h3>
                <p className="text-xs text-slate-500">{chunks.length} indexed chunk(s)</p>
              </div>
              <button
                type="button"
                onClick={() => setInspectDoc(null)}
                className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="flex-1 space-y-3 overflow-y-auto p-6">
              {chunks.map((c) => (
                <div
                  key={c.id}
                  className="rounded-lg border border-slate-200 bg-slate-50 p-3.5 text-xs"
                >
                  <div className="mb-1.5 flex items-center justify-between font-mono text-[11px] text-slate-500">
                    <span>
                      Chunk #{c.chunk_index} • {c.token_count} tokens
                    </span>
                    <span>{c.has_embedding ? c.embedding_model : "No embedding"}</span>
                  </div>
                  <p className="whitespace-pre-wrap text-slate-800">{c.content}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
