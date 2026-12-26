# Contributing Guidelines

Thank you for your interest in contributing to the **Enterprise Intelligence & Autonomous AI Platform**!

## Development Workflow
1. Fork the repository and create a feature branch from `main`:
   ```bash
   git checkout -b feat/your-feature-name
   ```
2. Keep changes focused, modular, and well-typed (Python type hints + strict TypeScript).
3. Never commit `.env` files, API keys, passwords, private datasets, local `.db` files, or large `.joblib` model binaries.
4. Update or add unit/integration tests for any new API endpoint, RBAC rule, or UI workflow.
5. Update relevant documentation under `docs/` or `documentation/` if contracts or architecture change.

## Quality Gates Before Opening a PR
- **Backend tests**:
  ```bash
  cd backend && PYTHONPATH=.. pytest ../tests/ -v
  ```
- **Frontend typecheck & build**:
  ```bash
  cd frontend && npm run typecheck && npm run build
  ```
- **Database migrations**: Any schema change must include a reversible Alembic migration verified with `alembic upgrade head` and `alembic downgrade -1`.
- **Security review**: Verify every new endpoint enforces authentication, granular RBAC permissions, and `organization_id` tenant isolation.

## Commit Message Convention
Use clear, conventional commit prefixes:
- `feat:` — New user-facing feature or module
- `fix:` — Bug fix
- `docs:` — Documentation updates
- `chore:` — Maintenance, dependencies, or CI updates
- `test:` — Test additions or improvements
- `security:` — Security hardening or vulnerability fixes

## Reporting Security Issues
Do **not** open public GitHub issues containing real credentials, tokens, or exploit details. Report security concerns privately to the repository maintainer.
