"""Public dataset ingestion and SHA-256 provenance versioning.

Downloads documented, openly licensed public datasets into `data_engineering/datasets/raw/`
and records immutable checksum/schema manifests in `data_engineering/datasets/manifests/`.
"""

from __future__ import annotations

import hashlib
import io
import json
import urllib.request
import zipfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

DATASETS_ROOT = Path(__file__).resolve().parents[1] / "datasets"
RAW_DIR = DATASETS_ROOT / "raw"
MANIFEST_DIR = DATASETS_ROOT / "manifests"


@dataclass(frozen=True)
class DatasetSpec:
    """Documented public dataset specification."""

    key: str
    title: str
    domain: str
    source_name: str
    source_url: str
    license_name: str
    download_url: str
    archive_member: str | None
    local_filename: str
    sep: str = ","
    limitations: str = ""


PUBLIC_DATASETS: list[DatasetSpec] = [
    DatasetSpec(
        key="bank_marketing",
        title="Bank Marketing Direct Campaign Classification",
        domain="business_classification",
        source_name="UCI Machine Learning Repository (#222)",
        source_url="https://archive.ics.uci.edu/dataset/222/bank+marketing",
        license_name="CC BY 4.0",
        download_url="https://archive.ics.uci.edu/static/public/222/bank+marketing.zip",
        archive_member="bank.zip",
        local_filename="bank_marketing.csv",
        sep=";",
        limitations=(
            "Historical Portuguese banking telemarketing campaign (2008-2010). "
            "Note: 'duration' is excluded from training to prevent target leakage, since call "
            "duration is unknown before placing the call."
        ),
    ),
    DatasetSpec(
        key="garment_productivity",
        title="Productivity Prediction of Garment Employees",
        domain="project_delay_and_productivity_regression",
        source_name="UCI Machine Learning Repository (#597)",
        source_url="https://archive.ics.uci.edu/dataset/597/productivity+prediction+of+garment+employees",
        license_name="CC BY 4.0",
        download_url="https://archive.ics.uci.edu/static/public/597/productivity+prediction+of+garment+employees.zip",
        archive_member="garments_worker_productivity.csv",
        local_filename="garment_productivity.csv",
        sep=",",
        limitations=(
            "Manufacturing team delivery records from Bangladesh (2015, 1,197 rows). "
            "Used as an openly licensed operational proxy for team productivity regression "
            "and target-miss / schedule-delay classification (actual_productivity < targeted_productivity)."
        ),
    ),
    DatasetSpec(
        key="us_retail_sales",
        title="U.S. Advance Retail Sales (Monthly, U.S. Census Bureau)",
        domain="sales_forecasting",
        source_name="U.S. Census Bureau (published in Prophet open benchmark examples)",
        source_url="https://github.com/facebook/prophet/blob/main/examples/example_retail_sales.csv",
        license_name="Public Domain (U.S. Government Census Series; MIT repo packaging)",
        download_url="https://raw.githubusercontent.com/facebook/prophet/main/examples/example_retail_sales.csv",
        archive_member=None,
        local_filename="us_retail_sales.csv",
        sep=",",
        limitations=(
            "Aggregated U.S. macroeconomic monthly retail sales (1992-2016, millions USD). "
            "Reflects macro seasonality and recessions rather than SKU-level or individual company revenue."
        ),
    ),
    DatasetSpec(
        key="nyc_311_workload",
        title="NYC 311 Daily Service Request Volume",
        domain="customer_support_workload_forecasting",
        source_name="NYC Open Data (Socrata API - 311 Service Requests)",
        source_url="https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2010-to-Present/erm2-nwe9",
        license_name="Public Domain (NYC Open Data Terms of Use)",
        download_url=(
            "https://data.cityofnewyork.us/resource/erm2-nwe9.csv?"
            "$select=date_trunc_ymd(created_date)+as+ds,count(*)+as+ticket_count"
            "&$where=created_date+>=+'2023-01-01T00:00:00'+AND+created_date+<+'2025-01-01T00:00:00'"
            "&$group=ds&$order=ds&$limit=1000"
        ),
        archive_member=None,
        local_filename="nyc_311_daily_workload.csv",
        sep=",",
        limitations=(
            "Real public municipal service-desk ticket volume (2023-2024 daily counts). "
            "Serves as a genuine public customer-support workload proxy with weekday/holiday "
            "seasonality; does not contain private enterprise ticket text or SLA tiers."
        ),
    ),
]


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _fetch_bytes(url: str, timeout: int = 60) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "EnterpriseIntelligencePlatform/0.4"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _extract_member(raw_bytes: bytes, spec: DatasetSpec) -> bytes:
    if not spec.archive_member:
        return raw_bytes
    with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
        member_bytes = zf.read(spec.archive_member)
        # UCI Bank Marketing contains nested bank.zip -> bank.csv.
        if spec.archive_member.endswith(".zip"):
            with zipfile.ZipFile(io.BytesIO(member_bytes)) as inner:
                return inner.read("bank.csv")
        return member_bytes


def download_and_version_dataset(spec: DatasetSpec, *, force: bool = False) -> dict[str, Any]:
    """Download a public dataset, verify readability, and write its provenance manifest."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST_DIR.mkdir(parents=True, exist_ok=True)

    target_path = RAW_DIR / spec.local_filename
    manifest_path = MANIFEST_DIR / f"{spec.key}.json"

    if target_path.exists() and manifest_path.exists() and not force:
        return json.loads(manifest_path.read_text(encoding="utf-8"))

    raw = _fetch_bytes(spec.download_url)
    csv_bytes = _extract_member(raw, spec)
    target_path.write_bytes(csv_bytes)

    df = pd.read_csv(target_path, sep=spec.sep)
    checksum = _sha256_bytes(csv_bytes)
    version = f"v1-{checksum[:12]}"

    manifest: dict[str, Any] = {
        **asdict(spec),
        "version": version,
        "sha256": checksum,
        "local_path": str(target_path.relative_to(DATASETS_ROOT.parents[1])).replace("\\", "/"),
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "columns": [str(c) for c in df.columns],
        "missing_values": {str(col): int(val) for col, val in df.isna().sum().items() if val > 0},
        "downloaded_at": datetime.now(timezone.utc).isoformat(),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def download_all(force: bool = False) -> list[dict[str, Any]]:
    """Download and version all documented Phase 4 public datasets."""
    results: list[dict[str, Any]] = []
    for spec in PUBLIC_DATASETS:
        print(f"Downloading {spec.key} from {spec.source_name}...")
        manifest = download_and_version_dataset(spec, force=force)
        print(
            f"  -> {manifest['local_filename']}: {manifest['row_count']} rows, "
            f"{manifest['column_count']} cols, version={manifest['version']}"
        )
        results.append(manifest)
    return results


if __name__ == "__main__":
    download_all()
