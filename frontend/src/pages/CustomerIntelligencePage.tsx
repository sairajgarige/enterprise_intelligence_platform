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
import { Button, ChartCard, EmptyState, PageHeader, Tabs } from "../components/ui";
import { useToast } from "../context/ToastContext";
import {
  CHART_COLORS,
  DARK_AXIS_LINE,
  DARK_AXIS_TICK,
  DARK_TOOLTIP_STYLE,
  SENTIMENT_CHART_COLORS,
} from "../lib/chartTheme";
import type {
  CustomerAnalytics,
  CustomerTicketItem,
  NLPCatalogResponse,
} from "../types/nlp";

type TabId = "overview" | "analyze" | "tickets" | "benchmarks";

export const CustomerIntelligencePage: React.FC = () => {
  const { notify } = useToast();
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
      notify({
        title: "Ticket analyzed",
        description: `${res.predicted_category} • ${res.predicted_sentiment}`,
        variant: "success",
      });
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
      notify({ title: "Priority confirmed", description: `Marked as ${prio.toUpperCase()}`, variant: "success" });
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
      <PageHeader
        eyebrow="Intelligence • NLP Engine"
        title="Customer Intelligence"
        description="Sentiment classification, 6-class complaint categorization, priority prediction vs confirmed business triage, intent detection, NER, topics, and FLAN-T5 summarization."
      />

      {error && <div className="eip-alert-error">{error}</div>}

      <Tabs<TabId>
        value={tab}
        onChange={setTab}
        options={[
          { id: "overview", label: "Analytics Overview", icon: BarChart2 },
          { id: "analyze", label: "Analyze Ticket", icon: Send },
          { id: "tickets", label: "Tickets", icon: MessageSquareText, badge: tickets.length },
          { id: "benchmarks", label: "Model Benchmarks", icon: AlertTriangle },
        ]}
      />

      {tab === "overview" && (
        <div className="space-y-6">
          {analytics && analytics.total_tickets === 0 ? (
            <EmptyState
              icon={MessageSquareText}
              title="No customer tickets analyzed yet"
              description='Switch to "Analyze Ticket" to run real NLP inference and populate sentiment, category, and trend analytics.'
              action={
                <Button variant="primary" onClick={() => setTab("analyze")} icon={<Send className="h-3.5 w-3.5" />}>
                  Analyze First Ticket
                </Button>
              }
            />
          ) : (
            <>
              <div className="grid gap-5 lg:grid-cols-3">
                <ChartCard title="Sentiment Distribution" subtitle="Positive / neutral / negative">
                  <div className="h-56">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={sentimentData}
                          dataKey="value"
                          nameKey="name"
                          innerRadius={46}
                          outerRadius={76}
                          paddingAngle={3}
                          stroke="none"
                        >
                          {sentimentData.map((entry) => (
                            <Cell
                              key={entry.name}
                              fill={SENTIMENT_CHART_COLORS[entry.name] ?? CHART_COLORS.violet}
                            />
                          ))}
                        </Pie>
                        <Tooltip {...DARK_TOOLTIP_STYLE} />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                </ChartCard>

                <ChartCard title="Complaint Categories" subtitle="6-class volume distribution">
                  <div className="h-56">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={categoryData} layout="vertical" margin={{ left: 10, right: 12 }}>
                        <CartesianGrid strokeDasharray="3 3" stroke={CHART_COLORS.grid} horizontal={false} />
                        <XAxis type="number" allowDecimals={false} tick={DARK_AXIS_TICK} axisLine={DARK_AXIS_LINE} tickLine={false} />
                        <YAxis type="category" dataKey="name" width={115} tick={{ fill: "#A1A1AA", fontSize: 10.5 }} axisLine={false} tickLine={false} />
                        <Tooltip {...DARK_TOOLTIP_STYLE} />
                        <Bar dataKey="value" fill={CHART_COLORS.violet} radius={[0, 6, 6, 0]} barSize={16} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </ChartCard>

                <ChartCard title="Predicted Priority" subtitle="ML-estimated triage urgency">
                  <div className="h-56">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={priorityData}>
                        <CartesianGrid strokeDasharray="3 3" stroke={CHART_COLORS.grid} vertical={false} />
                        <XAxis dataKey="name" tick={DARK_AXIS_TICK} axisLine={DARK_AXIS_LINE} tickLine={false} />
                        <YAxis allowDecimals={false} tick={DARK_AXIS_TICK} axisLine={false} tickLine={false} />
                        <Tooltip {...DARK_TOOLTIP_STYLE} />
                        <Bar dataKey="value" fill={CHART_COLORS.cyan} radius={[6, 6, 0, 0]} barSize={32} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </ChartCard>
              </div>

              <ChartCard title="Customer Feedback Trends" subtitle="Sentiment trajectory over time">
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={analytics?.feedback_trends ?? []}>
                      <CartesianGrid strokeDasharray="3 3" stroke={CHART_COLORS.grid} vertical={false} />
                      <XAxis dataKey="date" tick={DARK_AXIS_TICK} axisLine={DARK_AXIS_LINE} tickLine={false} />
                      <YAxis allowDecimals={false} tick={DARK_AXIS_TICK} axisLine={false} tickLine={false} />
                      <Tooltip {...DARK_TOOLTIP_STYLE} />
                      <Legend wrapperStyle={{ fontSize: "11px" }} />
                      <Line type="monotone" dataKey="positive" stroke={CHART_COLORS.emerald} strokeWidth={2} dot={false} />
                      <Line type="monotone" dataKey="neutral" stroke={CHART_COLORS.slate} strokeWidth={2} dot={false} />
                      <Line type="monotone" dataKey="negative" stroke={CHART_COLORS.coral} strokeWidth={2} dot={false} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </ChartCard>
            </>
          )}
        </div>
      )}

      {tab === "analyze" && (
        <div className="grid gap-5 lg:grid-cols-2">
          <section className="eip-panel p-6">
            <h3 className="text-sm font-semibold text-ink-primary">Analyze &amp; Ingest Support Ticket</h3>
            <p className="mt-0.5 text-xs text-ink-muted">
              Runs sentiment, category, priority, intent, NER, topic modeling, and FLAN-T5 summary.
            </p>
            <form onSubmit={handleAnalyze} className="mt-5 space-y-4">
              <div>
                <label className="eip-label mb-1.5">Subject</label>
                <input
                  type="text"
                  required
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  placeholder="Urgent: Invoice INV-40219 double billed"
                  className="eip-input"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="eip-label mb-1.5">Type</label>
                  <select
                    value={ticketType}
                    onChange={(e) => setTicketType(e.target.value)}
                    className="eip-select w-full"
                  >
                    <option value="Incident">Incident</option>
                    <option value="Request">Request</option>
                    <option value="Problem">Problem</option>
                    <option value="Change">Change</option>
                  </select>
                </div>
                <div>
                  <label className="eip-label mb-1.5">Channel</label>
                  <select
                    value={channel}
                    onChange={(e) => setChannel(e.target.value)}
                    className="eip-select w-full"
                  >
                    <option value="email">Email</option>
                    <option value="chat">Chat</option>
                    <option value="web">Web</option>
                    <option value="phone">Phone</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="eip-label mb-1.5">Ticket Body</label>
                <textarea
                  required
                  rows={5}
                  value={body}
                  onChange={(e) => setBody(e.target.value)}
                  placeholder="Describe the customer issue including order IDs, amounts, or error messages…"
                  className="eip-input"
                />
              </div>
              <Button
                type="submit"
                variant="primary"
                loading={loading}
                className="w-full"
                icon={<Send className="h-3.5 w-3.5" />}
              >
                {loading ? "Running NLP pipeline…" : "Analyze & Save Ticket"}
              </Button>
            </form>
          </section>

          <section className="eip-panel p-6">
            <h3 className="text-sm font-semibold text-ink-primary">NLP Analysis Output</h3>
            {!analyzed ? (
              <div className="mt-6">
                <EmptyState
                  icon={MessageSquareText}
                  title="Awaiting ticket submission"
                  description="Structured NLP predictions and extracted entities will appear here."
                />
              </div>
            ) : (
              <div className="mt-4 space-y-4 text-sm">
                <div className="grid grid-cols-2 gap-3 rounded-xl border border-line bg-surface-secondary p-4 text-xs">
                  <div>
                    <span className="text-ink-muted">Sentiment</span>
                    <p className="mt-1 font-semibold capitalize text-ink-primary">
                      {analyzed.predicted_sentiment}{" "}
                      <span className="font-mono text-ink-secondary">
                        ({Math.round((analyzed.sentiment_confidence ?? 0) * 100)}%)
                      </span>
                    </p>
                  </div>
                  <div>
                    <span className="text-ink-muted">Category</span>
                    <p className="mt-1 font-semibold text-ink-primary">
                      {analyzed.predicted_category}
                    </p>
                  </div>
                  <div>
                    <span className="text-ink-muted">Predicted Priority (ML)</span>
                    <p className="mt-1 font-semibold uppercase text-violet-300">
                      {analyzed.predicted_priority}{" "}
                      <span className="font-mono text-ink-secondary">
                        ({Math.round((analyzed.priority_confidence ?? 0) * 100)}%)
                      </span>
                    </p>
                  </div>
                  <div>
                    <span className="text-ink-muted">Intent</span>
                    <p className="mt-1 font-mono text-[11px] font-medium text-cyan-300">
                      {analyzed.predicted_intent}
                    </p>
                  </div>
                </div>
                <div>
                  <span className="eip-label mb-1.5">Summary (FLAN-T5)</span>
                  <p className="rounded-xl border border-line bg-surface-secondary/70 p-3.5 text-xs leading-relaxed text-ink-secondary">
                    {analyzed.summary}
                  </p>
                </div>
                <div>
                  <span className="eip-label mb-1.5">
                    Topic • <span className="text-ink-primary">{analyzed.topic_label}</span>
                  </span>
                  <div className="flex flex-wrap gap-1.5">
                    {analyzed.topic_keywords.map((kw) => (
                      <span
                        key={kw}
                        className="rounded-md border border-line bg-surface-secondary px-2 py-0.5 text-[11px] text-ink-secondary"
                      >
                        {kw}
                      </span>
                    ))}
                  </div>
                </div>
                {analyzed.entities_json.length > 0 && (
                  <div>
                    <span className="eip-label mb-1.5">Extracted Entities (NER)</span>
                    <div className="flex flex-wrap gap-1.5">
                      {analyzed.entities_json.map((ent, idx) => (
                        <span
                          key={idx}
                          className="rounded-md border border-violet-500/25 bg-violet-500/10 px-2 py-0.5 font-mono text-[11px] text-violet-200"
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
          <div className="flex flex-wrap gap-2">
            <select
              value={sentimentFilter}
              onChange={(e) => setSentimentFilter(e.target.value)}
              className="eip-select py-1.5 text-xs"
            >
              <option value="">All Sentiments</option>
              <option value="positive">Positive</option>
              <option value="neutral">Neutral</option>
              <option value="negative">Negative</option>
            </select>
            <select
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="eip-select py-1.5 text-xs"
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
              className="eip-select py-1.5 text-xs"
            >
              <option value="">All Predicted Priorities</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>
          </div>

          <section className="eip-panel overflow-hidden">
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-line-subtle text-sm">
                <thead className="eip-table-head">
                  <tr>
                    <th className="px-5 py-3">Subject</th>
                    <th className="px-5 py-3">Category</th>
                    <th className="px-5 py-3">Sentiment</th>
                    <th className="px-5 py-3">Predicted Priority</th>
                    <th className="px-5 py-3">Confirmed Priority</th>
                  </tr>
                </thead>
                <tbody className="eip-table-body">
                  {tickets.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="p-8">
                        <EmptyState compact title="No tickets match the current filter" />
                      </td>
                    </tr>
                  ) : (
                    tickets.map((t) => (
                      <tr
                        key={t.id}
                        onClick={() => setSelectedTicket(t)}
                        className={`cursor-pointer transition hover:bg-white/[0.03] ${
                          selectedTicket?.id === t.id ? "bg-violet-500/[0.06]" : ""
                        }`}
                      >
                        <td className="px-5 py-3.5 font-medium text-ink-primary">{t.subject}</td>
                        <td className="px-5 py-3.5 text-xs text-ink-secondary">{t.predicted_category}</td>
                        <td className="px-5 py-3.5 text-xs capitalize text-ink-secondary">
                          {t.predicted_sentiment}
                        </td>
                        <td className="px-5 py-3.5">
                          <StatusBadge status={t.predicted_priority ?? "not_configured"} />
                        </td>
                        <td className="px-5 py-3.5 font-mono text-xs font-medium uppercase text-ink-primary">
                          {t.confirmed_priority ?? (
                            <span className="text-ink-muted">Unconfirmed</span>
                          )}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </section>

          {selectedTicket?.id && (
            <section className="rounded-xl border border-violet-500/30 bg-surface-card p-5 shadow-panel">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h4 className="text-sm font-semibold text-ink-primary">{selectedTicket.subject}</h4>
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <span className="text-ink-muted">Confirm business priority:</span>
                  {(["low", "medium", "high"] as const).map((p) => (
                    <button
                      key={p}
                      type="button"
                      onClick={() => void handleConfirmPriority(selectedTicket.id!, p)}
                      className={`rounded-lg border px-2.5 py-1 text-[11px] font-medium uppercase transition ${
                        selectedTicket.confirmed_priority === p
                          ? "border-violet-500/50 bg-violet-600 text-white"
                          : "border-line bg-surface-secondary text-ink-secondary hover:border-line-strong hover:text-ink-primary"
                      }`}
                    >
                      {p}
                    </button>
                  ))}
                </div>
              </div>
              <p className="mt-3 text-xs leading-relaxed text-ink-secondary">
                {selectedTicket.body}
              </p>
            </section>
          )}
        </div>
      )}

      {tab === "benchmarks" && catalog && (
        <div className="space-y-5">
          <section className="eip-panel overflow-hidden">
            <div className="border-b border-line px-5 py-3.5">
              <h3 className="text-sm font-semibold text-ink-primary">
                Sentiment Benchmark — Binary Pos/Neg (incl. DistilBERT SST-2)
              </h3>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-line-subtle text-xs">
                <thead className="eip-table-head">
                  <tr>
                    <th className="px-5 py-2.5">Model</th>
                    <th className="px-5 py-2.5">Accuracy</th>
                    <th className="px-5 py-2.5">Macro F1</th>
                    <th className="px-5 py-2.5">Weighted F1</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line-subtle">
                  {catalog.sentiment.binary_comparisons.map((row) => (
                    <tr key={row.model_name} className="hover:bg-white/[0.02]">
                      <td className="px-5 py-3 font-mono font-medium text-violet-300">{row.model_name}</td>
                      <td className="px-5 py-3 font-mono text-ink-secondary tabular-nums">{row.metrics.accuracy}</td>
                      <td className="px-5 py-3 font-mono font-semibold text-ink-primary tabular-nums">{row.metrics.macro_f1}</td>
                      <td className="px-5 py-3 font-mono text-ink-secondary tabular-nums">{row.metrics.weighted_f1}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="eip-panel overflow-hidden">
            <div className="border-b border-line px-5 py-3.5">
              <h3 className="text-sm font-semibold text-ink-primary">
                Ticket Category Classifier (Macro F1)
              </h3>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-line-subtle text-xs">
                <thead className="eip-table-head">
                  <tr>
                    <th className="px-5 py-2.5">Model</th>
                    <th className="px-5 py-2.5">Accuracy</th>
                    <th className="px-5 py-2.5">Macro F1</th>
                    <th className="px-5 py-2.5">Weighted F1</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line-subtle">
                  {catalog.ticket_category.comparisons.map((row) => (
                    <tr key={row.model_name} className="hover:bg-white/[0.02]">
                      <td className="px-5 py-3 font-mono font-medium text-violet-300">{row.model_name}</td>
                      <td className="px-5 py-3 font-mono text-ink-secondary tabular-nums">{row.metrics.accuracy}</td>
                      <td className="px-5 py-3 font-mono font-semibold text-ink-primary tabular-nums">{row.metrics.macro_f1}</td>
                      <td className="px-5 py-3 font-mono text-ink-secondary tabular-nums">{row.metrics.weighted_f1}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      )}
    </div>
  );
};
