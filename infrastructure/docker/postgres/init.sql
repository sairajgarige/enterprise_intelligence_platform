-- Enterprise Intelligence & Autonomous AI Platform
-- PostgreSQL bootstrap script executed on first container initialization.

-- UUID and cryptographic helper functions
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Vector similarity extension for future RAG phases (included in pgvector/pgvector:pg16)
CREATE EXTENSION IF NOT EXISTS "vector";
