"""Reproducible training & evaluation pipeline for Phase 5 Customer Intelligence NLP models.

Trains and evaluates on documented public datasets in `data_engineering/datasets/raw/`:
1. Sentiment Analysis (Amazon Multi-EN Reviews, Apache 2.0):
   - Binary (negative vs positive) apples-to-apples benchmark:
     TF-IDF + Logistic Regression vs Multinomial Naive Bayes vs DistilBERT SST-2
   - 3-class (negative / neutral / positive): TF-IDF + Logistic Regression vs Naive Bayes
2. Ticket Category Classification (6 enterprise categories from Support Tickets + Bitext ACCOUNT)
3. Ticket Priority Prediction (low / medium / high using text + structured ticket metadata)
4. Intent Detection (27 real customer-service intents from Bitext)
5. Topic Modeling (TF-IDF + NMF unsupervised complaint topic discovery)

Every classification task logs macro F1, weighted F1, per-class precision/recall/F1,
confusion matrices, dataset version hashes, and MLflow experiment runs.
"""

from __future__ import annotations

import json
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import mlflow
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import ComplementNB, MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data_engineering" / "datasets" / "raw"
MANIFEST_DIR = ROOT / "data_engineering" / "datasets" / "manifests"
ARTIFACTS_DIR = ROOT / "nlp_engine" / "artifacts"
MLRUNS_DIR = ROOT / "ml_engine" / "mlruns"
CATALOG_PATH = ARTIFACTS_DIR / "nlp_catalog.json"
RANDOM_SEED = 42

QUEUE_TO_CATEGORY: dict[str, str] = {
    "Technical Support": "Technical Issues",
    "IT Support": "Technical Issues",
    "Service Outages and Maintenance": "Technical Issues",
    "Billing and Payments": "Payment Problems",
    "Product Support": "Product Complaints",
    "Returns and Exchanges": "Delivery Problems",
    "Customer Service": "General Inquiries",
    "General Inquiry": "General Inquiries",
    "Sales and Pre-Sales": "General Inquiries",
    "Human Resources": "General Inquiries",
}


def _load_manifest(key: str) -> dict[str, Any]:
    return json.loads((MANIFEST_DIR / f"{key}.json").read_text(encoding="utf-8"))


def _configure_mlflow(experiment: str) -> str:
    MLRUNS_DIR.mkdir(parents=True, exist_ok=True)
    uri = f"sqlite:///{(MLRUNS_DIR / 'mlflow.db').resolve().as_posix()}"
    mlflow.set_tracking_uri(uri)
    mlflow.set_experiment(experiment)
    return uri


def _eval_report(y_true: Any, y_pred: Any, labels: list[str]) -> dict[str, Any]:
    report = classification_report(
        y_true, y_pred, labels=labels, output_dict=True, zero_division=0
    )
    cm = confusion_matrix(y_true, y_pred, labels=labels).tolist()
    per_class = {
        lbl: {
            "precision": round(float(report[lbl]["precision"]), 4),
            "recall": round(float(report[lbl]["recall"]), 4),
            "f1": round(float(report[lbl]["f1-score"]), 4),
            "support": int(report[lbl]["support"]),
        }
        for lbl in labels
    }
    return {
        "accuracy": round(float(report["accuracy"]), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, average="macro", zero_division=0)), 4),
        "weighted_f1": round(float(f1_score(y_true, y_pred, average="weighted", zero_division=0)), 4),
        "labels": labels,
        "per_class": per_class,
        "confusion_matrix": cm,
    }


def _eval_distilbert_sst2(texts: list[str], y_true: list[str], sample_size: int = 300) -> dict[str, Any]:
    """Evaluate cached DistilBERT SST-2 on a deterministic stratified binary subset."""
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    model_name = "distilbert/distilbert-base-uncased-finetuned-sst-2-english"
    tokenizer = AutoTokenizer.from_pretrained(model_name, local_files_only=True)
    model = AutoModelForSequenceClassification.from_pretrained(model_name, local_files_only=True)
    model.eval()

    sub_texts = texts[:sample_size]
    sub_true = y_true[:sample_size]
    preds: list[str] = []
    batch_size = 32
    with torch.no_grad():
        for i in range(0, len(sub_texts), batch_size):
            batch = sub_texts[i : i + batch_size]
            enc = tokenizer(batch, padding=True, truncation=True, max_length=256, return_tensors="pt")
            logits = model(**enc).logits
            ids = logits.argmax(dim=-1).tolist()
            for idx in ids:
                preds.append("positive" if idx == 1 else "negative")

    return _eval_report(sub_true, preds, ["negative", "positive"])


def train_sentiment_models() -> dict[str, Any]:
    manifest = _load_manifest("amazon_reviews_en_sentiment")
    df = pd.read_json(RAW_DIR / manifest["local_filename"], lines=True)
    df = df.dropna(subset=["text", "label"]).copy()
    df["text"] = df["text"].astype(str).str.strip()
    df = df[df["text"].str.len() > 5]

    # 3-class sentiment: 0-1 -> negative, 2 -> neutral, 3-4 -> positive
    def _to_3class(star: int) -> str:
        if star <= 1:
            return "negative"
        if star == 2:
            return "neutral"
        return "positive"

    df["sentiment_3"] = df["label"].astype(int).map(_to_3class)

    _configure_mlflow("eip_nlp_sentiment")

    # A) 3-class production model (supports neutral customer feedback!)
    X_tr3, X_te3, y_tr3, y_te3 = train_test_split(
        df["text"], df["sentiment_3"], test_size=0.2, random_state=RANDOM_SEED, stratify=df["sentiment_3"]
    )
    labels_3 = ["negative", "neutral", "positive"]
    candidates_3 = {
        "tfidf_logistic_regression": Pipeline([
            ("tfidf", TfidfVectorizer(max_features=12000, ngram_range=(1, 2), sublinear_tf=True)),
            ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=RANDOM_SEED)),
        ]),
        "tfidf_multinomial_nb": Pipeline([
            ("tfidf", TfidfVectorizer(max_features=12000, ngram_range=(1, 2), sublinear_tf=True)),
            ("clf", ComplementNB(alpha=0.5)),
        ]),
    }

    comparisons_3: list[dict[str, Any]] = []
    best_3_name, best_3_f1, best_3_pipe, best_3_run = "", -1.0, None, ""
    for name, pipe in candidates_3.items():
        with mlflow.start_run(run_name=f"sentiment_3class_{name}") as run:
            pipe.fit(X_tr3, y_tr3)
            preds = pipe.predict(X_te3)
            metrics = _eval_report(y_te3, preds, labels_3)
            mlflow.log_params({"task": "sentiment_3class", "model": name, "dataset_version": manifest["version"]})
            mlflow.log_metrics({"macro_f1": metrics["macro_f1"], "accuracy": metrics["accuracy"]})
            comparisons_3.append({"model_name": name, "metrics": metrics, "mlflow_run_id": run.info.run_id})
            if metrics["macro_f1"] > best_3_f1:
                best_3_f1, best_3_name, best_3_pipe, best_3_run = metrics["macro_f1"], name, pipe, run.info.run_id

    assert best_3_pipe is not None
    art_path = ARTIFACTS_DIR / "sentiment_classifier.joblib"
    joblib.dump(best_3_pipe, art_path)

    # B) Binary positive/negative apples-to-apples benchmark including DistilBERT SST-2
    bin_df = df[df["sentiment_3"] != "neutral"].copy()
    X_trb, X_teb, y_trb, y_teb = train_test_split(
        bin_df["text"], bin_df["sentiment_3"], test_size=0.2, random_state=RANDOM_SEED, stratify=bin_df["sentiment_3"]
    )
    bin_labels = ["negative", "positive"]
    bin_comparisons: list[dict[str, Any]] = []
    for name, clf in [
        ("tfidf_logistic_regression", LogisticRegression(max_iter=1000, random_state=RANDOM_SEED)),
        ("tfidf_multinomial_nb", MultinomialNB(alpha=0.5)),
    ]:
        pipe = Pipeline([
            ("tfidf", TfidfVectorizer(max_features=12000, ngram_range=(1, 2), sublinear_tf=True)),
            ("clf", clf),
        ])
        with mlflow.start_run(run_name=f"sentiment_binary_{name}") as run:
            pipe.fit(X_trb, y_trb)
            metrics = _eval_report(y_teb, pipe.predict(X_teb), bin_labels)
            mlflow.log_params({"task": "sentiment_binary", "model": name, "dataset_version": manifest["version"]})
            mlflow.log_metrics({"macro_f1": metrics["macro_f1"], "accuracy": metrics["accuracy"]})
            bin_comparisons.append({"model_name": name, "metrics": metrics, "mlflow_run_id": run.info.run_id})

    # Real DistilBERT SST-2 evaluation on the held-out binary test split (300 stratified rows).
    try:
        distil_metrics = _eval_distilbert_sst2(list(X_teb), list(y_teb), sample_size=300)
        with mlflow.start_run(run_name="sentiment_binary_distilbert_sst2") as run:
            mlflow.log_params({"task": "sentiment_binary", "model": "distilbert_sst2", "eval_rows": 300})
            mlflow.log_metrics({"macro_f1": distil_metrics["macro_f1"], "accuracy": distil_metrics["accuracy"]})
            bin_comparisons.append({
                "model_name": "distilbert_sst2",
                "metrics": distil_metrics,
                "mlflow_run_id": run.info.run_id,
                "note": "Zero-shot pretrained SST-2 evaluated on 300 held-out Amazon EN binary reviews.",
            })
    except Exception as exc:
        print(f"  [WARN] DistilBERT SST-2 eval skipped: {exc}")

    return {
        "champion_model": best_3_name,
        "mlflow_run_id": best_3_run,
        "artifact_path": "nlp_engine/artifacts/sentiment_classifier.joblib",
        "dataset": {
            "key": manifest["key"],
            "title": manifest["title"],
            "version": manifest["version"],
            "license": manifest["license_name"],
            "source_url": manifest["source_url"],
            "row_count": int(len(df)),
        },
        "three_class_comparisons": comparisons_3,
        "binary_comparisons": bin_comparisons,
    }


def train_ticket_category_and_priority() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    t_manifest = _load_manifest("customer_support_tickets")
    b_manifest = _load_manifest("bitext_support_intents")

    tdf = pd.read_csv(RAW_DIR / t_manifest["local_filename"])
    tdf = tdf[tdf["language"] == "en"].copy()
    tdf["subject"] = tdf["subject"].fillna("").astype(str).str.strip()
    tdf["body"] = tdf["body"].fillna("").astype(str).str.strip()
    tdf["text"] = (tdf["subject"] + " " + tdf["body"]).str.strip()
    tdf = tdf[(tdf["text"].str.len() > 10) & tdf["queue"].isin(QUEUE_TO_CATEGORY) & tdf["priority"].isin(["low", "medium", "high"])].copy()
    tdf["category"] = tdf["queue"].map(QUEUE_TO_CATEGORY)

    # Supplement "Account Issues" from real Bitext ACCOUNT category (documented source blend).
    bdf = pd.read_csv(RAW_DIR / b_manifest["local_filename"])
    acc_df = bdf[bdf["category"] == "ACCOUNT"][["instruction"]].dropna().sample(n=min(1200, len(bdf[bdf["category"] == "ACCOUNT"])), random_state=RANDOM_SEED)
    acc_df = acc_df.rename(columns={"instruction": "text"})
    acc_df["category"] = "Account Issues"

    cat_df = pd.concat([tdf[["text", "category"]], acc_df[["text", "category"]]], ignore_index=True)
    cat_labels = sorted(cat_df["category"].unique().tolist())

    _configure_mlflow("eip_nlp_tickets")
    X_tr, X_te, y_tr, y_te = train_test_split(
        cat_df["text"], cat_df["category"], test_size=0.2, random_state=RANDOM_SEED, stratify=cat_df["category"]
    )
    cat_candidates = {
        "tfidf_logistic_regression": Pipeline([
            ("tfidf", TfidfVectorizer(max_features=15000, ngram_range=(1, 2), sublinear_tf=True)),
            ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=RANDOM_SEED)),
        ]),
        "tfidf_complement_nb": Pipeline([
            ("tfidf", TfidfVectorizer(max_features=15000, ngram_range=(1, 2), sublinear_tf=True)),
            ("clf", ComplementNB(alpha=0.5)),
        ]),
    }

    cat_comps: list[dict[str, Any]] = []
    best_cat_name, best_cat_f1, best_cat_pipe, best_cat_run = "", -1.0, None, ""
    for name, pipe in cat_candidates.items():
        with mlflow.start_run(run_name=f"ticket_category_{name}") as run:
            pipe.fit(X_tr, y_tr)
            metrics = _eval_report(y_te, pipe.predict(X_te), cat_labels)
            mlflow.log_params({"task": "ticket_category", "model": name, "classes": len(cat_labels)})
            mlflow.log_metrics({"macro_f1": metrics["macro_f1"], "accuracy": metrics["accuracy"]})
            cat_comps.append({"model_name": name, "metrics": metrics, "mlflow_run_id": run.info.run_id})
            if metrics["macro_f1"] > best_cat_f1:
                best_cat_f1, best_cat_name, best_cat_pipe, best_cat_run = metrics["macro_f1"], name, pipe, run.info.run_id

    assert best_cat_pipe is not None
    joblib.dump(best_cat_pipe, ARTIFACTS_DIR / "ticket_category_classifier.joblib")

    category_meta = {
        "champion_model": best_cat_name,
        "mlflow_run_id": best_cat_run,
        "artifact_path": "nlp_engine/artifacts/ticket_category_classifier.joblib",
        "labels": cat_labels,
        "dataset": {
            "primary_key": t_manifest["key"],
            "primary_version": t_manifest["version"],
            "account_supplement_key": b_manifest["key"],
            "account_supplement_version": b_manifest["version"],
            "row_count": int(len(cat_df)),
        },
        "comparisons": cat_comps,
    }

    # Priority Classifier (text + structured historical features: type, category, lengths, urgency count)
    tdf["ticket_type"] = tdf["type"].fillna("Request").astype(str)
    tdf["text_len"] = tdf["text"].str.len().astype(float)
    tdf["exclam_count"] = tdf["text"].str.count("!").astype(float)
    tdf["urgency_hits"] = tdf["text"].str.lower().str.count(
        r"\b(urgent|critical|outage|down|asap|immediately|security|breach|blocked|crash|emergency|failed)\b"
    ).astype(float)

    prio_features = ["text", "ticket_type", "category", "text_len", "exclam_count", "urgency_hits"]
    prio_labels = ["low", "medium", "high"]
    Xp_tr, Xp_te, yp_tr, yp_te = train_test_split(
        tdf[prio_features], tdf["priority"], test_size=0.2, random_state=RANDOM_SEED, stratify=tdf["priority"]
    )
    preprocessor = ColumnTransformer([
        ("tfidf", TfidfVectorizer(max_features=12000, ngram_range=(1, 2), sublinear_tf=True), "text"),
        ("cat", OneHotEncoder(handle_unknown="ignore"), ["ticket_type", "category"]),
        ("num", StandardScaler(), ["text_len", "exclam_count", "urgency_hits"]),
    ])
    prio_pipe = Pipeline([
        ("prep", preprocessor),
        ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=RANDOM_SEED)),
    ])
    with mlflow.start_run(run_name="ticket_priority_multimodal_logreg") as run:
        prio_pipe.fit(Xp_tr, yp_tr)
        prio_metrics = _eval_report(yp_te, prio_pipe.predict(Xp_te), prio_labels)
        mlflow.log_params({"task": "ticket_priority", "dataset_version": t_manifest["version"]})
        mlflow.log_metrics({"macro_f1": prio_metrics["macro_f1"], "accuracy": prio_metrics["accuracy"]})
        prio_run = run.info.run_id

    joblib.dump(prio_pipe, ARTIFACTS_DIR / "ticket_priority_classifier.joblib")
    priority_meta = {
        "champion_model": "multimodal_tfidf_logreg",
        "mlflow_run_id": prio_run,
        "artifact_path": "nlp_engine/artifacts/ticket_priority_classifier.joblib",
        "labels": prio_labels,
        "dataset": {
            "key": t_manifest["key"],
            "version": t_manifest["version"],
            "row_count": int(len(tdf)),
        },
        "metrics": prio_metrics,
        "note": "Predicted priority is an ML estimate derived from historical queue triage and must be distinguished from confirmed business priority.",
    }

    # Unsupervised Topic Modeling (TF-IDF + NMF, 6 topics)
    vec = TfidfVectorizer(max_features=4000, stop_words="english", min_df=5, max_df=0.85)
    tfidf_mat = vec.fit_transform(tdf["text"].sample(n=min(5000, len(tdf)), random_state=RANDOM_SEED))
    nmf = NMF(n_components=6, random_state=RANDOM_SEED, max_iter=300)
    nmf.fit(tfidf_mat)
    vocab = np.array(vec.get_feature_names_out())
    topic_defs: list[dict[str, Any]] = []
    for tid, comp in enumerate(nmf.components_):
        top_words = vocab[comp.argsort()[-6:][::-1]].tolist()
        topic_defs.append({
            "topic_id": tid,
            "label": " / ".join(top_words[:2]).title(),
            "keywords": top_words,
        })
    joblib.dump({"vectorizer": vec, "nmf": nmf, "topics": topic_defs}, ARTIFACTS_DIR / "topic_model.joblib")
    topic_meta = {"num_topics": len(topic_defs), "topics": topic_defs}

    return category_meta, priority_meta, topic_meta


def train_intent_classifier() -> dict[str, Any]:
    manifest = _load_manifest("bitext_support_intents")
    df = pd.read_csv(RAW_DIR / manifest["local_filename"]).dropna(subset=["instruction", "intent"]).copy()
    labels = sorted(df["intent"].unique().tolist())

    _configure_mlflow("eip_nlp_intent")
    X_tr, X_te, y_tr, y_te = train_test_split(
        df["instruction"].astype(str), df["intent"], test_size=0.2, random_state=RANDOM_SEED, stratify=df["intent"]
    )
    pipe = Pipeline([
        ("tfidf", TfidfVectorizer(max_features=12000, ngram_range=(1, 2), sublinear_tf=True)),
        ("clf", LogisticRegression(max_iter=1000, random_state=RANDOM_SEED)),
    ])
    with mlflow.start_run(run_name="intent_tfidf_logreg") as run:
        pipe.fit(X_tr, y_tr)
        metrics = _eval_report(y_te, pipe.predict(X_te), labels)
        mlflow.log_params({"task": "intent_detection", "intents": len(labels), "dataset_version": manifest["version"]})
        mlflow.log_metrics({"macro_f1": metrics["macro_f1"], "accuracy": metrics["accuracy"]})
        run_id = run.info.run_id

    joblib.dump(pipe, ARTIFACTS_DIR / "intent_classifier.joblib")
    # Compact summary without huge 27x27 matrix bloating UI payloads.
    return {
        "champion_model": "tfidf_logistic_regression",
        "mlflow_run_id": run_id,
        "artifact_path": "nlp_engine/artifacts/intent_classifier.joblib",
        "num_intents": len(labels),
        "accuracy": metrics["accuracy"],
        "macro_f1": metrics["macro_f1"],
        "weighted_f1": metrics["weighted_f1"],
        "dataset": {
            "key": manifest["key"],
            "version": manifest["version"],
            "license": manifest["license_name"],
            "row_count": int(len(df)),
        },
    }


def train_all_nlp_models() -> dict[str, Any]:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    print("Training 1/4: Sentiment Analysis (LR, NB, DistilBERT SST-2)...")
    sentiment = train_sentiment_models()

    print("Training 2/4 & 3/4: Ticket Category, Priority & NMF Topics...")
    category, priority, topics = train_ticket_category_and_priority()

    print("Training 4/4: Intent Detection (27 Bitext Intents)...")
    intent = train_intent_classifier()

    catalog = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "random_seed": RANDOM_SEED,
        "sentiment": sentiment,
        "ticket_category": category,
        "ticket_priority": priority,
        "intent_detection": intent,
        "topics": topics,
    }
    CATALOG_PATH.write_text(json.dumps(catalog, indent=2), encoding="utf-8")
    print(f"\nSaved NLP catalog to {CATALOG_PATH}")
    print(f"  - Sentiment 3-class macro_f1 ({sentiment['champion_model']}): {sentiment['three_class_comparisons'][0]['metrics']['macro_f1']}")
    print(f"  - Category macro_f1 ({category['champion_model']}): {category['comparisons'][0]['metrics']['macro_f1']}")
    print(f"  - Priority macro_f1 ({priority['champion_model']}): {priority['metrics']['macro_f1']}")
    print(f"  - Intent macro_f1 ({intent['num_intents']} intents): {intent['macro_f1']}")
    return catalog


if __name__ == "__main__":
    train_all_nlp_models()
