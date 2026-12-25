export interface CustomerTicketItem {
  id: string | null;
  subject: string;
  body: string;
  channel: string;
  ticket_type: string;
  predicted_sentiment: string | null;
  sentiment_confidence: number | null;
  predicted_category: string | null;
  category_confidence: number | null;
  predicted_priority: "low" | "medium" | "high" | null;
  priority_confidence: number | null;
  predicted_intent: string | null;
  intent_confidence: number | null;
  topic_label: string | null;
  topic_keywords: string[];
  entities_json: Array<{ type: string; value: string }>;
  summary: string | null;
  nlp_model_version: string | null;
  confirmed_priority: "low" | "medium" | "high" | null;
  confirmed_at: string | null;
  created_at: string | null;
}

export interface CustomerAnalytics {
  total_tickets: number;
  sentiment_distribution: Record<string, number>;
  category_distribution: Record<string, number>;
  predicted_priority_distribution: Record<string, number>;
  confirmed_priority_distribution: Record<string, number>;
  frequent_issues: Array<{ issue: string; count: number }>;
  feedback_trends: Array<{ date: string; positive: number; neutral: number; negative: number }>;
  emerging_complaints: Array<{
    label: string;
    recent_count: number;
    recent_share: number;
    baseline_share: number;
    growth_factor: number;
  }>;
}

export interface NLPModelEvalMetrics {
  accuracy: number;
  macro_f1: number;
  weighted_f1: number;
  labels: string[];
  per_class: Record<string, { precision: number; recall: number; f1: number; support: number }>;
  confusion_matrix: number[][];
}

export interface NLPCatalogResponse {
  generated_at: string;
  sentiment: {
    champion_model: string;
    three_class_comparisons: Array<{ model_name: string; metrics: NLPModelEvalMetrics }>;
    binary_comparisons: Array<{ model_name: string; metrics: NLPModelEvalMetrics; note?: string }>;
  };
  ticket_category: {
    champion_model: string;
    labels: string[];
    comparisons: Array<{ model_name: string; metrics: NLPModelEvalMetrics }>;
  };
  ticket_priority: {
    champion_model: string;
    metrics: NLPModelEvalMetrics;
    note: string;
  };
  intent_detection: {
    champion_model: string;
    num_intents: number;
    accuracy: number;
    macro_f1: number;
    weighted_f1: number;
  };
  topics: {
    num_topics: number;
    topics: Array<{ topic_id: number; label: string; keywords: string[] }>;
  };
}
