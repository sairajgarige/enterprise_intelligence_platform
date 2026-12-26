import React, { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowUp,
  BookOpen,
  Bot,
  ChevronRight,
  FileText,
  MessageSquarePlus,
  Paperclip,
  ShieldAlert,
  Sparkles,
  Trash2,
} from "lucide-react";
import {
  deleteConversation,
  listConversationMessages,
  listConversations,
  queryKnowledgeAssistant,
} from "../api/rag";
import type {
  CitationItem,
  ConversationSummary,
  MessageItem,
  RetrievalMode,
} from "../types/rag";

const SUGGESTED_PROMPTS = [
  {
    title: "Analyze customer complaints",
    prompt: "Analyze the latest customer complaints.",
    category: "Customer Intelligence",
  },
  {
    title: "Forecast support demand",
    prompt: "Forecast next month's support demand.",
    category: "Predictive Analytics",
  },
  {
    title: "Spot operational anomalies",
    prompt: "Identify unusual operational activities.",
    category: "Anomaly Detection",
  },
  {
    title: "Search internal knowledge",
    prompt: "Search our internal enterprise knowledge.",
    category: "RAG Retrieval",
  },
];

export const IntelligencePage: React.FC = () => {
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [messages, setMessages] = useState<MessageItem[]>([]);
  const [activeCitations, setActiveCitations] = useState<CitationItem[]>([]);
  const [highlightedSource, setHighlightedSource] = useState<number | null>(null);
  const [showCitations, setShowCitations] = useState(true);

  const [question, setQuestion] = useState("");
  const [mode, setMode] = useState<RetrievalMode>("hybrid");
  const [useReranker, setUseReranker] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastMeta, setLastMeta] = useState<{
    latencyMs: number;
    mode: string;
    reranked: boolean;
    modelName: string;
    securityFlags: string[];
    uncertain: boolean;
  } | null>(null);

  const scrollEndRef = useRef<HTMLDivElement>(null);

  const loadConversations = useCallback(async () => {
    try {
      const list = await listConversations();
      setConversations(list);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load conversations.");
    }
  }, []);

  useEffect(() => {
    void loadConversations();
  }, [loadConversations]);

  useEffect(() => {
    scrollEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  const openConversation = async (convId: string) => {
    setError(null);
    setActiveConvId(convId);
    setHighlightedSource(null);
    try {
      const msgs = await listConversationMessages(convId);
      setMessages(msgs);
      const lastAssistant = [...msgs].reverse().find((m) => m.role === "assistant");
      setActiveCitations(lastAssistant?.citations ?? []);
      setLastMeta(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load messages.");
    }
  };

  const handleNewChat = () => {
    setActiveConvId(null);
    setMessages([]);
    setActiveCitations([]);
    setHighlightedSource(null);
    setLastMeta(null);
    setError(null);
  };

  const handleDeleteConv = async (convId: string) => {
    try {
      await deleteConversation(convId);
      if (activeConvId === convId) handleNewChat();
      await loadConversations();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete conversation.");
    }
  };

  const submitQuestion = async (raw: string) => {
    const trimmed = raw.trim();
    if (!trimmed || sending) return;
    setError(null);
    setSending(true);
    setQuestion("");

    const tempUserMsg: MessageItem = {
      id: `temp-${Date.now()}`,
      conversation_id: activeConvId ?? "pending",
      role: "user",
      content: trimmed,
      citations: [],
      token_count: null,
      latency_ms: null,
      model_name: null,
      metadata_json: {},
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, tempUserMsg]);

    try {
      const res = await queryKnowledgeAssistant({
        question: trimmed,
        conversation_id: activeConvId,
        mode,
        top_k: 5,
        use_reranker: useReranker,
      });

      setActiveConvId(res.conversation_id);
      setActiveCitations(res.citations);
      if (res.citations.length > 0) setShowCitations(true);
      setHighlightedSource(null);
      setLastMeta({
        latencyMs: res.latency_ms,
        mode: res.retrieval_mode,
        reranked: res.reranked,
        modelName: res.model_name,
        securityFlags: res.security_flags,
        uncertain: res.uncertain,
      });

      const assistantMsg: MessageItem = {
        id: res.message_id,
        conversation_id: res.conversation_id,
        role: "assistant",
        content: res.answer,
        citations: res.citations,
        token_count: null,
        latency_ms: Math.round(res.latency_ms),
        model_name: res.model_name,
        metadata_json: {
          uncertain: res.uncertain,
          security_flags: res.security_flags,
          retrieval_mode: res.retrieval_mode,
        },
        created_at: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, assistantMsg]);
      await loadConversations();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Query failed.");
      setMessages((prev) => prev.filter((m) => m.id !== tempUserMsg.id));
    } finally {
      setSending(false);
    }
  };

  const handleSend = (e: React.FormEvent) => {
    e.preventDefault();
    void submitQuestion(question);
  };

  return (
    <div className="grid h-[calc(100vh-5.5rem)] min-h-[580px] gap-3 lg:grid-cols-12">
      {/* Left: Conversation History Rail */}
      <aside className="hidden flex-col overflow-hidden rounded-2xl border border-line bg-surface-sidebar lg:col-span-2 lg:flex xl:col-span-3">
        <div className="flex items-center justify-between border-b border-line px-3.5 py-3">
          <span className="text-[11px] font-semibold uppercase tracking-[0.12em] text-ink-muted">
            Threads
          </span>
          <button
            type="button"
            onClick={handleNewChat}
            className="inline-flex items-center gap-1 rounded-lg border border-line bg-surface-elevated px-2 py-1 text-[11px] font-medium text-ink-primary transition hover:border-violet-500/40 hover:bg-violet-500/10"
          >
            <MessageSquarePlus className="h-3.5 w-3.5 text-violet-400" />
            New
          </button>
        </div>
        <div className="flex-1 space-y-0.5 overflow-y-auto p-2">
          {conversations.length === 0 ? (
            <p className="px-2 py-10 text-center text-xs text-ink-muted">
              No saved threads yet.
            </p>
          ) : (
            conversations.map((conv) => {
              const active = activeConvId === conv.id;
              return (
                <div
                  key={conv.id}
                  className={`group flex items-center justify-between rounded-lg px-2.5 py-2 text-xs transition ${
                    active
                      ? "bg-violet-500/15 text-ink-primary ring-1 ring-inset ring-violet-500/25"
                      : "text-ink-secondary hover:bg-white/[0.04] hover:text-ink-primary"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => void openConversation(conv.id)}
                    className="min-w-0 flex-1 truncate text-left font-medium"
                  >
                    {conv.title}
                  </button>
                  <button
                    type="button"
                    onClick={() => void handleDeleteConv(conv.id)}
                    className="ml-2 hidden rounded p-1 text-ink-muted hover:bg-rose-500/15 hover:text-rose-300 group-hover:block"
                    aria-label="Delete conversation"
                  >
                    <Trash2 className="h-3 w-3" />
                  </button>
                </div>
              );
            })
          )}
        </div>
        <div className="border-t border-line p-3">
          <Link
            to="/documents"
            className="flex items-center justify-between rounded-lg border border-line-subtle bg-surface-elevated/60 px-3 py-2 text-xs text-ink-secondary transition hover:border-line hover:text-ink-primary"
          >
            <span className="inline-flex items-center gap-2">
              <FileText className="h-3.5 w-3.5 text-violet-400" />
              Manage Knowledge
            </span>
            <ChevronRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </aside>

      {/* Center: Spacious AI Workspace */}
      <section
        className={`flex flex-col overflow-hidden rounded-2xl border border-line bg-surface-secondary ${
          showCitations ? "lg:col-span-6 xl:col-span-6" : "lg:col-span-10 xl:col-span-9"
        }`}
      >
        {/* Workspace Header */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line bg-surface-card/60 px-4 py-2.5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-violet-500/15 text-violet-300 ring-1 ring-inset ring-violet-500/25">
              <Sparkles className="h-3.5 w-3.5" />
            </div>
            <div>
              <h2 className="text-xs font-semibold text-ink-primary">AI Knowledge Assistant</h2>
              <p className="text-[10px] text-ink-muted">
                RBAC-verified retrieval • Inline source citations
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-xs">
            <div className="inline-flex rounded-lg border border-line bg-surface-canvas p-0.5">
              {(["hybrid", "semantic", "bm25"] as RetrievalMode[]).map((m) => (
                <button
                  key={m}
                  type="button"
                  onClick={() => setMode(m)}
                  className={`rounded-md px-2 py-1 text-[11px] font-medium capitalize transition ${
                    mode === m
                      ? "bg-surface-elevated text-ink-primary"
                      : "text-ink-muted hover:text-ink-secondary"
                  }`}
                >
                  {m}
                </button>
              ))}
            </div>
            <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-line bg-surface-canvas px-2.5 py-1 text-[11px] text-ink-secondary">
              <input
                type="checkbox"
                checked={useReranker}
                onChange={(e) => setUseReranker(e.target.checked)}
                disabled={mode === "bm25"}
                className="accent-violet-500"
              />
              Rerank
            </label>
            <button
              type="button"
              onClick={() => setShowCitations((v) => !v)}
              className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 text-[11px] font-medium transition ${
                showCitations
                  ? "border-violet-500/30 bg-violet-500/10 text-violet-300"
                  : "border-line bg-surface-canvas text-ink-muted hover:text-ink-primary"
              }`}
            >
              <BookOpen className="h-3 w-3" />
              Sources ({activeCitations.length})
            </button>
          </div>
        </div>

        {error && (
          <div className="mx-4 mt-3 eip-alert-error py-2 text-xs">{error}</div>
        )}

        {/* Messages area */}
        <div className="flex-1 overflow-y-auto px-4 py-6 sm:px-6">
          {messages.length === 0 ? (
            <div className="mx-auto flex h-full max-w-2xl flex-col items-center justify-center text-center">
              <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl border border-violet-500/25 bg-violet-500/10 text-violet-300 shadow-panel">
                <Sparkles className="h-5 w-5" />
              </div>
              <h3 className="text-lg font-semibold tracking-tight text-ink-primary">
                What would you like to investigate?
              </h3>
              <p className="mt-1.5 max-w-md text-xs leading-relaxed text-ink-secondary">
                Answers are strictly grounded in authorized documents for your organization,
                with hybrid semantic + BM25 search and cross-encoder reranking.
              </p>

              <div className="mt-7 grid w-full gap-2.5 sm:grid-cols-2">
                {SUGGESTED_PROMPTS.map((item) => (
                  <button
                    key={item.title}
                    type="button"
                    onClick={() => void submitQuestion(item.prompt)}
                    className="group rounded-xl border border-line bg-surface-card p-3.5 text-left transition hover:border-violet-500/35 hover:bg-surface-elevated"
                  >
                    <p className="text-[10px] font-medium uppercase tracking-wider text-violet-400">
                      {item.category}
                    </p>
                    <p className="mt-1 text-xs font-medium text-ink-primary">
                      {item.prompt}
                    </p>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="mx-auto max-w-3xl space-y-5">
              {messages.map((msg) => (
                <div
                  key={msg.id}
                  className={`flex gap-3 ${msg.role === "user" ? "justify-end" : "justify-start"}`}
                >
                  {msg.role === "assistant" && (
                    <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-violet-500/25 bg-violet-500/10 text-violet-300">
                      <Bot className="h-3.5 w-3.5" />
                    </div>
                  )}
                  <div
                    className={`max-w-[85%] rounded-2xl px-4 py-3 text-[13.5px] leading-relaxed ${
                      msg.role === "user"
                        ? "bg-violet-600/20 text-ink-primary ring-1 ring-inset ring-violet-500/30"
                        : "border border-line bg-surface-card text-ink-primary"
                    }`}
                  >
                    <p className="whitespace-pre-wrap">{msg.content}</p>
                    {msg.role === "assistant" && msg.citations && msg.citations.length > 0 && (
                      <div className="mt-3 flex flex-wrap gap-1.5 border-t border-line-subtle pt-2.5">
                        {msg.citations.map((cit) => (
                          <button
                            key={cit.chunk_id}
                            type="button"
                            onClick={() => {
                              setActiveCitations(msg.citations);
                              setHighlightedSource(cit.source_index);
                              setShowCitations(true);
                            }}
                            className="inline-flex items-center gap-1 rounded-md border border-violet-500/25 bg-violet-500/10 px-2 py-0.5 font-mono text-[10.5px] font-medium text-violet-300 transition hover:bg-violet-500/20"
                          >
                            [{cit.source_index}] {cit.filename.slice(0, 18)}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              ))}

              {sending && (
                <div className="flex items-center gap-3">
                  <div className="flex h-7 w-7 items-center justify-center rounded-lg border border-violet-500/25 bg-violet-500/10 text-violet-300">
                    <Sparkles className="h-3.5 w-3.5 animate-pulse" />
                  </div>
                  <div className="flex items-center gap-2 rounded-xl border border-line bg-surface-card px-4 py-2.5 text-xs text-ink-secondary">
                    <span className="h-1.5 w-1.5 animate-ping rounded-full bg-violet-400" />
                    Retrieving authorized chunks &amp; verifying citations…
                  </div>
                </div>
              )}
              <div ref={scrollEndRef} />
            </div>
          )}
        </div>

        {/* Telemetry Ribbon */}
        {lastMeta && (
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1 border-t border-line-subtle bg-surface-card/50 px-4 py-1.5 font-mono text-[10.5px] text-ink-muted">
            <span>mode: {lastMeta.mode}</span>
            <span>{lastMeta.reranked ? "rerank: on" : "rerank: off"}</span>
            <span>model: {lastMeta.modelName}</span>
            <span className="text-ink-secondary tabular-nums">{lastMeta.latencyMs} ms</span>
            {lastMeta.uncertain && (
              <span className="inline-flex items-center gap-1 text-amber-300">
                <AlertTriangle className="h-3 w-3" /> low confidence
              </span>
            )}
            {lastMeta.securityFlags.length > 0 && (
              <span className="inline-flex items-center gap-1 text-rose-300">
                <ShieldAlert className="h-3 w-3" /> {lastMeta.securityFlags.join(", ")}
              </span>
            )}
          </div>
        )}

        {/* Composer */}
        <form onSubmit={handleSend} className="border-t border-line bg-surface-card/60 p-3">
          <div className="mx-auto flex max-w-3xl items-center gap-2 rounded-xl border border-line-strong bg-surface-canvas p-1.5 pl-3 transition focus-within:border-violet-500/60 focus-within:ring-2 focus-within:ring-violet-500/20">
            <Link
              to="/documents"
              title="Upload documents to Knowledge Intelligence"
              className="rounded-lg p-1.5 text-ink-muted transition hover:bg-white/[0.06] hover:text-ink-primary"
            >
              <Paperclip className="h-4 w-4" />
            </Link>
            <input
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask anything grounded in your authorized enterprise knowledge…"
              className="flex-1 bg-transparent py-1.5 text-sm text-ink-primary placeholder:text-ink-muted focus:outline-none"
            />
            <button
              type="submit"
              disabled={!question.trim() || sending}
              aria-label="Send message"
              className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-violet-600 text-white transition hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-40"
            >
              <ArrowUp className="h-4 w-4" />
            </button>
          </div>
        </form>
      </section>

      {/* Right: Citations Inspector */}
      {showCitations && (
        <aside className="flex flex-col overflow-hidden rounded-2xl border border-line bg-surface-sidebar lg:col-span-4 xl:col-span-3">
          <div className="flex items-center justify-between border-b border-line px-4 py-3">
            <div className="flex items-center gap-2">
              <BookOpen className="h-4 w-4 text-violet-400" />
              <h3 className="text-xs font-semibold text-ink-primary">
                Source Citations ({activeCitations.length})
              </h3>
            </div>
          </div>
          <div className="flex-1 space-y-2.5 overflow-y-auto p-3">
            {activeCitations.length === 0 ? (
              <p className="px-2 py-12 text-center text-xs leading-relaxed text-ink-muted">
                Verified excerpts and retrieval scores appear here whenever the assistant cites
                your indexed documents.
              </p>
            ) : (
              activeCitations.map((cit) => {
                const active = highlightedSource === cit.source_index;
                return (
                  <div
                    key={cit.chunk_id}
                    className={`rounded-xl border p-3 text-xs transition ${
                      active
                        ? "border-violet-500/50 bg-violet-500/[0.08]"
                        : "border-line bg-surface-card hover:border-line-strong"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <span className="font-mono text-[10.5px] font-semibold text-violet-300">
                          [{cit.source_index}]
                        </span>{" "}
                        <span className="font-medium text-ink-primary">
                          {cit.document_title}
                        </span>
                      </div>
                      <span className="shrink-0 rounded-md border border-line bg-surface-secondary px-1.5 py-0.5 font-mono text-[10px] text-cyan-300">
                        {cit.score.toFixed(2)}
                      </span>
                    </div>
                    <p className="mt-1 truncate font-mono text-[10px] text-ink-muted">
                      {cit.filename} • chunk #{cit.chunk_index}
                      {cit.page ? ` • p.${cit.page}` : ""}
                      {cit.sheet ? ` • sheet:${cit.sheet}` : ""}
                    </p>
                    <p className="mt-2 whitespace-pre-wrap text-[11.5px] leading-relaxed text-ink-secondary">
                      {cit.excerpt}
                    </p>
                    <div className="mt-2.5 flex flex-wrap gap-2 border-t border-line-subtle pt-2 font-mono text-[10px] text-ink-muted">
                      <span>sem {cit.semantic_score.toFixed(2)}</span>
                      <span>bm25 {cit.bm25_score.toFixed(2)}</span>
                      {cit.rerank_score !== null && (
                        <span>rerank {cit.rerank_score.toFixed(2)}</span>
                      )}
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </aside>
      )}
    </div>
  );
};
