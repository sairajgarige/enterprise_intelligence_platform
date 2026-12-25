import React, { useCallback, useEffect, useState } from "react";
import { AlertTriangle, BarChart2, MessageSquareText, Send } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  analyzeTicketApi,
  confirmTicketPriorityApi,
  fetchCustomerAnalytics,
  fetchNLPCatalog,
  listTicketsApi,
} from "../api/nlp";
import { StatusBadge } from "../components/StatusBadge";
import type {
  CustomerAnalytics,
  CustomerTicketItem,
  NLPCatalogResponse,
} from "../types/nlp";

type TabId = "overview" | "analyze" | "tickets" | "benchmarks";

const SENTIMENT_COLORS: Record<string, string> = {
  positive: "#059669",
  neutral: "#64748b",
  negative: "#e11d48",
};

export const CustomerIntelligencePage: React.FC = () => {
  const [tab, setTab] = useState<TabId>("overview");
  const [analytics, setAnalytics] = useState<CustomerAnalytics | null>(null);
  const [tickets, setTickets] = useState<CustomerTicketItem[]>([]);
  const [catalog, setCatalog] = useState<NLPCatalogResponse | null>(null);
  const [selectedTicket, setSelectedTicket] = useState<CustomerTicketItem | null>(null);

  const [sentimentFilter, setSentimentFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [priorityFilter, setPriorityFilter] = useState("");

  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [ticketType, setTicketType] = useState("Incident");
  const [channel, setChannel] = useState("email");
  const [analyzed, setAnalyzed] = useState<CustomerTicketItem | null>(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadAnalytics = useCallback(async () => {
    try {
      const data = await fetchCustomerAnalytics();
      setAnalytics(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load customer analytics.");
    }
  }, []);

  const loadTickets = useCallback(async () => {
    try {
      const list = await listTicketsApi({
        sentiment: sentimentFilter || undefined,
        category: categoryFilter || undefined,
        priority: priorityFilter || undefined,
      });
      setTickets(list);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load tickets.");
    }
  }, [sentimentFilter, categoryFilter, priorityFilter]);

  useEffect(() => {
    void loadAnalytics();
    void loadTickets();
    fetchNLPCatalog().then(setCatalog).catch(() => {});
  }, [loadAnalytics, loadTickets]);

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res = await analyzeTicketApi({
        subject,
        body,
        channel,
        ticket_type: ticketType,
        persist: true,
        use_llm_summary: true,
      });
      setAnalyzed(res);
      setSubject("");
      setBody("");
      await Promise.all([loadAnalytics(), loadTickets()]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ticket analysis failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleConfirmPriority = async (ticketId: string, prio: "low" | "medium" | "high") => {
    try {
      const updated = await confirmTicketPriorityApi(ticketId, prio);
      setSelectedTicket(updated);
      await Promise.all([loadAnalytics(), loadTickets()]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to confirm priority.");
    }
  };

  const sentimentData = Object.entries(analytics?.sentiment_distribution ?? {}).map(
    ([name, value]) => ({ name, value })
  );
  const categoryData = Object.entries(analytics?.category_distribution ?? {}).map(
    ([name, value]) => ({ name, value })
  );
  const priorityData = Object.entries(analytics?.predicted_priority_distribution ?? {}).map(
    ([name, value]) => ({ name, value })
  );

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold tracking-tight text-slate-900">
          Customer Intelligence &amp; NLP
        </h2>
        <p className="mt-1 text-sm text-slate-600">
          Sentiment analysis, ticket categorization, priority prediction vs confirmed business triage,
          intent detection, NER, topics, and FLAN-T5 summarization.
        </p>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-2">
        {[
          { id: "overview", label: "Analytics Overview", icon: BarChart2 },
          { id: "analyze", label: "Analyze Ticket", icon: Send },
          { id: "tickets", label: `Tickets (${tickets.length})`, icon: MessageSquareText },
          { id: "benchmarks", label: "Model Benchmarks", icon: AlertTriangle },
        ].map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => setTab(id as TabId)}
            className={`inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium ${
              tab === id ? "bg-indigo-600 text-white" : "text-slate-600 hover:bg-slate-100"
            }`}
          >
            <Icon className="h-4 w-4" />
            {label}
          </button>
        ))}
      </div>

      {tab === "overview" && (
        <div className="space-y-6">
          {analytics && analytics.total_tickets === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-300 bg-slate-50 p-10 text-center">
              <p className="text-sm font-medium text-slate-700">No tickets analyzed yet.</p>
              <p className="mt-1 text-xs text-slate-500">
                Use the "Analyze Ticket" tab to run real NLP predictions and populate live analytics.
              </p>
            </div>
          ) : (
            <>
              <div className="grid gap-6 lg:grid-cols-3">
                <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <h3 className="text-sm font-semibold text-slate-900">Sentiment Distribution</h3>
                  <div className="mt-3 h-56">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie data={sentimentData} dataKey="value" nameKey="name" outerRadius={78} label>
                          {sentimentData.map((entry) => (
                            <Cell
                              key={entry.name}
                              fill={SENTIMENT_COLORS[entry.name] ?? "#4f46e5"}
                            />
                          ))}
                        </Pie>
                        <Tooltip />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                </section>

                <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <h3 className="text-sm font-semibold text-slate-900">Complaint Categories</h3>
                  <div className="mt-3 h-56">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={categoryData} layout="vertical" margin={{ left: 30 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11 }} />
                        <YAxis type="category" dataKey="name" width={115} tick={{ fontSize: 10 }} />
                        <Tooltip />
                        <Bar dataKey="value" fill="#4f46e5" radius={[0, 4, 4, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </section>

                <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                  <h3 className="text-sm font-semibold text-slate-900">Predicted Priority</h3>
                  <div className="mt-3 h-56">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={priorityData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                        <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <Bar dataKey="value" fill="#0f172a" radius={[4, 4, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </section>
              </div>

              <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <h3 className="text-sm font-semibold text-slate-900">Customer Feedback Trends</h3>
                <div className="mt-3 h-60">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={analytics?.feedback_trends ?? []}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Legend />
                      <Line type="monotone" dataKey="positive" stroke="#059669" strokeWidth={2} />
                      <Line type="monotone" dataKey="neutral" stroke="#64748b" strokeWidth={2} />
                      <Line type="monotone" dataKey="negative" stroke="#e11d48" strokeWidth={2} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </section>
            </>
          )}
        </div>
      )}

      {tab === "analyze" && (
        <div className="grid gap-6 lg:grid-cols-2">
          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <h3 className="text-sm font-semibold text-slate-900">Analyze &amp; Ingest Support Ticket</h3>
            <form onSubmit={handleAnalyze} className="mt-4 space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-600">Subject</label>
                <input
                  type="text"
                  required
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  placeholder="Urgent: Invoice INV-40219 double billed"
                  className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-600">Type</label>
                  <select
                    value={ticketType}
                    onChange={(e) => setTicketType(e.target.value)}
                    className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  >
                    <option value="Incident">Incident</option>
                    <option value="Request">Request</option>
                    <option value="Problem">Problem</option>
                    <option value="Change">Change</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-600">Channel</label>
                  <select
                    value={channel}
                    onChange={(e) => setChannel(e.target.value)}
                    className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  >
                    <option value="email">Email</option>
                    <option value="chat">Chat</option>
                    <option value="web">Web</option>
                    <option value="phone">Phone</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600">Ticket Body</label>
                <textarea
                  required
                  rows={5}
                  value={body}
                  onChange={(e) => setBody(e.target.value)}
                  placeholder="Describe the customer issue including any order IDs, amounts, or errors…"
                  className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
              >
                {loading ? "Running NLP pipeline…" : "Analyze & Save Ticket"}
              </button>
            </form>
          </section>

          <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
            <h3 className="text-sm font-semibold text-slate-900">NLP Analysis Output</h3>
            {!analyzed ? (
              <p className="py-12 text-center text-xs text-slate-500">
                Submit a ticket to inspect sentiment, category, predicted priority, intent, NER, topic, and summary.
              </p>
            ) : (
              <div className="mt-4 space-y-4 text-sm">
                <div className="grid grid-cols-2 gap-3 rounded-lg bg-slate-50 p-4 text-xs">
                  <div>
                    <span className="text-slate-500">Sentiment</span>
                    <p className="mt-1 font-semibold capitalize text-slate-900">
                      {analyzed.predicted_sentiment} ({Math.round((analyzed.sentiment_confidence ?? 0) * 100)}%)
                    </p>
                  </div>
                  <div>
                    <span className="text-slate-500">Category</span>
                    <p className="mt-1 font-semibold text-slate-900">{analyzed.predicted_category}</p>
                  </div>
                  <div>
                    <span className="text-slate-500">Predicted Priority (ML)</span>
                    <p className="mt-1 font-semibold uppercase text-indigo-700">
                      {analyzed.predicted_priority} ({Math.round((analyzed.priority_confidence ?? 0) * 100)}%)
                    </p>
                  </div>
                  <div>
                    <span className="text-slate-500">Intent</span>
                    <p className="mt-1 font-mono text-[11px] font-medium text-slate-900">
                      {analyzed.predicted_intent}
                    </p>
                  </div>
                </div>
                <div>
                  <span className="text-xs font-medium text-slate-500">Summary (FLAN-T5)</span>
                  <p className="mt-1 rounded-lg border border-slate-200 p-3 text-xs text-slate-800">
                    {analyzed.summary}
                  </p>
                </div>
                <div>
                  <span className="text-xs font-medium text-slate-500">
                    Topic: <strong>{analyzed.topic_label}</strong>
                  </span>
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {analyzed.topic_keywords.map((kw) => (
                      <span key={kw} className="rounded bg-slate-100 px-2 py-0.5 text-[11px] text-slate-700">
                        {kw}
                      </span>
                    ))}
                  </div>
                </div>
                {analyzed.entities_json.length > 0 && (
                  <div>
                    <span className="text-xs font-medium text-slate-500">Extracted Entities (NER)</span>
                    <div className="mt-1.5 flex flex-wrap gap-1.5">
                      {analyzed.entities_json.map((ent, idx) => (
                        <span
                          key={idx}
                          className="rounded bg-indigo-50 px-2 py-0.5 font-mono text-[11px] text-indigo-700"
                        >
                          {ent.type}: {ent.value}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </section>
        </div>
      )}

      {tab === "tickets" && (
        <div className="space-y-4">
          <div className="flex flex-wrap gap-3">
            <select
              value={sentimentFilter}
              onChange={(e) => setSentimentFilter(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
            >
              <option value="">All Sentiments</option>
              <option value="positive">Positive</option>
              <option value="neutral">Neutral</option>
              <option value="negative">Negative</option>
            </select>
            <select
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
            >
              <option value="">All Categories</option>
              <option value="Technical Issues">Technical Issues</option>
              <option value="Payment Problems">Payment Problems</option>
              <option value="Account Issues">Account Issues</option>
              <option value="Product Complaints">Product Complaints</option>
              <option value="Delivery Problems">Delivery Problems</option>
              <option value="General Inquiries">General Inquiries</option>
            </select>
            <select
              value={priorityFilter}
              onChange={(e) => setPriorityFilter(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm"
            >
              <option value="">All Predicted Priorities</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>
          </div>

          <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
            <table className="min-w-full divide-y divide-slate-200 text-sm">
              <thead className="bg-slate-50 text-left text-xs font-medium uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="px-4 py-3">Subject</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">Sentiment</th>
                  <th className="px-4 py-3">Predicted Priority</th>
                  <th className="px-4 py-3">Confirmed Priority</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {tickets.map((t) => (
                  <tr
                    key={t.id}
                    onClick={() => setSelectedTicket(t)}
                    className="cursor-pointer hover:bg-slate-50"
                  >
                    <td className="px-4 py-3 font-medium text-slate-900">{t.subject}</td>
                    <td className="px-4 py-3 text-xs text-slate-600">{t.predicted_category}</td>
                    <td className="px-4 py-3 text-xs capitalize text-slate-700">{t.predicted_sentiment}</td>
                    <td className="px-4 py-3">
                      <StatusBadge status={t.predicted_priority ?? "not_configured"} />
                    </td>
                    <td className="px-4 py-3 text-xs font-semibold uppercase text-slate-800">
                      {t.confirmed_priority ?? "Unconfirmed"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {selectedTicket?.id && (
            <div className="rounded-xl border border-indigo-200 bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h4 className="text-sm font-semibold text-slate-900">{selectedTicket.subject}</h4>
                <div className="flex items-center gap-2 text-xs">
                  <span className="text-slate-500">Confirm business priority:</span>
                  {(["low", "medium", "high"] as const).map((p) => (
                    <button
                      key={p}
                      type="button"
                      onClick={() => void handleConfirmPriority(selectedTicket.id!, p)}
                      className={`rounded px-2.5 py-1 font-medium uppercase ${
                        selectedTicket.confirmed_priority === p
                          ? "bg-indigo-600 text-white"
                          : "border border-slate-300 text-slate-700 hover:bg-slate-50"
                      }`}
                    >
                      {p}
                    </button>
                  ))}
                </div>
              </div>
              <p className="mt-2 text-xs text-slate-700">{selectedTicket.body}</p>
            </div>
          )}
        </div>
      )}

      {tab === "benchmarks" && catalog && (
        <div className="space-y-4">
          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="text-sm font-semibold text-slate-900">
              Sentiment Benchmark — Binary Pos/Neg (incl. DistilBERT SST-2)
            </h3>
            <table className="mt-3 min-w-full divide-y divide-slate-200 text-xs">
              <thead className="bg-slate-50 text-left uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-2">Model</th>
                  <th className="px-4 py-2">Accuracy</th>
                  <th className="px-4 py-2">Macro F1</th>
                  <th className="px-4 py-2">Weighted F1</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {catalog.sentiment.binary_comparisons.map((row) => (
                  <tr key={row.model_name}>
                    <td className="px-4 py-2 font-mono font-medium">{row.model_name}</td>
                    <td className="px-4 py-2 tabular-nums">{row.metrics.accuracy}</td>
                    <td className="px-4 py-2 tabular-nums">{row.metrics.macro_f1}</td>
                    <td className="px-4 py-2 tabular-nums">{row.metrics.weighted_f1}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <h3 className="text-sm font-semibold text-slate-900">
              Ticket Category Classifier (Macro F1)
            </h3>
            <table className="mt-3 min-w-full divide-y divide-slate-200 text-xs">
              <thead className="bg-slate-50 text-left uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-2">Model</th>
                  <th className="px-4 py-2">Accuracy</th>
                  <th className="px-4 py-2">Macro F1</th>
                  <th className="px-4 py-2">Weighted F1</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {catalog.ticket_category.comparisons.map((row) => (
                  <tr key={row.model_name}>
                    <td className="px-4 py-2 font-mono font-medium">{row.model_name}</td>
                    <td className="px-4 py-2 tabular-nums">{row.metrics.accuracy}</td>
                    <td className="px-4 py-2 tabular-nums">{row.metrics.macro_f1}</td>
                    <td className="px-4 py-2 tabular-nums">{row.metrics.weighted_f1}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        </div>
      )}
    </div>
  );
};
