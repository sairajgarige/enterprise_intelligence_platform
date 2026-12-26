import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Eye, FileText, FileUp, RefreshCw, Search, Trash2, UploadCloud } from "lucide-react";
import {
  deleteDocument,
  getDocumentChunks,
  listDocuments,
  uploadDocument,
} from "../api/rag";
import { StatusBadge } from "../components/StatusBadge";
import { Button, EmptyState, Modal, PageHeader } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { ASSIGNABLE_ROLES } from "../types/auth";
import type { DocumentChunkItem, DocumentItem } from "../types/rag";

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export const DocumentsPage: React.FC = () => {
  const { hasPermission } = useAuth();
  const { notify } = useToast();
  const canWrite = hasPermission("documents:write");

  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [dragActive, setDragActive] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [chunkSize, setChunkSize] = useState(600);
  const [chunkOverlap, setChunkOverlap] = useState(100);
  const [selectedRoles, setSelectedRoles] = useState<string[]>([]);
  const fileInputRef = useRef<HTMLInputElement>(null);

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

  useEffect(() => {
    const hasPending = documents.some((d) => d.status === "uploaded" || d.status === "processing");
    if (!hasPending) return;
    const timer = window.setInterval(() => {
      void loadDocs();
    }, 2500);
    return () => window.clearInterval(timer);
  }, [documents, loadDocs]);

  const filteredDocs = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return documents.filter((d) => {
      const matchesQ =
        !q ||
        d.title.toLowerCase().includes(q) ||
        d.filename.toLowerCase().includes(q);
      const matchesStatus = !statusFilter || d.status === statusFilter;
      return matchesQ && matchesStatus;
    });
  }, [documents, searchQuery, statusFilter]);

  const toggleRole = (role: string) => {
    setSelectedRoles((prev) =>
      prev.includes(role) ? prev.filter((r) => r !== role) : [...prev, role]
    );
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragActive(false);
    const dropped = e.dataTransfer.files?.[0];
    if (dropped) setFile(dropped);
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
      notify({ title: "Document queued", description: doc.title, variant: "success" });
      setFile(null);
      setTitle("");
      setSelectedRoles([]);
      if (fileInputRef.current) fileInputRef.current.value = "";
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
      notify({ title: "Document deleted", description: doc.title, variant: "info" });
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
      <PageHeader
        eyebrow="Workspace • RAG Knowledge Base"
        title="Knowledge Intelligence"
        description="Upload PDF, DOCX, TXT, CSV, or XLSX files for tenant-isolated chunking, embedding generation, and RBAC-enforced retrieval."
        actions={
          <Button
            variant="secondary"
            onClick={() => void loadDocs()}
            loading={loading}
            icon={<RefreshCw className="h-3.5 w-3.5" />}
          >
            Refresh
          </Button>
        }
      />

      {error && <div className="eip-alert-error">{error}</div>}
      {message && <div className="eip-alert-success">{message}</div>}

      {canWrite && (
        <section className="eip-panel p-6">
          <div className="mb-4 flex items-center gap-2">
            <FileUp className="h-4 w-4 text-violet-400" />
            <h3 className="text-sm font-semibold text-ink-primary">Ingest New Document</h3>
          </div>

          <form onSubmit={handleUpload} className="space-y-4">
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragActive(true);
              }}
              onDragLeave={() => setDragActive(false)}
              onDrop={handleDrop}
              onClick={() => fileInputRef.current?.click()}
              className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed px-6 py-7 text-center transition ${
                dragActive
                  ? "border-violet-400 bg-violet-500/10"
                  : file
                  ? "border-emerald-500/40 bg-emerald-500/[0.05]"
                  : "border-line-strong bg-surface-secondary/50 hover:border-violet-500/40 hover:bg-surface-elevated/60"
              }`}
            >
              <input
                ref={fileInputRef}
                id="docFile"
                type="file"
                accept=".pdf,.docx,.txt,.csv,.xlsx"
                onChange={(e) => setFile(e.target.files?.[0] ?? null)}
                className="sr-only"
              />
              <div className="mb-2.5 flex h-10 w-10 items-center justify-center rounded-xl border border-line bg-surface-elevated text-violet-300">
                <UploadCloud className="h-5 w-5" />
              </div>
              {file ? (
                <>
                  <p className="text-sm font-medium text-ink-primary">{file.name}</p>
                  <p className="mt-0.5 font-mono text-xs text-emerald-300">
                    {formatBytes(file.size)} • Ready to index
                  </p>
                </>
              ) : (
                <>
                  <p className="text-sm font-medium text-ink-primary">
                    Drop a document here, or <span className="text-violet-400">browse files</span>
                  </p>
                  <p className="mt-1 text-xs text-ink-muted">
                    Supports PDF, DOCX, TXT, CSV, XLSX — validated &amp; SHA-256 deduplicated
                  </p>
                </>
              )}
            </div>

            <div className="grid gap-4 md:grid-cols-4">
              <div className="md:col-span-2">
                <label htmlFor="docTitle" className="eip-label mb-1.5">
                  Display Title (optional)
                </label>
                <input
                  id="docTitle"
                  type="text"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="Q4 Security Policy"
                  className="eip-input"
                />
              </div>
              <div>
                <label htmlFor="chunkSize" className="eip-label mb-1.5">
                  Chunk Size (chars)
                </label>
                <input
                  id="chunkSize"
                  type="number"
                  min={100}
                  max={4000}
                  value={chunkSize}
                  onChange={(e) => setChunkSize(Number(e.target.value))}
                  className="eip-input font-mono"
                />
              </div>
              <div>
                <label htmlFor="chunkOverlap" className="eip-label mb-1.5">
                  Overlap (chars)
                </label>
                <input
                  id="chunkOverlap"
                  type="number"
                  min={0}
                  max={1000}
                  value={chunkOverlap}
                  onChange={(e) => setChunkOverlap(Number(e.target.value))}
                  className="eip-input font-mono"
                />
              </div>
            </div>

            <div className="flex flex-wrap items-end justify-between gap-4">
              <div>
                <span className="eip-label mb-2">
                  Role Access Control (leave empty for entire organization)
                </span>
                <div className="flex flex-wrap gap-1.5">
                  {ASSIGNABLE_ROLES.map((r) => {
                    const checked = selectedRoles.includes(r.value);
                    return (
                      <label
                        key={r.value}
                        className={`inline-flex cursor-pointer items-center rounded-lg border px-2.5 py-1 text-xs font-medium transition ${
                          checked
                            ? "border-violet-500/40 bg-violet-500/15 text-violet-200"
                            : "border-line bg-surface-secondary text-ink-secondary hover:border-line-strong"
                        }`}
                      >
                        <input
                          type="checkbox"
                          className="sr-only"
                          checked={checked}
                          onChange={() => toggleRole(r.value)}
                        />
                        {r.label}
                      </label>
                    );
                  })}
                </div>
              </div>

              <Button
                type="submit"
                variant="primary"
                loading={uploading}
                disabled={!file}
                icon={<FileUp className="h-4 w-4" />}
              >
                {uploading ? "Uploading…" : "Upload & Index"}
              </Button>
            </div>
          </form>
        </section>
      )}

      {/* Document Library */}
      <section className="eip-panel overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-5 py-4">
          <div className="flex items-center gap-2">
            <FileText className="h-4 w-4 text-violet-400" />
            <h3 className="text-sm font-semibold text-ink-primary">
              Authorized Documents ({filteredDocs.length})
            </h3>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-ink-muted" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search title or filename…"
                className="eip-input w-52 py-1.5 pl-8 text-xs"
              />
            </div>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="eip-select py-1.5 text-xs"
            >
              <option value="">All statuses</option>
              <option value="indexed">Indexed</option>
              <option value="processing">Processing</option>
              <option value="uploaded">Uploaded</option>
              <option value="failed">Failed</option>
            </select>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-line-subtle text-sm">
            <thead className="eip-table-head">
              <tr>
                <th className="px-5 py-3">Document</th>
                <th className="px-5 py-3">Size</th>
                <th className="px-5 py-3">Chunks</th>
                <th className="px-5 py-3">Permissions</th>
                <th className="px-5 py-3">Status</th>
                <th className="px-5 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="eip-table-body">
              {filteredDocs.length === 0 ? (
                <tr>
                  <td colSpan={6} className="p-8">
                    <EmptyState
                      compact
                      icon={FileText}
                      title="No documents found"
                      description="Upload a file above to enable grounded RAG search and verified citations."
                    />
                  </td>
                </tr>
              ) : (
                filteredDocs.map((doc) => (
                  <tr key={doc.id} className="transition hover:bg-white/[0.02]">
                    <td className="px-5 py-3.5">
                      <p className="font-medium text-ink-primary">{doc.title}</p>
                      <p className="font-mono text-[11px] text-ink-muted">{doc.filename}</p>
                      {doc.error_message && (
                        <p className="mt-1 text-xs text-rose-300">{doc.error_message}</p>
                      )}
                    </td>
                    <td className="whitespace-nowrap px-5 py-3.5 font-mono text-xs text-ink-secondary">
                      {formatBytes(doc.size_bytes)}
                    </td>
                    <td className="px-5 py-3.5 font-mono text-xs font-medium text-ink-primary tabular-nums">
                      {doc.chunk_count}
                    </td>
                    <td className="px-5 py-3.5 text-xs text-ink-secondary">
                      {doc.allowed_roles.length === 0 ? (
                        <span className="rounded-md bg-white/[0.05] px-2 py-0.5 text-[11px] text-ink-secondary">
                          All org roles
                        </span>
                      ) : (
                        <span className="font-mono text-[11px] text-violet-300">
                          {doc.allowed_roles.join(", ")}
                        </span>
                      )}
                    </td>
                    <td className="px-5 py-3.5">
                      <StatusBadge status={doc.status} />
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <div className="inline-flex items-center gap-1">
                        {doc.status === "indexed" && (
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => void handleInspect(doc)}
                            icon={<Eye className="h-3.5 w-3.5 text-violet-400" />}
                          >
                            Chunks
                          </Button>
                        )}
                        {canWrite && (
                          <Button
                            variant="ghost"
                            size="sm"
                            className="text-rose-300 hover:bg-rose-500/10 hover:text-rose-200"
                            onClick={() => void handleDelete(doc)}
                            icon={<Trash2 className="h-3.5 w-3.5" />}
                          >
                            Delete
                          </Button>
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

      <Modal
        open={Boolean(inspectDoc)}
        onClose={() => setInspectDoc(null)}
        title={`Indexed Chunks — ${inspectDoc?.title ?? ""}`}
        subtitle={`${chunks.length} chunk(s) stored for semantic & BM25 retrieval`}
      >
        <div className="space-y-3">
          {chunks.map((c) => (
            <div
              key={c.id}
              className="rounded-xl border border-line bg-surface-card p-4 text-xs"
            >
              <div className="mb-2 flex flex-wrap items-center justify-between gap-2 font-mono text-[10.5px] text-ink-muted">
                <span>
                  chunk #{c.chunk_index} • {c.token_count} tokens
                </span>
                <span className={c.has_embedding ? "text-emerald-300" : "text-amber-300"}>
                  {c.has_embedding ? c.embedding_model : "No embedding"}
                </span>
              </div>
              <p className="whitespace-pre-wrap leading-relaxed text-ink-secondary">{c.content}</p>
            </div>
          ))}
        </div>
      </Modal>
    </div>
  );
};
