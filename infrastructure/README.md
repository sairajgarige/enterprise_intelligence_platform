# Infrastructure

Containerization, environment templates, database initialization scripts, and observability configs.

## Contents
- `docker/postgres/init.sql` — PostgreSQL initialization script (enables `pgcrypto` and conditionally notes `pgvector`)
- `monitoring/prometheus/prometheus.yml` — Prometheus scrape configuration scaffold
- `monitoring/grafana/` — Reserved for Grafana provisioning and dashboards (later phase)
- `env/` — Service-specific environment templates
