"""Real Prometheus metrics instrumentation and privacy-safe LLM/ML telemetry."""

from __future__ import annotations

import threading
import time
from typing import Any

from prometheus_client import Counter, Gauge, Histogram, generate_latest

# HTTP Metrics
HTTP_REQUESTS_TOTAL = Counter(
    "eip_http_requests_total",
    "Total HTTP requests served by the API",
    ["method", "endpoint", "status"],
)
HTTP_REQUEST_DURATION = Histogram(
    "eip_http_request_duration_seconds",
    "HTTP request latency distribution in seconds",
    ["method", "endpoint"],
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
)

# ML Metrics
ML_PREDICTIONS_TOTAL = Counter(
    "eip_ml_predictions_total",
    "Total ML/NLP/anomaly predictions executed",
    ["task_type", "model_name", "status"],
)
ML_PREDICTION_LATENCY = Histogram(
    "eip_ml_prediction_latency_seconds",
    "ML prediction latency distribution",
    ["task_type"],
)
ML_MODEL_READY = Gauge(
    "eip_ml_models_loaded",
    "Number of trained ML models available in the catalog",
)

# Privacy-safe LLM & RAG Telemetry (NEVER records prompt/response bodies or secrets!)
LLM_REQUESTS_TOTAL = Counter(
    "eip_llm_requests_total",
    "Total LLM / RAG generation requests",
    ["provider", "model_name", "outcome"],
)
LLM_TOKENS_TOTAL = Counter(
    "eip_llm_tokens_total",
    "Cumulative LLM tokens generated",
    ["provider", "model_name"],
)
LLM_LATENCY_SECONDS = Histogram(
    "eip_llm_latency_seconds",
    "LLM / RAG response latency in seconds",
    ["provider"],
    buckets=(0.1, 0.25, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0),
)


class TelemetryTracker:
    """Thread-safe in-process snapshot for authenticated monitoring APIs."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.started_at = time.time()
        self.llm_requests = 0
        self.llm_errors = 0
        self.llm_tokens = 0
        self.llm_latencies_ms: list[float] = []
        self.ml_predictions = 0
        self.ml_errors = 0
        self.rag_citations_count: list[int] = []
        self.security_blocks = 0

    def record_llm(
        self,
        *,
        provider: str,
        model_name: str,
        latency_ms: float,
        tokens: int = 0,
        citations_count: int = 0,
        error: bool = False,
        blocked: bool = False,
    ) -> None:
        outcome = "blocked" if blocked else ("error" if error else "success")
        LLM_REQUESTS_TOTAL.labels(provider=provider, model_name=model_name, outcome=outcome).inc()
        LLM_LATENCY_SECONDS.labels(provider=provider).observe(max(0.0, latency_ms / 1000.0))
        if tokens > 0:
            LLM_TOKENS_TOTAL.labels(provider=provider, model_name=model_name).inc(tokens)

        with self._lock:
            self.llm_requests += 1
            if error:
                self.llm_errors += 1
            if blocked:
                self.security_blocks += 1
            self.llm_tokens += max(0, tokens)
            self.llm_latencies_ms.append(latency_ms)
            self.llm_latencies_ms = self.llm_latencies_ms[-500:]
            self.rag_citations_count.append(citations_count)
            self.rag_citations_count = self.rag_citations_count[-500:]

    def record_ml(
        self,
        *,
        task_type: str,
        model_name: str,
        latency_ms: float,
        error: bool = False,
    ) -> None:
        status = "error" if error else "success"
        ML_PREDICTIONS_TOTAL.labels(task_type=task_type, model_name=model_name, status=status).inc()
        ML_PREDICTION_LATENCY.labels(task_type=task_type).observe(max(0.0, latency_ms / 1000.0))
        with self._lock:
            self.ml_predictions += 1
            if error:
                self.ml_errors += 1

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            avg_llm_ms = (
                round(sum(self.llm_latencies_ms) / len(self.llm_latencies_ms), 2)
                if self.llm_latencies_ms
                else 0.0
            )
            avg_citations = (
                round(sum(self.rag_citations_count) / len(self.rag_citations_count), 2)
                if self.rag_citations_count
                else 0.0
            )
            return {
                "uptime_seconds": round(time.time() - self.started_at, 1),
                "llm": {
                    "total_requests": self.llm_requests,
                    "error_count": self.llm_errors,
                    "security_blocks": self.security_blocks,
                    "total_tokens": self.llm_tokens,
                    "avg_latency_ms": avg_llm_ms,
                    "avg_citations_per_response": avg_citations,
                    "pii_logging_policy": "Prompts and responses are excluded from Prometheus labels and metric logs.",
                },
                "ml": {
                    "total_predictions": self.ml_predictions,
                    "error_count": self.ml_errors,
                },
            }


telemetry = TelemetryTracker()


def render_prometheus_metrics() -> bytes:
    """Export all registered Prometheus metrics in standard text exposition format."""
    return generate_latest()
