-- ИЗМИСЛЕНИ данни за разработка. Само тикерите, имената и ISIN кодовете са истински.
-- Преди зареждане на реални данни: TRUNCATE companies, index_daily CASCADE;

INSERT INTO companies (ticker, isin, name, indexes, shares_outstanding) VALUES
  ('SFA',  'BG11SOSOBT18', 'Софарма АД', '{SOFIX}', 500000000),
  ('SLYG', 'BG1100003166', 'Шелли Груп', '{SOFIX}',  20000000);

INSERT INTO company_aliases (alias, ticker) VALUES
  ('софарма', 'SFA'),  ('sopharma', 'SFA'),
  ('шелли',   'SLYG'), ('shelly',   'SLYG'), ('алтерко', 'SLYG');

-- 30 работни дни, 12.11–23.12.2026. SFA: 3,00 → 3,30 (+10 %). SLYG: 50,00 → 45,00 (−10 %).
-- На 10-ия ден няма сделки (volume = 0).
WITH days AS (
  SELECT d::date AS day, row_number() OVER (ORDER BY d) - 1 AS i
  FROM generate_series(date '2026-11-12', date '2026-12-23', interval '1 day') d
  WHERE extract(isodow FROM d) < 6
), base (ticker, first_price, last_price, base_volume) AS (
  VALUES ('SFA', 3.00, 3.30, 40000), ('SLYG', 50.00, 45.00, 2000)
)
INSERT INTO price_daily (ticker, trade_date, price_close, price_avg, volume)
SELECT ticker, day, p, p, CASE WHEN i = 9 THEN 0 ELSE base_volume + (i * 37 % 11) * base_volume / 20 END
FROM base CROSS JOIN days
CROSS JOIN LATERAL (
  SELECT round((first_price + (last_price - first_price) * i / 29
                + first_price * 0.02 * sin(pi() * i / 29 * 4)::numeric), 4) AS p
) x;

-- SOFIX: 2000 → 2100 (+5 %)
INSERT INTO index_daily (index_code, trade_date, value)
SELECT 'SOFIX', trade_date, round(2000 + 100 * (row_number() OVER (ORDER BY trade_date) - 1) / 29.0, 4)
FROM price_daily WHERE ticker = 'SFA';

INSERT INTO trading_snapshot (ticker, as_of, last_price_eur, trades_365d, volume_365d, sessions_365d) VALUES
  ('SFA',  '2026-12-23',  3.30, 10000, 12000000, 250),   -- 40 сделки на сесия
  ('SLYG', '2026-12-23', 45.00,   500,   600000, 250);   -- 2 на сесия: слаба търговия

-- По 2 консолидирани отчета на компания, Q3 срещу Q3. 2025 е в лева, както при истинските.
-- Отрицателните id не могат да съвпаднат с истинските от listfinreports.
INSERT INTO financial_reports (report_id, ticker, fiscal_year, period, consolidated, title, currency, is_valid) VALUES
  (-1, 'SFA',  2026, 'Q3', true, 'ТЕСТОВ консолидиран отчет Q3 2026', 'EUR', true),
  (-2, 'SFA',  2025, 'Q3', true, 'ТЕСТОВ консолидиран отчет Q3 2025', 'BGN', true),
  (-3, 'SLYG', 2026, 'Q3', true, 'ТЕСТОВ консолидиран отчет Q3 2026', 'EUR', true),
  (-4, 'SLYG', 2025, 'Q3', true, 'ТЕСТОВ консолидиран отчет Q3 2025', 'BGN', true);

-- Хиляди евро, в реда на отчетите -1, -2, -3, -4. Активи (1) = 2.1 + 2.2 + 2.3 + 2.4.
-- Нетна печалба = 1.9 − 2.8: SFA 50 000 срещу 40 000 (+25 %), SLYG 30 000 срещу 20 000 (+50 %).
WITH v (statement, line_id, line_name, eur) AS (VALUES
  ('balance', '1',   'Общо активи',             ARRAY[1000000, 900000, 200000, 150000]),
  ('balance', '2.1', 'Собствен капитал',        ARRAY[ 500000, 450000, 140000, 110000]),
  ('balance', '2.2', 'Малцинствено участие',    ARRAY[  20000,  18000,   2000,   1000]),
  ('balance', '2.3', 'Нетекущи пасиви',         ARRAY[ 120000, 112000,  18000,  14000]),
  ('balance', '2.4', 'Текущи пасиви',           ARRAY[ 360000, 320000,  40000,  25000]),
  ('income',  '2.1', 'Приходи',                 ARRAY[ 900000, 800000, 100000,  80000]),
  ('income',  '1.9', 'Печалба',                 ARRAY[  55000,  44000,  30500,  20200]),
  ('income',  '2.8', 'Печалба за малцинството', ARRAY[   5000,   4000,    500,    200])
)
INSERT INTO financial_lines (report_id, statement, line_id, line_name, value_orig_k, value_eur_k)
SELECT r.report_id, v.statement, v.line_id, v.line_name,
       CASE r.currency WHEN 'BGN' THEN round(v.eur[-r.report_id] * 1.95583) ELSE v.eur[-r.report_id] END,
       v.eur[-r.report_id]
FROM v CROSS JOIN financial_reports r
WHERE r.report_id BETWEEN -4 AND -1;
