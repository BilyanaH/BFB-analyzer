\getenv collector_password COLLECTOR_PASSWORD
\getenv app_password APP_PASSWORD
\getenv logger_password LOGGER_PASSWORD

CREATE ROLE collector LOGIN PASSWORD :'collector_password';
CREATE ROLE app LOGIN PASSWORD :'app_password';
CREATE ROLE logger LOGIN PASSWORD :'logger_password';

GRANT USAGE ON SCHEMA public, live TO collector, app;
GRANT USAGE ON SCHEMA public TO logger;

GRANT SELECT, INSERT, UPDATE, DELETE, TRUNCATE ON ALL TABLES IN SCHEMA public, live TO collector;
GRANT SELECT ON ALL TABLES IN SCHEMA public, live TO app;
REVOKE ALL ON llm_log FROM app, collector;
GRANT SELECT, INSERT ON llm_log TO logger;
