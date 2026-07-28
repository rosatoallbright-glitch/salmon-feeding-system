FROM timescale/timescaledb:2.16.1-pg16

RUN apk add --no-cache postgresql-pgvector

# The pgvector extension will be enabled via CREATE EXTENSION IF NOT EXISTS vector
# in the Alembic migration 0004. No postgresql.conf changes needed.
