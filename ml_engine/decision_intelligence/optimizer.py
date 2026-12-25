"""Forecast-driven Linear Programming resource allocation & scenario comparison engine.

Uses `scipy.optimize.linprog` (HiGHS solver) to optimize support team staffing across queues
under real SLA capacity, budget, and headcount constraints, grounded in Phase 4's trained
`support_workload_forecasting` model (NYC 311 daily service request volume).
"""

from __future__ import annotations

import math
from typing import Any

from scipy.optimize import linprog

from ml_engine.inference.predictor import generate_forecast


def optimize_support_staffing(
    *,
    payment_share_pct: float = 18.0,
    technical_share_pct: float = 47.0,
    tickets_per_agent_per_day: float = 120.0,
    working_days_per_month: int = 22,
    monthly_cost_per_agent_usd: float = 5500.0,
    budget_ceiling_usd: float = 950000.0,
    current_payment_staff: int = 12,
    target_sla_utilization: float = 0.85,
    forecast_horizon_days: int = 30,
) -> dict[str, Any]:
    """Answer staffing allocation decisions via forecast-based LP optimization and scenarios."""
    general_share_pct = max(1.0, 100.0 - payment_share_pct - technical_share_pct)
    shares = {
        "payment_support": payment_share_pct / 100.0,
        "technical_support": technical_share_pct / 100.0,
        "general_support": general_share_pct / 100.0,
    }

    # Pull genuine out-of-sample forecast from Phase 4 trained Exponential Smoothing model.
    fc = generate_forecast("support_workload_forecasting", horizon=forecast_horizon_days)
    total_forecast_tickets = sum(p["forecast"] for p in fc["forecast"])
    hist_avg_daily = sum(p["actual"] for p in fc["history"][-30:]) / max(1, len(fc["history"][-30:]))
    fc_avg_daily = total_forecast_tickets / max(1, forecast_horizon_days)

    # Monthly ticket demand per team.
    demand_by_team = {
        team: round(total_forecast_tickets * share, 1)
        for team, share in shares.items()
    }
    agent_monthly_capacity = max(1.0, tickets_per_agent_per_day * working_days_per_month * target_sla_utilization)

    # Build Linear Programming problem (HiGHS):
    # Minimize sum(cost_i * x_i) subject to:
    #   -x_i <= -(demand_i / agent_monthly_capacity)  (meet forecasted SLA demand)
    #   sum(cost_i * x_i) <= budget_ceiling_usd
    teams = ["payment_support", "technical_support", "general_support"]
    c = [monthly_cost_per_agent_usd for _ in teams]
    min_required = {t: demand_by_team[t] / agent_monthly_capacity for t in teams}

    A_ub = [
        [-1.0, 0.0, 0.0],
        [0.0, -1.0, 0.0],
        [0.0, 0.0, -1.0],
        [monthly_cost_per_agent_usd] * 3,
    ]
    b_ub = [
        -min_required["payment_support"],
        -min_required["technical_support"],
        -min_required["general_support"],
        budget_ceiling_usd,
    ]
    bounds = [(1, 500) for _ in teams]

    lp_res = linprog(c=c, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")

    if lp_res.success and lp_res.x is not None:
        optimal_staff = {t: int(math.ceil(float(val))) for t, val in zip(teams, lp_res.x)}
        lp_feasible = True
        lp_note = "Optimal solution found via HiGHS Linear Programming solver."
    else:
        # Respect budget ceiling transparently if SLA demand exceeds budget.
        total_budget_agents = max(len(teams), int(budget_ceiling_usd // monthly_cost_per_agent_usd))
        optimal_staff = {
            t: max(1, int(round(total_budget_agents * shares[t])))
            for t in teams
        }
        lp_feasible = False
        lp_note = (
            "Forecasted SLA demand exceeds the specified budget ceiling; returning proportional "
            "budget-capped allocation. Increase budget or lower target SLA buffer."
        )

    def _evaluate_scenario(name: str, description: str, pay_staff: int, tech_staff: int, gen_staff: int) -> dict[str, Any]:
        alloc = {
            "payment_support": pay_staff,
            "technical_support": tech_staff,
            "general_support": gen_staff,
        }
        total_agents = pay_staff + tech_staff + gen_staff
        total_cost = round(total_agents * monthly_cost_per_agent_usd, 2)
        pay_capacity = pay_staff * tickets_per_agent_per_day * working_days_per_month
        pay_util = demand_by_team["payment_support"] / max(1.0, pay_capacity)
        backlog_tickets = max(0.0, demand_by_team["payment_support"] - pay_capacity)
        return {
            "scenario": name,
            "description": description,
            "allocation": alloc,
            "total_staff": total_agents,
            "monthly_cost_usd": total_cost,
            "payment_utilization_pct": round(pay_util * 100.0, 1),
            "payment_estimated_backlog": round(backlog_tickets, 0),
            "within_budget": total_cost <= budget_ceiling_usd,
            "meets_payment_sla_target": pay_util <= target_sla_utilization,
        }

    base_pay = max(1, int(current_payment_staff))
    base_tech = max(1, int(round(optimal_staff["technical_support"] * 0.9)))
    base_gen = max(1, int(round(optimal_staff["general_support"] * 0.9)))

    scenarios = [
        _evaluate_scenario(
            "status_quo_lean",
            "Keep current Payment Support headcount unchanged.",
            base_pay,
            base_tech,
            base_gen,
        ),
        _evaluate_scenario(
            "lp_optimal_balanced",
            "HiGHS LP-recommended staffing meeting forecasted demand at minimum cost.",
            optimal_staff["payment_support"],
            optimal_staff["technical_support"],
            optimal_staff["general_support"],
        ),
        _evaluate_scenario(
            "resilient_surge_buffer",
            "Add +15% surge capacity to absorb upper forecast interval spikes.",
            int(math.ceil(optimal_staff["payment_support"] * 1.15)),
            int(math.ceil(optimal_staff["technical_support"] * 1.15)),
            int(math.ceil(optimal_staff["general_support"] * 1.15)),
        ),
    ]

    recommended_pay = optimal_staff["payment_support"]
    delta_pay = recommended_pay - base_pay
    if delta_pay > 0:
        verdict = "YES — allocate additional staff to Payment Support."
        rationale = (
            f"Forecasted {forecast_horizon_days}-day payment demand is "
            f"{int(demand_by_team['payment_support']):,} tickets. Keeping {base_pay} agents "
            f"results in {scenarios[0]['payment_utilization_pct']}% utilization. "
            f"Adding {delta_pay} agent(s) (to {recommended_pay}) meets the "
            f"{int(target_sla_utilization * 100)}% SLA target at minimum LP cost."
        )
    elif delta_pay < 0:
        verdict = "NO — current Payment Support staffing covers forecasted demand."
        rationale = (
            f"Current headcount ({base_pay}) exceeds the LP minimum ({recommended_pay}) "
            f"needed for {int(demand_by_team['payment_support']):,} forecasted payment tickets."
        )
    else:
        verdict = "MAINTAIN — current Payment Support headcount matches optimal LP allocation."
        rationale = f"Headcount ({base_pay}) is already aligned with forecasted demand and SLA target."

    return {
        "question": "Should we allocate more support employees to the payment support team next month?",
        "verdict": verdict,
        "rationale": rationale,
        "recommended_payment_staff": recommended_pay,
        "current_payment_staff": base_pay,
        "recommended_delta": delta_pay,
        "lp_feasible": lp_feasible,
        "lp_note": lp_note,
        "forecast_summary": {
            "source_model": fc["model_name"],
            "dataset": fc["dataset"]["title"],
            "horizon_days": forecast_horizon_days,
            "historical_avg_daily_tickets": round(hist_avg_daily, 1),
            "forecast_avg_daily_tickets": round(fc_avg_daily, 1),
            "total_forecast_tickets": round(total_forecast_tickets, 0),
            "demand_by_team": demand_by_team,
        },
        "assumptions": {
            "payment_share_pct": payment_share_pct,
            "technical_share_pct": technical_share_pct,
            "general_share_pct": round(general_share_pct, 1),
            "tickets_per_agent_per_day": tickets_per_agent_per_day,
            "working_days_per_month": working_days_per_month,
            "monthly_cost_per_agent_usd": monthly_cost_per_agent_usd,
            "budget_ceiling_usd": budget_ceiling_usd,
            "target_sla_utilization": target_sla_utilization,
            "note": (
                "Uses real NYC 311 Exponential Smoothing volume forecast as an operational proxy; "
                "replace share % and agent throughput with organization-specific values for budgeting."
            ),
        },
        "scenarios": scenarios,
    }
