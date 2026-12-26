"""Generates all 19 fictional Nexora Technologies Pvt. Ltd. documents (PDF, XLSX, CSV).

Every document embeds real numbers derived from `NexoraDatasetBundle` so RAG
answers with citations match dashboard KPIs and charts verbatim.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from data_engineering.demo.nexora_datasets import NexoraDatasetBundle
from data_engineering.demo.pdf_writer import build_pdf_bytes


@dataclass(frozen=True)
class GeneratedDemoDocument:
    """Single ready-to-ingest document payload with strict RBAC `allowed_roles`."""

    title: str
    filename: str
    department: str
    allowed_roles: list[str]
    content: bytes
    description: str


def _make_csv_bytes(rows: list[dict[str, Any]]) -> bytes:
    buf = io.StringIO()
    if not rows:
        return b""
    writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def _make_xlsx_bytes(sheets: list[tuple[str, list[dict[str, Any]]]]) -> bytes:
    wb = Workbook()
    default_sheet = wb.active
    wb.remove(default_sheet)

    header_fill = PatternFill(start_color="2E1065", end_color="2E1065", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=10)

    for sheet_name, rows in sheets:
        ws = wb.create_sheet(title=sheet_name[:31])
        if not rows:
            ws.append(["No records"])
            continue
        headers = list(rows[0].keys())
        ws.append(headers)
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
        for row in rows:
            ws.append([row.get(h, "") for h in headers])
        for col in ws.columns:
            max_len = max(len(str(c.value or "")) for c in col[:40])
            ws.column_dimensions[col[0].column_letter].width = min(38, max(12, max_len + 2))

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def _inr_cr(amount: int | float) -> str:
    return f"INR {amount / 1e7:.2f} Cr"


def _inr_lakh(amount: int | float) -> str:
    return f"INR {amount / 1e5:.2f} Lakh"


def generate_all_nexora_documents(bundle: NexoraDatasetBundle) -> list[GeneratedDemoDocument]:
    """Build all 19 fictional HR, Sales, Finance, Support, and IT Operations files."""
    s = bundle.summary

    # Aggregates used in reports
    dept_counts: dict[str, int] = {}
    dept_att: dict[str, list[float]] = {}
    dept_perf: dict[str, list[float]] = {}
    for emp in bundle.employees:
        d = emp["department"]
        dept_counts[d] = dept_counts.get(d, 0) + 1
        dept_att.setdefault(d, []).append(emp["attendance_pct"])
        dept_perf.setdefault(d, []).append(emp["performance_score"])

    quarterly: dict[str, dict[str, Any]] = {}
    region_rev: dict[str, int] = {}
    for row in bundle.sales:
        q = row["quarter"]
        quarterly.setdefault(q, {"quarter": q, "units_sold": 0, "revenue_inr": 0})
        quarterly[q]["units_sold"] += row["units_sold"]
        quarterly[q]["revenue_inr"] += row["sales_revenue_inr"]
        region_rev[row["region"]] = region_rev.get(row["region"], 0) + row["sales_revenue_inr"]

    cat_counts: dict[str, int] = {}
    sent_counts: dict[str, int] = {}
    prio_counts: dict[str, int] = {}
    for t in bundle.tickets:
        cat_counts[t["issue_category"]] = cat_counts.get(t["issue_category"], 0) + 1
        sent_counts[t["sentiment"]] = sent_counts.get(t["sentiment"], 0) + 1
        prio_counts[t["priority"]] = prio_counts.get(t["priority"], 0) + 1

    # Server stats
    srv_stats: dict[str, dict[str, Any]] = {}
    for row in bundle.server_logs:
        sid = row["server_id"]
        st = srv_stats.setdefault(
            sid,
            {"role": row["role"], "cpus": [], "mems": [], "rts": [], "errs": 0, "spikes": 0},
        )
        st["cpus"].append(row["cpu_usage_pct"])
        st["mems"].append(row["memory_usage_pct"])
        st["rts"].append(row["response_time_ms"])
        st["errs"] += row["error_count"]
        if row["cpu_usage_pct"] >= 85.0:
            st["spikes"] += 1

    docs: list[GeneratedDemoDocument] = []

    # ── HR DOCUMENTS (5) ───────────────────────────────────────────────────────
    docs.append(
        GeneratedDemoDocument(
            title="Employee Handbook",
            filename="Employee Handbook.pdf",
            department="HR",
            allowed_roles=[],  # Org-wide
            description="General workplace guidelines, code of conduct, working hours, and benefits.",
            content=build_pdf_bytes(
                title="Employee Handbook 2026",
                subtitle="Nexora Technologies Pvt. Ltd. | HITEC City, Hyderabad, India | 50 Employees",
                sections=[
                    (
                        "1. Welcome & Company Profile",
                        [
                            "Nexora Technologies Pvt. Ltd. is a fictional mid-sized software services company headquartered in Hyderabad, India, employing 50 professionals across five departments: HR (6), Sales (12), Finance (7), Customer Support (14), and IT Operations (11).",
                            "Our core offerings include enterprise software development, cloud modernization, applied AI services, and IT architecture consulting.",
                        ],
                    ),
                    (
                        "2. Core Working Hours & Hybrid Model",
                        [
                            "- Standard working week: Monday through Friday, 9:30 AM to 6:30 PM IST (40 hours/week).",
                            "- Hybrid policy: 3 days in the Hyderabad HITEC City office (Tuesday, Wednesday, Thursday) and 2 days remote.",
                            "- Customer Support and IT Operations follow rotational shift rosters with shift allowance.",
                        ],
                    ),
                    (
                        "3. Benefits & Workplace Culture",
                        [
                            "- Comprehensive group medical insurance covering employee, spouse, and two children (INR 7 Lakh floater).",
                            "- Annual learning and certification stipend of INR 40,000 per employee.",
                            "- Employee wellbeing support including quarterly team offsites and mental health helpline access.",
                        ],
                    ),
                    (
                        "4. Security & Data Confidentiality",
                        [
                            "- Access to internal documents is governed strictly by role-based access control (RBAC).",
                            "- Employees must use SSO, MFA, and encrypted corporate devices when accessing customer or financial records.",
                            "- Never share restricted HR, Sales, Finance, or IT operational datasets outside authorized channels.",
                        ],
                    ),
                ],
            ),
        )
    )

    docs.append(
        GeneratedDemoDocument(
            title="Leave and Attendance Policy",
            filename="Leave and Attendance Policy.pdf",
            department="HR",
            allowed_roles=[],  # Org-wide so Employee and HR can both query it!
            description="Annual earned leave, sick leave, casual leave, carry-forward, and attendance rules.",
            content=build_pdf_bytes(
                title="Leave and Attendance Policy",
                subtitle="Effective FY 2026 | Policy ID: HR-POL-004 | Applies to all 50 Employees",
                sections=[
                    (
                        "1. Annual Leave Entitlements",
                        [
                            "- Annual Earned Leave (EL): 18 paid days per calendar year, accrued at 1.5 days per completed month.",
                            "- Casual Leave (CL): 6 paid days per calendar year for personal or urgent errands.",
                            "- Sick / Medical Leave (SL): 10 paid days per calendar year; medical certificate required for more than 3 consecutive days.",
                            "- Public Holidays: 10 declared Telangana / national holidays annually plus 2 optional floating holidays.",
                            "- Parental Leave: 26 weeks paid maternity leave and 10 business days paid paternity leave.",
                        ],
                    ),
                    (
                        "2. Carry Forward & Encashment Rules",
                        [
                            "- Up to 12 unused Earned Leave days may be carried forward into the next calendar year.",
                            "- Casual and Sick Leave do not carry forward and lapse on December 31 each year.",
                            "- Eligible employees may encash Earned Leave exceeding 30 accumulated days upon annual review or separation.",
                        ],
                    ),
                    (
                        "3. Attendance Expectations",
                        [
                            "- Target monthly attendance compliance is 92% or higher excluding approved leave.",
                            "- Late check-ins beyond 10:00 AM IST require manager notification on the team channel.",
                            "- Three consecutive unapproved absences trigger a formal HR check-in under Policy HR-POL-004.",
                        ],
                    ),
                ],
            ),
        )
    )

    docs.append(
        GeneratedDemoDocument(
            title="Recruitment Policy",
            filename="Recruitment Policy.pdf",
            department="HR",
            allowed_roles=["hr_manager"],
            description="Restricted HR hiring workflow, interview loops, and approval bands.",
            content=build_pdf_bytes(
                title="Recruitment & Talent Acquisition Policy",
                subtitle="Restricted: HR & Company Admin Only | Policy ID: HR-REC-002",
                sections=[
                    (
                        "1. Requisition & Approval Flow",
                        [
                            "- All new headcount requisitions require written department head justification and Company Admin budget sign-off.",
                            "- Replacement hires for departed staff are fast-tracked within 5 business days.",
                        ],
                    ),
                    (
                        "2. Structured Interview Process",
                        [
                            "- Stage 1: HR culture and compensation alignment screening (30 minutes).",
                            "- Stage 2: Technical or domain practical assessment tailored to role rubric.",
                            "- Stage 3: Hiring manager deep dive on delivery ownership and collaboration.",
                            "- Stage 4: Final leadership panel (mandatory for Senior, Lead, and Manager bands).",
                        ],
                    ),
                    (
                        "3. Compensation Bands & Offer SLA",
                        [
                            "- Standard offer turnaround SLA is 3 business days after final panel debrief.",
                            "- Background verification (education, prior employment, identity) must complete prior to Day 1 onboarding.",
                        ],
                    ),
                ],
            ),
        )
    )

    docs.append(
        GeneratedDemoDocument(
            title="Employee Performance Report",
            filename="Employee Performance Report.xlsx",
            department="HR",
            allowed_roles=["hr_manager"],
            description="Restricted FY 2026 performance scores, attendance, and salaries for all 50 employees.",
            content=_make_xlsx_bytes(
                [
                    ("Employees_50", bundle.employees),
                    (
                        "Dept_Summary",
                        [
                            {
                                "department": d,
                                "headcount": dept_counts[d],
                                "avg_attendance_pct": round(sum(dept_att[d]) / len(dept_att[d]), 1),
                                "avg_performance_score": round(sum(dept_perf[d]) / len(dept_perf[d]), 2),
                            }
                            for d in dept_counts
                        ],
                    ),
                ]
            ),
        )
    )

    docs.append(
        GeneratedDemoDocument(
            title="Training and Development Policy",
            filename="Training and Development Policy.pdf",
            department="HR",
            allowed_roles=[],  # Org-wide
            description="Learning stipends, cloud/AI certifications, mentorship, and career pathways.",
            content=build_pdf_bytes(
                title="Training and Development Policy",
                subtitle="Nexora Technologies Pvt. Ltd. | Policy ID: HR-LD-007 | Org-Wide",
                sections=[
                    (
                        "1. Annual Learning Budget",
                        [
                            "- Every full-time employee receives INR 40,000 per fiscal year for approved courses, cloud certifications, or technical conferences.",
                            "- AWS, Azure, Kubernetes, PyTorch, and Security+ exam fees are reimbursed 100% upon passing.",
                        ],
                    ),
                    (
                        "2. Internal Enablement Tracks",
                        [
                            "- Engineering & IT: Bi-weekly architecture guilds covering FastAPI, RAG safety, and observability.",
                            "- Customer Support: Quarterly empathy, escalation triage, and product-release certification bootcamps.",
                            "- Leadership: Semi-annual coaching for managers on OKRs, feedback, and inclusive hiring.",
                        ],
                    ),
                ],
            ),
        )
    )

    # ── SALES & BUSINESS DOCUMENTS (5) ─────────────────────────────────────────
    docs.append(
        GeneratedDemoDocument(
            title="Annual Sales Report 2026",
            filename="Annual Sales Report 2026.pdf",
            department="Sales",
            allowed_roles=["business_manager", "data_analyst"],
            description="Full-year FY 2026 revenue, top-performing product, and regional breakdown.",
            content=build_pdf_bytes(
                title="Annual Sales Report 2026",
                subtitle="Restricted: Sales, Data Analyst & Admin | FY 2026 Performance Summary",
                sections=[
                    (
                        "1. Executive Revenue Highlights",
                        [
                            f"- Total FY 2026 recognized sales revenue: {_inr_cr(s['total_revenue_inr'])} across {len(bundle.sales)} booked transactions.",
                            f"- Highest revenue-generating product: {s['top_product']} with {_inr_cr(s['top_product_revenue_inr'])}.",
                            f"- Active enterprise customer base: {s['total_customers']} accounts across India, Singapore, and Dubai.",
                        ],
                    ),
                    (
                        "2. Revenue by Product Line",
                        [
                            f"- {prod}: {_inr_cr(rev)}"
                            for prod, rev in sorted(
                                s["revenue_by_product_inr"].items(), key=lambda kv: -kv[1]
                            )
                        ],
                    ),
                    (
                        "3. Regional Distribution",
                        [
                            f"- {reg}: {_inr_cr(rev)}"
                            for reg, rev in sorted(region_rev.items(), key=lambda kv: -kv[1])
                        ],
                    ),
                    (
                        "4. Key Takeaways for 2027",
                        [
                            "- Nexora CloudSuite drove the strongest enterprise renewal and multi-year expansion pipeline.",
                            "- Nexora AI Studio adoption accelerated 28% QoQ in Q3 and Q4 driven by Banking & Healthcare clients.",
                        ],
                    ),
                ],
            ),
        )
    )

    docs.append(
        GeneratedDemoDocument(
            title="Quarterly Revenue Report",
            filename="Quarterly Revenue Report.xlsx",
            department="Sales",
            allowed_roles=["business_manager", "data_analyst"],
            description="Quarterly roll-ups and complete 240-row FY 2026 sales transaction ledger.",
            content=_make_xlsx_bytes(
                [
                    ("Quarterly_Summary", list(quarterly.values())),
                    ("Sales_Transactions", bundle.sales),
                ]
            ),
        )
    )

    docs.append(
        GeneratedDemoDocument(
            title="Customer Information",
            filename="Customer Information.csv",
            department="Sales",
            allowed_roles=["business_manager", "data_analyst", "support_manager"],
            description="30 fictional enterprise customer accounts with industry, tier, and NPS score.",
            content=_make_csv_bytes(bundle.customers),
        )
    )

    docs.append(
        GeneratedDemoDocument(
            title="Product Performance Report",
            filename="Product Performance Report.pdf",
            department="Sales",
            allowed_roles=["business_manager", "data_analyst"],
            description="Unit economics, adoption velocity, and product-level revenue ranking.",
            content=build_pdf_bytes(
                title="Product Performance Report 2026",
                subtitle="Nexora Product & Commercial Analytics | DEMO DATA",
                sections=[
                    (
                        "1. Portfolio Ranking",
                        [
                            f"- #1 Revenue Leader: {s['top_product']} ({_inr_cr(s['top_product_revenue_inr'])}). Core cloud modernization suite with highest net dollar retention (118%).",
                            "- #2 Nexora AI Studio: High-margin enterprise RAG & automation platform showing rapid enterprise POC-to-production conversion.",
                            "- #3 Nexora SecureEdge: Identity, SSO, and compliance add-on bundled heavily in Banking & FinTech deals.",
                            "- #4 Nexora FinOps: Cost-optimization module gaining traction in Q4 mid-market accounts.",
                        ],
                    ),
                    (
                        "2. Product Revenue Totals",
                        [
                            f"| {prod:<22} | {_inr_cr(rev):>14} |"
                            for prod, rev in sorted(
                                s["revenue_by_product_inr"].items(), key=lambda kv: -kv[1]
                            )
                        ],
                    ),
                ],
            ),
        )
    )

    docs.append(
        GeneratedDemoDocument(
            title="Business Strategy 2026",
            filename="Business Strategy 2026.pdf",
            department="Sales",
            allowed_roles=[],  # Org-wide strategic alignment doc
            description="Company-wide strategic pillars, AI roadmap, and FY 2026 growth goals.",
            content=build_pdf_bytes(
                title="Business Strategy & OKRs 2026",
                subtitle="Nexora Technologies Pvt. Ltd. | Company-Wide Edition",
                sections=[
                    (
                        "1. Strategic Mission",
                        [
                            "Empower mid-market and enterprise organizations to adopt reliable, governed cloud and AI systems with measurable operational ROI.",
                        ],
                    ),
                    (
                        "2. Four Strategic Pillars",
                        [
                            "- Pillar 1 (CloudSuite Scale): Expand recurring revenue across South and West India enterprise hubs.",
                            "- Pillar 2 (Responsible AI): Embed RBAC, citation verification, and human-in-the-loop controls into every AI Studio deployment.",
                            "- Pillar 3 (Operational Excellence): Reduce P1 incident MTTR below 90 minutes and high-priority billing resolution below 24 hours.",
                            "- Pillar 4 (Talent Density): Retain top engineering and support talent through structured L&D investments.",
                        ],
                    ),
                ],
            ),
        )
    )

    # ── FINANCE DOCUMENTS (3) ──────────────────────────────────────────────────
    docs.append(
        GeneratedDemoDocument(
            title="Annual Budget",
            filename="Annual Budget.xlsx",
            department="Finance",
            allowed_roles=["business_manager"],  # Admin + Business Manager ONLY
            description="Restricted FY 2026 departmental budget allocations, actual spend, and variance.",
            content=_make_xlsx_bytes([("FY2026_Budget", bundle.budgets)]),
        )
    )

    docs.append(
        GeneratedDemoDocument(
            title="Monthly Expenses",
            filename="Monthly Expenses.csv",
            department="Finance",
            allowed_roles=["business_manager", "data_analyst"],
            description="Restricted 120-row monthly expense ledger broken down by department and category.",
            content=_make_csv_bytes(bundle.expenses),
        )
    )

    docs.append(
        GeneratedDemoDocument(
            title="Financial Summary",
            filename="Financial Summary.pdf",
            department="Finance",
            allowed_roles=["business_manager"],  # Strictly Finance/Exec restricted
            description="Restricted FY 2026 executive P&L summary, operating margin, and budget variance.",
            content=build_pdf_bytes(
                title="Financial Summary FY 2026",
                subtitle="CONFIDENTIAL: Business Manager & Company Admin Only | DEMO DATA",
                sections=[
                    (
                        "1. Headline P&L Overview",
                        [
                            f"- Total Recognized Revenue: {_inr_cr(s['total_revenue_inr'])}",
                            f"- Total Operating Expenses (Payroll + Ops): {_inr_cr(s['total_expenses_inr'])}",
                            f"- Net Operating Margin: {_inr_cr(s['net_operating_margin_inr'])}",
                        ],
                    ),
                    (
                        "2. Department Budget Variance",
                        [
                            f"- {b['department']}: Allocated {_inr_lakh(b['allocated_budget_inr'])} vs Actual {_inr_lakh(b['actual_spend_inr'])} ({b['utilization_pct']}% utilized)"
                            for b in bundle.budgets
                        ],
                    ),
                    (
                        "3. Variance Commentary",
                        [
                            "- IT Operations exceeded its FY 2026 allocation slightly due to GPU inference scaling for AI Studio pilots.",
                            "- All other departments remained within approved budget ceilings.",
                        ],
                    ),
                ],
            ),
        )
    )

    # ── CUSTOMER SUPPORT DOCUMENTS (3) ─────────────────────────────────────────
    docs.append(
        GeneratedDemoDocument(
            title="Customer Complaints",
            filename="Customer Complaints.csv",
            department="Customer Support",
            allowed_roles=["support_manager", "data_analyst", "business_manager"],
            description="80 structured support complaint records linked to Customer IDs and resolution times.",
            content=_make_csv_bytes(
                [
                    {
                        "ticket_id": t["ticket_id"],
                        "customer_id": t["customer_id"],
                        "issue_category": t["issue_category"],
                        "priority": t["priority"],
                        "sentiment": t["sentiment"],
                        "resolution_time_hours": t["resolution_time_hours"],
                        "subject": t["subject"],
                    }
                    for t in bundle.tickets
                ]
            ),
        )
    )

    docs.append(
        GeneratedDemoDocument(
            title="Support Tickets",
            filename="Support Tickets.xlsx",
            department="Customer Support",
            allowed_roles=["support_manager", "data_analyst"],
            description="Full multi-sheet ticket tracker with category summary and ticket details.",
            content=_make_xlsx_bytes(
                [
                    ("Tickets_80", bundle.tickets),
                    (
                        "Category_Summary",
                        [{"category": k, "ticket_count": v} for k, v in sorted(cat_counts.items(), key=lambda kv: -kv[1])],
                    ),
                ]
            ),
        )
    )

    docs.append(
        GeneratedDemoDocument(
            title="Customer Feedback Report",
            filename="Customer Feedback Report.pdf",
            department="Customer Support",
            allowed_roles=["support_manager", "business_manager", "data_analyst"],
            description="Quarterly Voice-of-Customer synthesis, sentiment mix, and top complaint drivers.",
            content=build_pdf_bytes(
                title="Customer Feedback & Sentiment Report 2026",
                subtitle="Customer Support & Intelligence Team | 80 Analyzed Tickets",
                sections=[
                    (
                        "1. Most Common Customer Complaints",
                        [
                            f"- Top Complaint Category: {s['top_complaint_category']} ({s['top_complaint_count']} tickets), primarily duplicate invoice charges, payment gateway timeouts, and GST invoice updates.",
                            *[
                                f"- {cat}: {cnt} tickets"
                                for cat, cnt in sorted(cat_counts.items(), key=lambda kv: -kv[1])
                            ],
                        ],
                    ),
                    (
                        "2. Sentiment & Priority Distribution",
                        [
                            f"- Sentiment mix: {', '.join(f'{k}: {v}' for k, v in sent_counts.items())}",
                            f"- Priority mix: {', '.join(f'{k}: {v}' for k, v in prio_counts.items())}",
                        ],
                    ),
                    (
                        "3. Recommended Action Plan",
                        [
                            "- Add automated idempotency checks on billing retries to prevent duplicate monthly charges.",
                            "- Allocate additional Tier-2 payment support specialists during month-end renewal windows.",
                        ],
                    ),
                ],
            ),
        )
    )

    # ── IT OPERATIONS DOCUMENTS (3) ────────────────────────────────────────────
    docs.append(
        GeneratedDemoDocument(
            title="Server Monitoring Logs",
            filename="Server Monitoring Logs.csv",
            department="IT Operations",
            allowed_roles=["it_ops_manager", "data_analyst"],
            description="360 hourly telemetry rows across 6 Hyderabad servers including CPU anomaly windows.",
            content=_make_csv_bytes(bundle.server_logs),
        )
    )

    docs.append(
        GeneratedDemoDocument(
            title="Infrastructure Report",
            filename="Infrastructure Report.pdf",
            department="IT Operations",
            allowed_roles=["it_ops_manager", "data_analyst"],
            description="Cluster health summary highlighting unusual CPU utilization spikes and remediation.",
            content=build_pdf_bytes(
                title="Infrastructure & Telemetry Report 2026",
                subtitle="IT Operations & SRE | Hyderabad Production Cluster",
                sections=[
                    (
                        "1. Servers with Unusual CPU Usage",
                        [
                            "- Two servers exhibited statistically unusual CPU spikes (>85% sustained): srv-hyd-db-01 (PostgreSQL Primary DB, peak 97.8% CPU) and srv-hyd-ai-01 (GPU AI Inference Node, peak 99.1% CPU).",
                            "- All remaining nodes (srv-hyd-api-01, srv-hyd-api-02, srv-hyd-cache-01, srv-hyd-web-01) operated within nominal baseline envelopes.",
                        ],
                    ),
                    (
                        "2. Per-Server Telemetry Summary",
                        [
                            f"- {sid} ({st['role']}): avg CPU {sum(st['cpus'])/len(st['cpus']):.1f}%, peak CPU {max(st['cpus']):.1f}%, avg mem {sum(st['mems'])/len(st['mems']):.1f}%, spikes >=85%: {st['spikes']}, total errors: {st['errs']}"
                            for sid, st in srv_stats.items()
                        ],
                    ),
                    (
                        "3. Preventive Engineering Measures",
                        [
                            "- Enforce composite indexing on high-cardinality reporting tables before end-of-quarter closes.",
                            "- Schedule bulk document re-embedding jobs strictly off-peak with concurrency throttling.",
                        ],
                    ),
                ],
            ),
        )
    )

    docs.append(
        GeneratedDemoDocument(
            title="System Incident History",
            filename="System Incident History.xlsx",
            department="IT Operations",
            allowed_roles=["it_ops_manager"],
            description="Restricted post-mortem log of production incidents, root causes, and resolutions.",
            content=_make_xlsx_bytes([("Incidents_2026", bundle.incidents)]),
        )
    )

    return docs
