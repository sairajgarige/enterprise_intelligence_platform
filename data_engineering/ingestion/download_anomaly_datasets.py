"""Download and SHA-256 version Numenta Anomaly Benchmark (NAB) AWS CloudWatch datasets."""

from __future__ import annotations

import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

DATASETS_ROOT = Path(__file__).resolve().parents[1] / "datasets"
RAW_DIR = DATASETS_ROOT / "raw"
MANIFEST_DIR = DATASETS_ROOT / "manifests"

NAB_BASE = "https://raw.githubusercontent.com/numenta/NAB/master"

NAB_SPECS = [
    {
        "key": "nab_ec2_cpu",
        "title": "NAB AWS EC2 CPU Utilization (24ae8d)",
        "nab_path": "realAWSCloudwatch/ec2_cpu_utilization_24ae8d.csv",
        "metric_name": "ec2_cpu_utilization_pct",
        "url": f"{NAB_BASE}/data/realAWSCloudwatch/ec2_cpu_utilization_24ae8d.csv",
        "local_filename": "nab_ec2_cpu_24ae8d.csv",
    },
    {
        "key": "nab_rds_cpu",
        "title": "NAB AWS RDS CPU Utilization (e47b3b)",
        "nab_path": "realAWSCloudwatch/rds_cpu_utilization_e47b3b.csv",
        "metric_name": "rds_cpu_utilization_pct",
        "url": f"{NAB_BASE}/data/realAWSCloudwatch/rds_cpu_utilization_e47b3b.csv",
        "local_filename": "nab_rds_cpu_e47b3b.csv",
    },
]

NAB_WINDOWS_URL = f"{NAB_BASE}/labels/combined_windows.json"


def _fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "EnterpriseIntelligencePlatform/0.6"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        return resp.read()


def download_anomaly_datasets(force: bool = False) -> dict[str, Any]:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST_DIR.mkdir(parents=True, exist_ok=True)

    windows_path = RAW_DIR / "nab_combined_windows.json"
    if not windows_path.exists() or force:
        print("Downloading NAB ground-truth anomaly windows...")
        windows_path.write_bytes(_fetch(NAB_WINDOWS_URL))
    all_windows = json.loads(windows_path.read_text(encoding="utf-8"))

    saved: list[dict[str, Any]] = []
    for spec in NAB_SPECS:
        target = RAW_DIR / spec["local_filename"]
        manifest_path = MANIFEST_DIR / f"{spec['key']}.json"
        if target.exists() and manifest_path.exists() and not force:
            saved.append(json.loads(manifest_path.read_text(encoding="utf-8")))
            continue

        print(f"Downloading {spec['key']}...")
        raw = _fetch(spec["url"])
        target.write_bytes(raw)
        df = pd.read_csv(target)
        sha = hashlib.sha256(raw).hexdigest()
        windows = all_windows.get(spec["nab_path"], [])

        manifest = {
            **spec,
            "source_name": "Numenta Anomaly Benchmark (NAB)",
            "source_url": "https://github.com/numenta/NAB",
            "license_name": "AGPL-3.0 (public research benchmark)",
            "version": f"v1-{sha[:12]}",
            "sha256": sha,
            "row_count": int(len(df)),
            "anomaly_windows": windows,
            "anomaly_window_count": len(windows),
            "downloaded_at": datetime.now(timezone.utc).isoformat(),
            "note": "Anomalies indicate statistically unusual operational patterns, not confirmed fraud or security incidents.",
        }
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        print(f"  -> {spec['local_filename']}: {len(df)} points, {len(windows)} labeled anomaly windows")
        saved.append(manifest)

    return {"datasets": saved}


if __name__ == "__main__":
    download_anomaly_datasets()
