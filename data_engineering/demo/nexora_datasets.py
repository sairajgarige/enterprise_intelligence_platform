"""Deterministic fictional datasets for Nexora Technologies Pvt. Ltd. (DEMO DATA ONLY).

Every chart, KPI, PDF report, Excel workbook, CSV dataset, support ticket, and
anomaly alert derives from this single source of truth so numbers remain 100%
internally consistent across the entire platform.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any

DEMO_ORG_NAME = "Nexora Technologies Pvt. Ltd."
DEMO_ORG_SLUG = "nexora-demo"
DEMO_ORG_METADATA: dict[str, Any] = {
    "is_demo": True,
    "demo_label": "DEMO DATA",
    "industry": "Information Technology and Software Services",
    "location": "Hyderabad, India",
    "employee_count": 50,
    "departments": ["HR", "Sales", "Finance", "Customer Support", "IT Operations"],
    "description": (
        "A fictional mid-sized software company providing enterprise software development, "
        "cloud solutions, AI services, and IT consulting. DEMO DATA ONLY — not a real company."
    ),
}

DEMO_ACCOUNTS: list[dict[str, str]] = [
    {
        "key": "admin",
        "full_name": "Vikram Deshmukh (Admin)",
        "email": "admin@nexora-demo.example",
        "role": "org_admin",
        "role_label": "Company Admin",
        "department": "Executive",
        "focus": "Organization overview, employees, all documents, and audit logs",
    },
    {
        "key": "rahul",
        "full_name": "Rahul Sharma",
        "email": "rahul@nexora-demo.example",
        "role": "business_manager",
        "role_label": "Business Manager",
        "department": "Sales",
        "focus": "Revenue, sales trends, product performance, budgets, and forecasts",
    },
    {
        "key": "priya",
        "full_name": "Priya Nair",
        "email": "priya@nexora-demo.example",
        "role": "hr_manager",
        "role_label": "HR Manager",
        "department": "HR",
        "focus": "HR policies, workforce analytics, attendance, and performance",
    },
    {
        "key": "arjun",
        "full_name": "Arjun Reddy",
        "email": "arjun@nexora-demo.example",
        "role": "data_analyst",
        "role_label": "Data Analyst",
        "department": "Sales",
        "focus": "Authorized datasets, revenue trends, ML models, and SHAP analytics",
    },
    {
        "key": "sneha",
        "full_name": "Sneha Patel",
        "email": "sneha@nexora-demo.example",
        "role": "support_manager",
        "role_label": "Support Manager",
        "department": "Customer Support",
        "focus": "Customer tickets, sentiment, complaints, and resolution trends",
    },
    {
        "key": "kiran",
        "full_name": "Kiran Verma",
        "email": "kiran@nexora-demo.example",
        "role": "it_ops_manager",
        "role_label": "IT Operations Manager",
        "department": "IT Operations",
        "focus": "Server telemetry, CPU anomalies, incidents, and infrastructure",
    },
    {
        "key": "employee",
        "full_name": "Ananya Rao",
        "email": "employee@nexora-demo.example",
        "role": "employee",
        "role_label": "Employee",
        "department": "IT Operations",
        "focus": "Authorized company policies and general knowledge assistant",
    },
]

_FIRST_NAMES = [
    "Aarav", "Aditi", "Akash", "Ananya", "Arjun", "Bhavna", "Chaitanya", "Deepika",
    "Divya", "Gaurav", "Harsha", "Ishaan", "Kavya", "Kiran", "Lakshmi", "Manish",
    "Meera", "Nikhil", "Nisha", "Pranav", "Priya", "Rahul", "Rajesh", "Riya",
    "Rohan", "Sahil", "Sanjay", "Shruti", "Siddharth", "Sneha", "Suresh", "Swathi",
    "Tanvi", "Tarun", "Varun", "Vikram", "Vinay", "Yash", "Zoya", "Pallavi",
    "Karthik", "Madhavi", "Naveen", "Pooja", "Ravi", "Sravani", "Tejas", "Uday",
    "Vamsi", "Shilpa",
]

_LAST_NAMES = [
    "Reddy", "Nair", "Sharma", "Patel", "Verma", "Rao", "Deshmukh", "Iyer",
    "Kulkarni", "Menon", "Gupta", "Joshi", "Choudhary", "Mehta", "Bhat", "Pillai",
    "Varma", "Naidu", "Singh", "Kapoor",
]

_DEPT_CONFIG = [
    ("HR", 6, ["HR Manager", "Talent Acquisition Specialist", "People Partner", "L&D Coordinator", "HR Executive", "Compensation Analyst"], (650000, 1450000)),
    ("Sales", 12, ["Business Manager", "Enterprise Account Executive", "Solutions Consultant", "Regional Sales Lead", "Sales Operations Analyst", "Account Manager"], (900000, 2200000)),
    ("Finance", 7, ["Finance Controller", "Senior Accountant", "FP&A Analyst", "Billing Specialist", "Payroll Lead", "Accounts Payable Executive"], (750000, 1950000)),
    ("Customer Support", 14, ["Support Manager", "Senior Support Engineer", "Technical Support Specialist", "Customer Success Associate", "Billing Support Executive", "Escalation Lead"], (520000, 1380000)),
    ("IT Operations", 11, ["IT Operations Manager", "Site Reliability Engineer", "Cloud Architect", "DevOps Engineer", "Database Administrator", "Security Analyst", "Data Analyst"], (850000, 2400000)),
]

_PRODUCTS = [
    ("Nexora CloudSuite", 42000, 1.38),     # Highest revenue generator!
    ("Nexora AI Studio", 58000, 1.00),
    ("Nexora FinOps", 29000, 0.72),
    ("Nexora SecureEdge", 34000, 0.85),
]

_REGIONS = [
    ("South India", 0.36),
    ("West India", 0.27),
    ("North India", 0.20),
    ("International", 0.17),
]

_CUSTOMER_INDUSTRIES = [
    "Banking & FinTech", "Healthcare", "Manufacturing", "Retail & E-Commerce",
    "Logistics", "Telecom", "EdTech", "Energy & Utilities",
]

_CUSTOMER_CITIES = [
    "Hyderabad", "Bengaluru", "Mumbai", "Pune", "Chennai", "Gurugram", "Noida", "Singapore", "Dubai",
]

_SERVERS = [
    ("srv-hyd-api-01", "API Gateway Primary", 38.0, 56.0, 118.0, 1),
    ("srv-hyd-api-02", "API Gateway Replica", 35.0, 52.0, 112.0, 1),
    ("srv-hyd-db-01", "PostgreSQL Primary DB", 48.0, 68.0, 42.0, 0),      # CPU + latency anomaly
    ("srv-hyd-ai-01", "GPU AI Inference Node", 54.0, 74.0, 290.0, 1),     # Sustained CPU spike anomaly
    ("srv-hyd-cache-01", "Redis Cache Cluster", 24.0, 49.0, 14.0, 0),
    ("srv-hyd-web-01", "Frontend Edge Server", 28.0, 44.0, 65.0, 0),
]

_SUPPORT_TEMPLATES = [
    ("Payment Problems", "high", "negative", "Duplicate invoice charge on monthly cloud bill", "Customer reports being billed twice for Nexora CloudSuite subscription this billing cycle. Requesting urgent refund and billing ledger reconciliation."),
    ("Payment Problems", "high", "negative", "Payment gateway timeout during annual renewal", "Annual renewal payment failed with timeout error after funds were debited from corporate account. Invoice remains marked unpaid."),
    ("Payment Problems", "medium", "negative", "GST tax breakdown missing on invoice PDF", "Finance team needs updated invoice containing valid GSTIN breakdown and HSN service codes for quarterly filing."),
    ("Technical Issues", "high", "negative", "SSO login loop affecting enterprise workspace", "Multiple users cannot authenticate via SAML SSO after certificate rotation; workspace redirects repeatedly to login page."),
    ("Technical Issues", "high", "negative", "AI Studio API returning 504 gateway timeouts", "Production RAG query endpoint timed out during peak morning window affecting customer-facing knowledge assistant."),
    ("Technical Issues", "medium", "neutral", "Scheduled webhook retries delayed by 12 minutes", "Integration team observed delayed event delivery for order webhook payloads during Tuesday evening batch window."),
    ("Account Issues", "medium", "neutral", "Request to add 15 new analyst seats with RBAC", "Administrator wants to provision 15 new user seats restricted strictly to analytics and reporting modules."),
    ("Account Issues", "low", "positive", "Great support helping migrate SSO metadata", "Thank you to Sneha's team for smooth SAML migration and clear documentation. Users signed in without downtime."),
    ("Product Complaints", "medium", "negative", "Dashboard export drops decimal precision in XLSX", "Exported quarterly revenue XLSX workbook rounds margin percentages to integers instead of two decimal places."),
    ("Product Complaints", "low", "neutral", "Feature request for dark mode PDF export", "Team loves the new dark UI and asks if scheduled PDF executive digests can match the same visual layout."),
    ("Delivery Problems", "high", "negative", "Onboarding environment provisioning delayed past SLA", "Dedicated staging tenant promised within 48 hours is still pending after 4 business days, blocking UAT kickoff."),
    ("General Inquiries", "low", "positive", "Inquiry about Nexora AI Studio annual volume discount", "Existing CloudSuite customer evaluating expansion to 200 AI Studio seats and requesting enterprise pricing tiers."),
]


@dataclass(frozen=True)
class NexoraDatasetBundle:
    """In-memory deterministic container holding all interconnected Nexora demo data."""

    employees: list[dict[str, Any]]
    customers: list[dict[str, Any]]
    sales: list[dict[str, Any]]
    expenses: list[dict[str, Any]]
    budgets: list[dict[str, Any]]
    tickets: list[dict[str, Any]]
    server_logs: list[dict[str, Any]]
    incidents: list[dict[str, Any]]
    summary: dict[str, Any]


def generate_nexora_datasets(seed: int = 2026) -> NexoraDatasetBundle:
    """Build deterministic, cross-consistent fictional Nexora Technologies datasets."""
    rng = random.Random(seed)

    # 1. 50 Employees across 5 departments
    employees: list[dict[str, Any]] = []
    idx = 0
    for dept, count, titles, (sal_lo, sal_hi) in _DEPT_CONFIG:
        for i in range(count):
            emp_id = f"NX-{1001 + idx}"
            full_name = f"{_FIRST_NAMES[idx % len(_FIRST_NAMES)]} {_LAST_NAMES[(idx * 3 + i) % len(_LAST_NAMES)]}"
            title = titles[i % len(titles)]
            join_year = rng.choice([2020, 2021, 2022, 2023, 2024, 2025])
            join_date = date(join_year, rng.randint(1, 12), rng.randint(1, 28))
            attendance = round(rng.uniform(86.5, 99.2), 1)
            perf_score = round(rng.uniform(3.2, 4.95), 2)
            salary_inr = round(rng.randint(sal_lo, sal_hi), -3)
            employees.append(
                {
                    "employee_id": emp_id,
                    "full_name": full_name,
                    "department": dept,
                    "title": title,
                    "location": "Hyderabad, India",
                    "joining_date": join_date.isoformat(),
                    "attendance_pct": attendance,
                    "performance_score": perf_score,
                    "annual_salary_inr": salary_inr,
                    "manager_email": f"{dept.lower().replace(' ', '_')}@nexora-demo.example",
                    "status": "Active",
                }
            )
            idx += 1

    # 2. 30 Enterprise Customers
    customers: list[dict[str, Any]] = []
    company_prefixes = [
        "Deccan", "Apex", "Nimbus", "Surya", "Meridian", "Crest", "Horizon", "Vertex",
        "Solstice", "Cobalt", "Aether", "Indus", "Trident", "Orion", "Vanguard",
        "Stratos", "Polaris", "Zenith", "Quantum", "Kaveri", "Narmada", "Coromandel",
        "Malabar", "Sapphire", "Catalyst", "Beacon", "Pinnacle", "Summit", "Helios", "Verve",
    ]
    company_suffixes = ["Systems", "Global", "Industries", "Tech", "Capital", "Health", "Retail", "Labs"]
    for c_idx in range(30):
        cid = f"CUST-{101 + c_idx}"
        customers.append(
            {
                "customer_id": cid,
                "company_name": f"{company_prefixes[c_idx]} {company_suffixes[c_idx % len(company_suffixes)]}",
                "industry": _CUSTOMER_INDUSTRIES[c_idx % len(_CUSTOMER_INDUSTRIES)],
                "city": _CUSTOMER_CITIES[c_idx % len(_CUSTOMER_CITIES)],
                "tier": rng.choice(["Enterprise", "Enterprise", "Mid-Market", "Growth"]),
                "account_since": f"{rng.randint(2021, 2025)}-{rng.randint(1, 12):02d}-01",
                "nps_score": rng.randint(28, 92),
            }
        )

    # 3. 240 Sales Records across Jan-Dec 2026 (20 per month, 4 products x 4 regions)
    sales: list[dict[str, Any]] = []
    for month in range(1, 13):
        seasonality = 0.88 + 0.04 * month + (0.14 if month in (3, 9, 12) else 0.0)
        for p_idx, (product, unit_price, weight) in enumerate(_PRODUCTS):
            for r_idx, (region, r_weight) in enumerate(_REGIONS):
                if (month + p_idx + r_idx) % 4 == 0:
                    day = min(28, 5 + r_idx * 5)
                else:
                    day = min(28, 3 + (p_idx * 6 + r_idx * 3) % 24)
                units = max(2, int(round(12 * weight * r_weight * seasonality * rng.uniform(0.85, 1.2))))
                revenue = units * unit_price
                cust = customers[(month * 7 + p_idx * 5 + r_idx * 3) % len(customers)]
                sales.append(
                    {
                        "sale_id": f"SLS-2026-{len(sales) + 1:04d}",
                        "date": f"2026-{month:02d}-{day:02d}",
                        "month": f"2026-{month:02d}",
                        "quarter": f"Q{(month - 1) // 3 + 1} 2026",
                        "product": product,
                        "region": region,
                        "customer_id": cust["customer_id"],
                        "units_sold": units,
                        "unit_price_inr": unit_price,
                        "sales_revenue_inr": revenue,
                    }
                )

    # 4. Finance: 120 Monthly Expense rows + Annual Budget by Department
    expense_cats = {
        "HR": ("Recruitment & L&D", 420000),
        "Sales": ("Marketing & Travel", 780000),
        "Finance": ("Audit & Compliance", 340000),
        "Customer Support": ("Tooling & Shifts", 620000),
        "IT Operations": ("Cloud & Infra", 1180000),
    }
    expenses: list[dict[str, Any]] = []
    dept_actuals: dict[str, int] = {d: 0 for d in expense_cats}
    for month in range(1, 13):
        for dept, (cat, base) in expense_cats.items():
            # Payroll + operational expense
            payroll = int(sum(e["annual_salary_inr"] for e in employees if e["department"] == dept) / 12)
            ops = int(base * rng.uniform(0.91, 1.12) * (1.06 if month in (3, 11, 12) else 1.0))
            expenses.append(
                {
                    "month": f"2026-{month:02d}",
                    "department": dept,
                    "category": "Payroll",
                    "amount_inr": payroll,
                }
            )
            expenses.append(
                {
                    "month": f"2026-{month:02d}",
                    "department": dept,
                    "category": cat,
                    "amount_inr": ops,
                }
            )
            dept_actuals[dept] += payroll + ops

    budgets: list[dict[str, Any]] = []
    for dept in expense_cats:
        actual = dept_actuals[dept]
        # Make IT slightly over budget (+4.2%), others slightly under/on budget
        factor = 0.96 if dept == "IT Operations" else rng.uniform(1.02, 1.08)
        allocated = int(round(actual * factor, -4))
        budgets.append(
            {
                "department": dept,
                "fiscal_year": "FY 2026",
                "allocated_budget_inr": allocated,
                "actual_spend_inr": actual,
                "variance_inr": allocated - actual,
                "utilization_pct": round((actual / allocated) * 100, 1),
            }
        )

    # 5. Customer Support: 80 realistic tickets linked to Customer IDs
    tickets: list[dict[str, Any]] = []
    base_ts = datetime(2026, 10, 1, 9, 0, tzinfo=timezone.utc)
    # Deliberately weight Payment Problems & Technical Issues slightly higher so NLP insights stand out!
    weighted_templates = (
        [_SUPPORT_TEMPLATES[0], _SUPPORT_TEMPLATES[1], _SUPPORT_TEMPLATES[2]] * 3
        + [_SUPPORT_TEMPLATES[3], _SUPPORT_TEMPLATES[4], _SUPPORT_TEMPLATES[5]] * 2
        + _SUPPORT_TEMPLATES[6:]
    )
    for t_idx in range(80):
        cat, prio, sent, subj, body = weighted_templates[t_idx % len(weighted_templates)]
        cust = customers[(t_idx * 5) % len(customers)]
        created = base_ts + timedelta(days=rng.randint(0, 82), hours=rng.randint(0, 12))
        res_hours = round(
            rng.uniform(18.0, 52.0) if prio == "high" else rng.uniform(4.0, 26.0),
            1,
        )
        tickets.append(
            {
                "ticket_id": f"TKT-{2001 + t_idx}",
                "customer_id": cust["customer_id"],
                "channel": rng.choice(["email", "chat", "web", "phone"]),
                "ticket_type": "Incident" if prio == "high" else rng.choice(["Request", "Incident", "Problem"]),
                "subject": f"{subj} ({cust['company_name']})",
                "body": f"{body} [Customer ID: {cust['customer_id']} | Industry: {cust['industry']}]",
                "issue_category": cat,
                "priority": prio,
                "sentiment": sent,
                "resolution_time_hours": res_hours,
                "created_at": created.isoformat(),
            }
        )

    # 6. IT Operations: 360 telemetry rows (6 servers x 60 hours) with real CPU anomalies
    server_logs: list[dict[str, Any]] = []
    start_time = datetime(2026, 12, 23, 0, 0, tzinfo=timezone.utc)
    for hour in range(60):
        ts = start_time + timedelta(hours=hour)
        for srv_id, role, base_cpu, base_mem, base_rt, base_err in _SERVERS:
            cpu = base_cpu + rng.uniform(-5.5, 6.0)
            mem = base_mem + rng.uniform(-3.0, 4.0)
            rt = base_rt + rng.uniform(-12.0, 18.0)
            errs = max(0, base_err + rng.choice([-1, 0, 0, 1]))

            # Inject distinct, realistic anomalies on two servers
            if srv_id == "srv-hyd-db-01" and 44 <= hour <= 48:
                cpu = round(rng.uniform(91.5, 97.8), 1)
                mem = round(rng.uniform(86.0, 93.2), 1)
                rt = round(rng.uniform(310.0, 490.0), 1)
                errs = rng.randint(14, 29)
            elif srv_id == "srv-hyd-ai-01" and 51 <= hour <= 56:
                cpu = round(rng.uniform(93.0, 99.1), 1)
                mem = round(rng.uniform(89.5, 96.4), 1)
                rt = round(rng.uniform(920.0, 1480.0), 1)
                errs = rng.randint(18, 42)
            else:
                cpu = round(max(8.0, min(82.0, cpu)), 1)
                mem = round(max(20.0, min(84.0, mem)), 1)
                rt = round(max(8.0, rt), 1)

            server_logs.append(
                {
                    "timestamp": ts.isoformat(),
                    "server_id": srv_id,
                    "role": role,
                    "cpu_usage_pct": cpu,
                    "memory_usage_pct": mem,
                    "response_time_ms": rt,
                    "error_count": errs,
                }
            )

    incidents: list[dict[str, Any]] = [
        {
            "incident_id": "INC-2026-041",
            "date": "2026-12-24",
            "server_id": "srv-hyd-db-01",
            "severity": "critical",
            "duration_min": 185,
            "root_cause": "Unindexed reporting query caused lock contention and CPU saturation at 97.8%.",
            "resolution": "Added composite index on invoices(org_id, created_at) and tuned pool_size.",
            "status": "Resolved",
        },
        {
            "incident_id": "INC-2026-042",
            "date": "2026-12-25",
            "server_id": "srv-hyd-ai-01",
            "severity": "high",
            "duration_min": 240,
            "root_cause": "Batch re-embedding job coincided with morning RAG query surge; CPU peaked at 99.1%.",
            "resolution": "Moved batch indexing to off-peak queue and added rate-limited concurrency cap.",
            "status": "Monitoring",
        },
        {
            "incident_id": "INC-2026-038",
            "date": "2026-11-18",
            "server_id": "srv-hyd-api-01",
            "severity": "medium",
            "duration_min": 42,
            "root_cause": "Upstream payment gateway TLS certificate renewal delay triggered retries.",
            "resolution": "Enabled automated certificate health checks with 14-day alert threshold.",
            "status": "Resolved",
        },
        {
            "incident_id": "INC-2026-033",
            "date": "2026-10-09",
            "server_id": "srv-hyd-cache-01",
            "severity": "low",
            "duration_min": 18,
            "root_cause": "Elevated Redis eviction rate during large CSV export burst.",
            "resolution": "Scaled cache cluster memory tier from 8 GB to 16 GB.",
            "status": "Resolved",
        },
    ]

    # Pre-compute consistent executive summary totals
    total_revenue = sum(s["sales_revenue_inr"] for s in sales)
    total_expenses = sum(e["amount_inr"] for e in expenses)
    rev_by_product: dict[str, int] = {}
    for s in sales:
        rev_by_product[s["product"]] = rev_by_product.get(s["product"], 0) + s["sales_revenue_inr"]
    top_product = max(rev_by_product.items(), key=lambda kv: kv[1])

    cat_counts: dict[str, int] = {}
    for t in tickets:
        cat_counts[t["issue_category"]] = cat_counts.get(t["issue_category"], 0) + 1
    top_complaint = max(cat_counts.items(), key=lambda kv: kv[1])

    summary = {
        "total_employees": len(employees),
        "total_customers": len(customers),
        "total_revenue_inr": total_revenue,
        "total_expenses_inr": total_expenses,
        "net_operating_margin_inr": total_revenue - total_expenses,
        "top_product": top_product[0],
        "top_product_revenue_inr": top_product[1],
        "revenue_by_product_inr": rev_by_product,
        "total_tickets": len(tickets),
        "top_complaint_category": top_complaint[0],
        "top_complaint_count": top_complaint[1],
        "anomalous_servers": ["srv-hyd-db-01", "srv-hyd-ai-01"],
    }

    return NexoraDatasetBundle(
        employees=employees,
        customers=customers,
        sales=sales,
        expenses=expenses,
        budgets=budgets,
        tickets=tickets,
        server_logs=server_logs,
        incidents=incidents,
        summary=summary,
    )
