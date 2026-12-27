CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS hstore;
CREATE SCHEMA IF NOT EXISTS geonusa;
CREATE TABLE IF NOT EXISTS geonusa.import_runs (
  id bigserial PRIMARY KEY,
  source_file text NOT NULL,
  started_at timestamptz NOT NULL DEFAULT now(),
  finished_at timestamptz,
  status text NOT NULL CHECK (status IN ('running','succeeded','failed')),
  details jsonb NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX IF NOT EXISTS import_runs_started_at_idx ON geonusa.import_runs (started_at DESC);
