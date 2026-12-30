-- ИЗМИСЛЕНИ данни за разработка и тестове.
-- Истински са само тикерите, имената и ISIN кодовете.
-- Преди зареждане на реални данни: TRUNCATE companies, index_daily CASCADE;
--
-- Очаквани резултати за 12.11–23.12.2026:
--   SFA:   3,00 → 3,30   (+10 %), най-висока цена 3,50 на 01.12
--   SLYG: 50,00 → 45,00  (−10 %), най-ниска цена 40,00 на 01.12
--   SOFIX: 2000 → 2100   (+5 %)
--   Нетна печалба Q3 2026 спрямо Q3 2025: SFA +25 %, SLYG +50 %

BEGIN;

-- ========== Компании ==========
INSERT INTO companies (ticker, isin, name, indexes, shares_outstanding) VALUES
  ('SFA',  'BG11SOSOBT18', 'Софарма АД', '{SOFIX}', 500000000),
  ('SLYG', 'BG1100003166', 'Шелли Груп', '{SOFIX}',  20000000);

INSERT INTO company_aliases (alias, ticker) VALUES
  ('софарма',  'SFA'),
  ('sopharma', 'SFA'),
  ('шелли',    'SLYG'),
  ('shelly',   'SLYG'),
  ('алтерко',  'SLYG');

-- ========== Цени: 30 работни дни, равномерно от първата до последната ==========
WITH days AS (
  SELECT day::date AS trade_date,
         row_number() OVER (ORDER BY day) - 1 AS n     -- 0, 1, … 29
  FROM generate_series(date '2026-11-12', date '2026-12-23', interval '1 day') AS day
  WHERE extract(isodow FROM day) <= 5                  -- без събота и неделя
),
stocks (ticker, first_price, last_price, volume) AS (
  VALUES ('SFA',   3.00,  3.30, 40000),
         ('SLYG', 50.00, 45.00,  2000)
)
INSERT INTO price_daily (ticker, trade_date, price_close, volume)
SELECT ticker,
       trade_date,
       round(first_price + (last_price - first_price) * n / 29, 4),
       volume
FROM stocks CROSS JOIN days;

UPDATE price_daily SET price_close = 3.50  WHERE ticker = 'SFA'  AND trade_date = '2026-12-01';
UPDATE price_daily SET price_close = 40.00 WHERE ticker = 'SLYG' AND trade_date = '2026-12-01';
UPDATE price_daily SET price_avg = price_close;
UPDATE price_daily SET volume = 0 WHERE trade_date = '2026-11-25';    -- ден без сделки

INSERT INTO index_daily (index_code, trade_date, value)
SELECT 'SOFIX',
       trade_date,
       round(2000 + 100 * (row_number() OVER (ORDER BY trade_date) - 1) / 29.0, 4)
FROM price_daily
WHERE ticker = 'SFA';

-- ========== Ликвидност ==========
INSERT INTO trading_snapshot
  (ticker, as_of, last_price_eur, trades_365d, volume_365d, sessions_365d) VALUES
  ('SFA',  '2026-12-23',  3.30, 10000, 12000000, 250),  -- 40 сделки на сесия
  ('SLYG', '2026-12-23', 45.00,   500,   600000, 250);  -- 2 сделки на сесия: слаба търговия

-- ========== Отчети ==========
INSERT INTO financial_reports
  (report_id, ticker, fiscal_year, period, consolidated, title, currency, is_valid) VALUES
  (-1, 'SFA',  2026, 'Q3', true, 'ТЕСТОВ отчет Q3 2026', 'EUR', true),
  (-2, 'SFA',  2025, 'Q3', true, 'ТЕСТОВ отчет Q3 2025', 'BGN', true),
  (-3, 'SLYG', 2026, 'Q3', true, 'ТЕСТОВ отчет Q3 2026', 'EUR', true),
  (-4, 'SLYG', 2025, 'Q3', true, 'ТЕСТОВ отчет Q3 2025', 'BGN', true);

-- Един ред е един отчет, в хиляди евро. Активи = капитал + малцинствено участие + пасиви.
WITH totals (report_id, assets, equity, minority, long_debt, short_debt,
             revenue, profit, minority_profit) AS (
  VALUES (-1, 1000000, 500000, 20000, 120000, 360000, 900000, 55000, 5000),
         (-2,  900000, 450000, 18000, 112000, 320000, 800000, 44000, 4000),
         (-3,  200000, 140000,  2000,  18000,  40000, 100000, 30500,  500),
         (-4,  150000, 110000,  1000,  14000,  25000,  80000, 20200,  200)
)
INSERT INTO financial_lines
  (report_id, statement, line_id, line_name, value_orig_k, value_eur_k)
SELECT report_id,
       statement,
       line_id,
       line_name,
       CASE currency WHEN 'BGN' THEN round(eur * 1.95583) ELSE eur END,
       eur
FROM totals
JOIN financial_reports USING (report_id)
CROSS JOIN LATERAL (VALUES
  ('balance', '1',   'Общо активи',             assets),
  ('balance', '2.1', 'Собствен капитал',        equity),
  ('balance', '2.2', 'Малцинствено участие',    minority),
  ('balance', '2.3', 'Нетекущи пасиви',         long_debt),
  ('balance', '2.4', 'Текущи пасиви',           short_debt),
  ('income',  '2.1', 'Приходи',                 revenue),
  ('income',  '1.9', 'Печалба',                 profit),
  ('income',  '2.8', 'Печалба за малцинството', minority_profit)
) AS lines (statement, line_id, line_name, eur);

COMMIT;
