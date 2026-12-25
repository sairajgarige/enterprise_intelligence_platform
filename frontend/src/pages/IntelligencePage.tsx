import React, { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  BookOpen,
  Bot,
  MessageSquarePlus,
  Send,
  ShieldAlert,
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

export const IntelligencePage: React.FC = () => {
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [messages, setMessages] = useState<MessageItem[]>([]);
  const [activeCitations, setActiveCitations] = useState<CitationItem[]>([]);
  const [highlightedSource, setHighlightedSource] = useState<number | null>(null);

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

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = question.trim();
    if (!trimmed || sending) return;
    setError(null);
    setSending(true);
    setQuestion("");

    // Optimistically display user message while real RAG pipeline executes.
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

  return (
    <div className="grid h-[calc(100vh-8rem)] min-h-[540px] gap-4 lg:grid-cols-12">
      {/* Left: Conversation History */}
      <aside className="flex flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm lg:col-span-3">
        <div className="flex items-center justify-between border-b border-slate-100 p-3">
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Conversations
          </span>
          <button
            type="button"
            onClick={handleNewChat}
            className="inline-flex items-center gap-1 rounded-md bg-indigo-50 px-2.5 py-1 text-xs font-medium text-indigo-700 hover:bg-indigo-100"
          >
            <MessageSquarePlus className="h-3.5 w-3.5" />
            New
          </button>
        </div>
        <div className="flex-1 space-y-1 overflow-y-auto p-2">
          {conversations.length === 0 ? (
            <p className="px-2 py-6 text-center text-xs text-slate-400">
              No saved conversations yet.
            </p>
          ) : (
            conversations.map((conv) => (
              <div
                key={conv.id}
                className={`group flex items-center justify-between rounded-lg px-2.5 py-2 text-xs transition ${
                  activeConvId === conv.id
                    ? "bg-indigo-50 text-indigo-900"
                    : "text-slate-700 hover:bg-slate-50"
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
                  className="ml-2 hidden rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600 group-hover:block"
                  aria-label="Delete conversation"
                >
                  <Trash2 className="h-3 w-3" />
                </button>
              </div>
            ))
          )}
        </div>
      </aside>

      {/* Center: Chat Workspace */}
      <section className="flex flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm lg:col-span-5">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 px-4 py-3">
          <div className="flex items-center gap-2">
            <Bot className="h-4 w-4 text-indigo-600" />
            <h2 className="text-sm font-semibold text-slate-900">Knowledge Assistant</h2>
          </div>
          <div className="flex items-center gap-2 text-xs">
            <select
              value={mode}
              onChange={(e) => setMode(e.target.value as RetrievalMode)}
              className="rounded-md border border-slate-300 bg-white px-2 py-1 text-xs"
            >
              <option value="hybrid">Hybrid (Dense + BM25)</option>
              <option value="semantic">Semantic Only</option>
              <option value="bm25">BM25 Only</option>
            </select>
            <label className="inline-flex cursor-pointer items-center gap-1 text-slate-600">
              <input
                type="checkbox"
                checked={useReranker}
                onChange={(e) => setUseReranker(e.target.checked)}
                disabled={mode === "bm25"}
              />
              Rerank
            </label>
          </div>
        </div>

        {error && (
          <div className="mx-4 mt-3 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
            {error}
          </div>
        )}

        <div className="flex-1 space-y-4 overflow-y-auto p-4">
          {messages.length === 0 && (
            <div className="flex h-full flex-col items-center justify-center text-center text-slate-500">
              <Bot className="h-8 w-8 text-slate-300" />
              <p className="mt-2 text-sm font-medium text-slate-700">
                Ask a question grounded in your documents
              </p>
              <p className="mt-1 max-w-xs text-xs text-slate-500">
                Retrieval enforces organization isolation and role permissions before scoring or
                generating citations.
              </p>
            </div>
          )}

          {messages.map((msg) => (
            <div
              key={msg.id}
              className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
            >
              <div
                className={`max-w-[88%] rounded-xl px-4 py-2.5 text-sm ${
                  msg.role === "user"
                    ? "bg-indigo-600 text-white"
                    : "border border-slate-200 bg-slate-50 text-slate-900"
                }`}
              >
                <p className="whitespace-pre-wrap leading-relaxed">{msg.content}</p>
                {msg.role === "assistant" && msg.citations && msg.citations.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1.5 border-t border-slate-200 pt-2">
                    {msg.citations.map((cit) => (
                      <button
                        key={cit.chunk_id}
                        type="button"
                        onClick={() => {
                          setActiveCitations(msg.citations);
                          setHighlightedSource(cit.source_index);
                        }}
                        className="rounded bg-white px-1.5 py-0.5 font-mono text-[11px] font-medium text-indigo-700 ring-1 ring-inset ring-indigo-200 hover:bg-indigo-50"
                      >
                        [Source {cit.source_index}]
                      </button>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}

          {sending && (
            <div className="text-xs font-medium text-indigo-600">
              Retrieving authorized chunks &amp; generating grounded answer…
            </div>
          )}
        </div>

        {lastMeta && (
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1 border-t border-slate-100 bg-slate-50 px-4 py-2 text-[11px] text-slate-600">
            <span>Mode: {lastMeta.mode}</span>
            <span>{lastMeta.reranked ? "Cross-encoder reranked" : "First-stage ranking"}</span>
            <span>Model: {lastMeta.modelName}</span>
            <span className="tabular-nums">{lastMeta.latencyMs} ms</span>
            {lastMeta.uncertain && (
              <span className="inline-flex items-center gap-1 font-medium text-amber-700">
                <AlertTriangle className="h-3 w-3" /> Low confidence / uncertain
              </span>
            )}
            {lastMeta.securityFlags.length > 0 && (
              <span className="inline-flex items-center gap-1 font-medium text-rose-700">
                <ShieldAlert className="h-3 w-3" /> {lastMeta.securityFlags.join(", ")}
              </span>
            )}
          </div>
        )}

        <form onSubmit={handleSend} className="flex items-center gap-2 border-t border-slate-200 p-3">
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask about your authorized enterprise documents…"
            className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
          />
          <button
            type="submit"
            disabled={!question.trim() || sending}
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            <Send className="h-4 w-4" />
            Ask
          </button>
        </form>
      </section>

      {/* Right: Source Citations Panel */}
      <aside className="flex flex-col overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm lg:col-span-4">
        <div className="flex items-center gap-2 border-b border-slate-100 px-4 py-3">
          <BookOpen className="h-4 w-4 text-indigo-600" />
          <h3 className="text-sm font-semibold text-slate-900">
            Source Citations ({activeCitations.length})
          </h3>
        </div>
        <div className="flex-1 space-y-3 overflow-y-auto p-4">
          {activeCitations.length === 0 ? (
            <p className="py-8 text-center text-xs text-slate-500">
              Citations linked to real retrieved chunks will appear here after asking a question.
            </p>
          ) : (
            activeCitations.map((cit) => (
              <div
                key={cit.chunk_id}
                className={`rounded-lg border p-3 text-xs transition ${
                  highlightedSource === cit.source_index
                    ? "border-indigo-500 bg-indigo-50/40 ring-1 ring-indigo-300"
                    : "border-slate-200 bg-slate-50"
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <span className="font-mono text-[11px] font-semibold text-indigo-700">
                      [Source {cit.source_index}]
                    </span>{" "}
                    <span className="font-semibold text-slate-900">{cit.document_title}</span>
                  </div>
                  <span className="shrink-0 rounded bg-white px-1.5 py-0.5 font-mono text-[10px] text-slate-600 ring-1 ring-slate-200">
                    {cit.score.toFixed(2)}
                  </span>
                </div>
                <p className="mt-1 font-mono text-[10px] text-slate-500">
                  {cit.filename} • chunk #{cit.chunk_index}
                  {cit.page ? ` • p.${cit.page}` : ""}
                  {cit.sheet ? ` • sheet:${cit.sheet}` : ""}
                </p>
                <p className="mt-2 whitespace-pre-wrap leading-relaxed text-slate-700">
                  {cit.excerpt}
                </p>
                <div className="mt-2 flex flex-wrap gap-2 font-mono text-[10px] text-slate-500">
                  <span>sem: {cit.semantic_score.toFixed(2)}</span>
                  <span>bm25: {cit.bm25_score.toFixed(2)}</span>
                  {cit.rerank_score !== null && <span>rerank: {cit.rerank_score.toFixed(2)}</span>}
                </div>
              </div>
            ))
          )}
        </div>
      </aside>
    </div>
  );
};
