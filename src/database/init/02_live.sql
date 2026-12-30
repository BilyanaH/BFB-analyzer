CREATE SCHEMA IF NOT EXISTS live;

CREATE TABLE live.price_daily (
    LIKE public.price_daily INCLUDING ALL
);

CREATE TABLE live.index_daily (
    LIKE public.index_daily INCLUDING ALL
);

CREATE TABLE live.quotes (
  ticker text PRIMARY KEY,
  price_eur numeric CHECK (price_eur > 0),
  market_cap_eur numeric,
  fetched_at timestamptz NOT NULL
);

CREATE TABLE live.trades (
  trade_id text PRIMARY KEY,
  isin text NOT NULL,
  ts timestamptz NOT NULL,
  price_eur numeric NOT NULL CHECK (price_eur > 0),
  qty bigint NOT NULL CHECK (qty > 0),
  venue text NOT NULL
);
CREATE INDEX ON live.trades (isin, ts);

CREATE TABLE live.best_orders (
  isin text PRIMARY KEY,
  ts timestamptz NOT NULL,
  bid numeric,
  bid_qty bigint,
  ask numeric,
  ask_qty bigint
);

CREATE TABLE live.status (
  source text PRIMARY KEY,
  last_ok timestamptz,
  last_try timestamptz,
  error text
);