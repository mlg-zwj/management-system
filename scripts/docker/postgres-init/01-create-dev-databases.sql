\set ON_ERROR_STOP on

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'agent') THEN
    CREATE ROLE agent LOGIN PASSWORD 'agent';
  END IF;

  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'agent_auth') THEN
    CREATE ROLE agent_auth LOGIN PASSWORD 'agent_auth';
  END IF;
END
$$;

SELECT 'CREATE DATABASE erp OWNER postgres'
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'erp')\gexec

SELECT 'CREATE DATABASE agent OWNER agent'
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'agent')\gexec

SELECT 'CREATE DATABASE agent_auth OWNER agent_auth'
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'agent_auth')\gexec

GRANT ALL PRIVILEGES ON DATABASE erp TO postgres;
GRANT ALL PRIVILEGES ON DATABASE agent TO agent;
GRANT ALL PRIVILEGES ON DATABASE agent_auth TO agent_auth;
