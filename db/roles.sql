\getenv officer_password OFFICER_APP_DB_PASSWORD
\getenv claim_password CLAIM_STEP_DB_PASSWORD
\getenv platform_password COUNSELING_APP_DB_PASSWORD
\getenv migrator_password MIGRATOR_DB_PASSWORD

SELECT format(
    CASE WHEN EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'officer_app')
        THEN 'ALTER ROLE officer_app LOGIN PASSWORD %L'
        ELSE 'CREATE ROLE officer_app LOGIN PASSWORD %L'
    END,
    :'officer_password'
) \gexec
SELECT format(
    CASE WHEN EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'claim_step')
        THEN 'ALTER ROLE claim_step LOGIN PASSWORD %L'
        ELSE 'CREATE ROLE claim_step LOGIN PASSWORD %L'
    END,
    :'claim_password'
) \gexec
SELECT format(
    CASE WHEN EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'counseling_app')
        THEN 'ALTER ROLE counseling_app LOGIN PASSWORD %L'
        ELSE 'CREATE ROLE counseling_app LOGIN PASSWORD %L'
    END,
    :'platform_password'
) \gexec
SELECT format(
    CASE WHEN EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'migrator')
        THEN 'ALTER ROLE migrator LOGIN PASSWORD %L'
        ELSE 'CREATE ROLE migrator LOGIN PASSWORD %L'
    END,
    :'migrator_password'
) \gexec

REVOKE ALL ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM PUBLIC;
SELECT format('REVOKE ALL ON DATABASE %I FROM PUBLIC', current_database()) \gexec

SELECT format(
    'GRANT CONNECT ON DATABASE %I TO officer_app, claim_step, counseling_app, migrator',
    current_database()
) \gexec
GRANT USAGE ON SCHEMA public TO officer_app, claim_step, counseling_app;
GRANT USAGE, CREATE ON SCHEMA public TO migrator;

SELECT (
    to_regclass('public.registry_person') IS NOT NULL
    AND to_regclass('public.officer_user') IS NOT NULL
    AND to_regclass('public.officer_session') IS NOT NULL
) AS officer_tables_exist \gset
\if :officer_tables_exist
GRANT SELECT, INSERT, UPDATE ON registry_person TO officer_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON officer_user, officer_session TO officer_app;
\endif

SELECT to_regclass('public.claim') IS NOT NULL AS claim_table_exists \gset
\if :claim_table_exists
GRANT INSERT ON claim TO officer_app;
GRANT SELECT, DELETE ON claim TO claim_step;
GRANT UPDATE (name) ON claim TO claim_step;
\endif

SELECT (
    to_regclass('public.account') IS NOT NULL
    AND to_regclass('public.key_list_entry') IS NOT NULL
    AND to_regclass('public.ec_link') IS NOT NULL
    AND to_regclass('public.pending_pairing') IS NOT NULL
    AND to_regclass('public.sms_challenge') IS NOT NULL
) AS claim_step_tables_exist \gset
\if :claim_step_tables_exist
GRANT SELECT, INSERT, UPDATE, DELETE
    ON account, key_list_entry, ec_link, pending_pairing, sms_challenge
    TO claim_step;
GRANT SELECT ON auth_token TO claim_step;
GRANT INSERT ON audit_event TO claim_step;
\endif

SELECT (
    to_regclass('public.account') IS NOT NULL
    AND to_regclass('public.key_list_entry') IS NOT NULL
    AND to_regclass('public.ec_link') IS NOT NULL
    AND to_regclass('public.pending_pairing') IS NOT NULL
    AND to_regclass('public.audit_event') IS NOT NULL
    AND to_regclass('public.auth_token') IS NOT NULL
    AND to_regclass('public.sms_challenge') IS NOT NULL
) AS platform_tables_exist \gset
\if :platform_tables_exist
GRANT SELECT, INSERT, UPDATE, DELETE
    ON account, key_list_entry, ec_link, pending_pairing, audit_event, auth_token, sms_challenge
    TO counseling_app;
\endif

GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO migrator;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO migrator;
ALTER DEFAULT PRIVILEGES FOR ROLE migrator IN SCHEMA public
    REVOKE ALL ON TABLES FROM PUBLIC;
ALTER DEFAULT PRIVILEGES FOR ROLE migrator IN SCHEMA public
    GRANT ALL PRIVILEGES ON TABLES TO migrator;
ALTER DEFAULT PRIVILEGES FOR ROLE migrator IN SCHEMA public
    GRANT ALL PRIVILEGES ON SEQUENCES TO migrator;
