CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE companies(
    ticker text PRIMARY KEY CHECK (ticker ~ '^[A-Z0-9]+$'),
    isin text NOT NULL UNIQUE CHECK (length(isin) = 12),
    name text NOT NULL,
    sector_code text,
    segment_code int,
    indexes text[] NOT NULL DEFAULT '{}',
    shares_outstanding bigint CHECK (shares_outstanding > 0),
    free_float_pct numeric(6,2) CHECK (free_float_pct BETWEEN 0 AND 100),
    report_template text NOT NULL DEFAULT 'standard' CHECK (report_template IN ('standard','bank')),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE company_aliases (
    alias text PRIMARY KEY CHECK (alias = lower(alias)),
    ticker text NOT NULL REFERENCES companies ON DELETE CASCADE
);

CREATE TABLE price_daily (
    ticker text NOT NULL REFERENCES companies ON DELETE CASCADE,
    trade_date date NOT NULL,
    price_close numeric(14, 4) NOT NULL CHECK(price_close > 0),
    price_avg numeric(14, 4),
    volume bigint NOT NULL DEFAULT 0 CHECK (volume >= 0),
    pe numeric, 
    pe_cons numeric, 
    pb numeric, 
    db_cons numeric,
    PRIMARY KEY (ticker, trade_date)
);

CREATE TABLE corporate_events (
    ticker text NOT NULL REFERENCES companies ON DELETE CASCADE,
    event_date date NOT NULL,
    event_code text NOT NULL,
    event_no smallint NOT NULL DEFAULT 1 CHECK (event_no > 0),
    amount numeric,
    currency text,
    last_price numeric,
    corr_factor numeric,
    next_date date,
    PRIMARY KEY (ticker, event_date, event_code)
);

CREATE TABLE index_daily(
    index_code text NOT NULL,
    trade_date date NOT NULL,
    value numeric(14, 4) NOT NULL,
    pe numeric,
    pb numeric,
    PRIMARY KEY (index_code, trade_date)
);

CREATE TABLE trading_snapshot (
    ticker text PRIMARY KEY REFERENCES companies ON DELETE CASCADE,
    as_of date NOT NULL,
    last_price_eur numeric,
    trades_365d int,
    volume_365d bigint,
    sessions_365d int
);

CREATE TABLE financial_reports (
    report_id int PRIMARY KEY,
    ticker text NOT NULL REFERENCES companies ON DELETE CASCADE,
    fiscal_year int NOT NULL,
    period text NOT NULL CHECK (period IN ('Q1','Q2','Q3','Q4','FY')),
    consolidated boolean NOT NULL,
    title text NOT NULL,
    currency text NOT NULL CHECK (currency IN ('EUR','BGN')),
    is_valid boolean NOT NULL DEFAULT false,
    check_note text,
    loaded_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX ON financial_reports (ticker, consolidated, period, fiscal_year DESC);

CREATE TABLE financial_lines (
    report_id int NOT NULL REFERENCES financial_reports ON DELETE CASCADE,
    statement text NOT NULL CHECK (statement IN ('balance','income','cashflow')),
    line_id text NOT NULL,
    line_name text NOT NULL,
    value_orig_k numeric,
    value_eur_k  numeric,
    PRIMARY KEY (report_id, statement, line_id)
);

CREATE TABLE ratios(
  ticker text NOT NULL REFERENCES companies ON DELETE CASCADE,
  ratio text NOT NULL, 
  period text NOT NULL,
  value numeric,
  unit text,
  PRIMARY KEY (ticker, ratio, period)
);

CREATE TABLE dividends (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  ticker text NOT NULL REFERENCES companies ON DELETE CASCADE,
  year int NOT NULL, 
  amount numeric NOT NULL, 
  currency text NOT NULL, 
  amount_eur numeric NOT NULL
);

CREATE TABLE news (
  news_id text PRIMARY KEY,
  ticker text NOT NULL REFERENCES companies ON DELETE CASCADE,
  published date NOT NULL, 
  title text NOT NULL, 
  body text NOT NULL, 
  url text
);
CREATE INDEX ON news (ticker, published DESC);

CREATE TABLE news_chunks (
  chunk_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  news_id text NOT NULL REFERENCES news ON DELETE CASCADE,
  chunk_no int NOT NULL,
  content text NOT NULL,
  embedding vector(1024) NOT NULL,
  UNIQUE (news_id, chunk_no)
);

CREATE TABLE llm_log (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  created_at timestamptz NOT NULL DEFAULT now(),
  session_id text, 
  question text NOT NULL, 
  answer jsonb, 
  tools_used text[],
  model text, 
  input_tokens int, 
  output_tokens int, 
  cost_usd numeric(10,6),
  duration_ms int,
  cache_key text,
  error text
);
CREATE INDEX ON llm_log (cache_key, created_at DESC);
