"""Runtime NLP customer-ticket analyzer: sentiment, category, priority, intent, NER, topics, summarization."""

from __future__ import annotations

import json
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from ai_engine.llm.local_hf import LocalHuggingFaceLLMProvider

ARTIFACTS_DIR = Path(__file__).resolve().parents[1] / "artifacts"
CATALOG_PATH = ARTIFACTS_DIR / "nlp_catalog.json"

_ENTITY_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("URL", re.compile(r"https?://[^\s<>\"']+")),
    ("MONEY", re.compile(r"(?:\$|€|£|USD\s*)\d[\d,]*(?:\.\d{2})?")),
    ("ORDER_ID", re.compile(r"\b(?:ORD|ORDER|PO)[-#]?\d{4,12}\b", re.IGNORECASE)),
    ("INVOICE_ID", re.compile(r"\b(?:INV|INVOICE)[-#]?\d{4,12}\b", re.IGNORECASE)),
    ("TICKET_ID", re.compile(r"\b(?:INC|TKT|CASE|REQ)[-#]?\d{4,12}\b", re.IGNORECASE)),
    ("DATE", re.compile(r"\b(?:\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4})\b")),
    ("PHONE", re.compile(r"\b(?:\+?\d{1,3}[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}\b")),
]

_URGENCY_RE = re.compile(
    r"\b(urgent|critical|outage|down|asap|immediately|security|breach|blocked|crash|emergency|failed)\b",
    re.IGNORECASE,
)


@lru_cache(maxsize=1)
def load_nlp_catalog() -> dict[str, Any]:
    if not CATALOG_PATH.exists():
        raise FileNotFoundError(
            "NLP catalog missing. Run `python -m nlp_engine.pipelines.train_customer_nlp` first."
        )
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


@lru_cache(maxsize=8)
def _load_artifact(filename: str) -> Any:
    return joblib.load(ARTIFACTS_DIR / filename)


@lru_cache(maxsize=1)
def _get_summarizer() -> LocalHuggingFaceLLMProvider:
    return LocalHuggingFaceLLMProvider(model_name="google/flan-t5-base", local_files_only=True)


def extract_entities(text: str) -> list[dict[str, str]]:
    """Deterministic enterprise NER extracting structured identifiers and contact entities."""
    found: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for label, pattern in _ENTITY_PATTERNS:
        for match in pattern.finditer(text):
            val = match.group(0).strip()
            key = (label, val.lower())
            if key not in seen:
                seen.add(key)
                found.append({"type": label, "value": val})
    return found[:25]


def predict_sentiment(text: str) -> dict[str, Any]:
    model = _load_artifact("sentiment_classifier.joblib")
    label = str(model.predict([text])[0])
    conf = 0.0
    probs: dict[str, float] = {}
    if hasattr(model, "predict_proba"):
        raw = model.predict_proba([text])[0]
        classes = list(model.classes_)
        probs = {str(c): round(float(p), 4) for c, p in zip(classes, raw)}
        conf = round(float(np.max(raw)), 4)
    return {"sentiment": label, "confidence": conf, "probabilities": probs}


def predict_category(text: str) -> dict[str, Any]:
    model = _load_artifact("ticket_category_classifier.joblib")
    label = str(model.predict([text])[0])
    conf = 0.0
    if hasattr(model, "predict_proba"):
        raw = model.predict_proba([text])[0]
        conf = round(float(np.max(raw)), 4)
    return {"category": label, "confidence": conf}


def predict_priority(text: str, ticket_type: str, category: str) -> dict[str, Any]:
    model = _load_artifact("ticket_priority_classifier.joblib")
    df = pd.DataFrame([{
        "text": text,
        "ticket_type": ticket_type,
        "category": category,
        "text_len": float(len(text)),
        "exclam_count": float(text.count("!")),
        "urgency_hits": float(len(_URGENCY_RE.findall(text))),
    }])
    label = str(model.predict(df)[0])
    conf = 0.0
    if hasattr(model, "predict_proba"):
        raw = model.predict_proba(df)[0]
        conf = round(float(np.max(raw)), 4)
    return {"predicted_priority": label, "confidence": conf}


def predict_intent(text: str) -> dict[str, Any]:
    model = _load_artifact("intent_classifier.joblib")
    label = str(model.predict([text])[0])
    conf = 0.0
    if hasattr(model, "predict_proba"):
        raw = model.predict_proba([text])[0]
        conf = round(float(np.max(raw)), 4)
    return {"intent": label, "confidence": conf}


def identify_topic(text: str) -> dict[str, Any]:
    bundle = _load_artifact("topic_model.joblib")
    vec = bundle["vectorizer"]
    nmf = bundle["nmf"]
    topics = bundle["topics"]
    weights = nmf.transform(vec.transform([text]))[0]
    best_idx = int(np.argmax(weights))
    return topics[best_idx]


def summarize_text(text: str, *, use_llm: bool = True) -> str:
    """Summarize a support ticket or feedback batch using local FLAN-T5 with safe fallback."""
    cleaned = text.strip()
    if len(cleaned) <= 140:
        return cleaned
    if use_llm:
        try:
            llm = _get_summarizer()
            res = llm.generate(
                prompt=f"Summarize the following customer support issue in one concise sentence:\n\n{cleaned[:1200]}",
                system_prompt="",
                temperature=0.0,
                max_new_tokens=64,
            )
            if res.text:
                return res.text
        except Exception:
            pass
    first_sentence = re.split(r"(?<=[.!?])\s+", cleaned)[0]
    return first_sentence[:220]


def analyze_ticket(
    *,
    subject: str,
    body: str,
    ticket_type: str = "Incident",
    use_llm_summary: bool = True,
) -> dict[str, Any]:
    """Run full multi-task NLP pipeline on a customer support ticket."""
    combined = f"{subject.strip()} {body.strip()}".strip()
    sent = predict_sentiment(combined)
    cat = predict_category(combined)
    prio = predict_priority(combined, ticket_type=ticket_type, category=cat["category"])
    intent = predict_intent(combined)
    topic = identify_topic(combined)
    entities = extract_entities(combined)
    summary = summarize_text(combined, use_llm=use_llm_summary)

    return {
        "sentiment": sent["sentiment"],
        "sentiment_confidence": sent["confidence"],
        "sentiment_probabilities": sent["probabilities"],
        "category": cat["category"],
        "category_confidence": cat["confidence"],
        "predicted_priority": prio["predicted_priority"],
        "priority_confidence": prio["confidence"],
        "intent": intent["intent"],
        "intent_confidence": intent["confidence"],
        "topic_label": topic["label"],
        "topic_keywords": topic["keywords"],
        "entities": entities,
        "summary": summary,
        "nlp_model_version": load_nlp_catalog()["generated_at"][:10],
    }


def detect_emerging_complaints(
    recent_labels: list[str],
    baseline_labels: list[str],
    *,
    min_recent_count: int = 2,
) -> list[dict[str, Any]]:
    """Detect emerging complaint categories/topics by comparing recent vs baseline share."""
    if not recent_labels or not baseline_labels:
        return []
    recent_counts = Counter(recent_labels)
    base_counts = Counter(baseline_labels)
    r_total = len(recent_labels)
    b_total = len(baseline_labels)

    alerts: list[dict[str, Any]] = []
    for label, r_cnt in recent_counts.items():
        if r_cnt < min_recent_count:
            continue
        r_share = r_cnt / r_total
        b_share = base_counts.get(label, 0) / b_total
        growth_ratio = (r_share / b_share) if b_share > 0 else float(r_cnt)
        if r_share > b_share * 1.25:
            alerts.append({
                "label": label,
                "recent_count": r_cnt,
                "recent_share": round(r_share, 4),
                "baseline_share": round(b_share, 4),
                "growth_factor": round(growth_ratio, 2),
            })
    alerts.sort(key=lambda item: item["growth_factor"], reverse=True)
    return alerts
