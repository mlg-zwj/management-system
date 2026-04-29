import re
import sys
from pathlib import Path

try:
    import psycopg2
except ImportError:
    print("Please install psycopg2-binary first: pip install psycopg2-binary")
    sys.exit(1)


ROOT_DIR = Path(__file__).resolve().parent
ENV_FILE = ROOT_DIR / "ruoyi-fastapi-backend" / ".env.dev"


def _load_env_value(text: str, key: str, default: str) -> str:
    pattern = rf"^\s*{re.escape(key)}\s*=\s*['\"]?(.*?)['\"]?\s*$"
    match = re.search(pattern, text, re.MULTILINE)
    return match.group(1).strip() if match else default


def load_db_config() -> dict[str, str]:
    if not ENV_FILE.exists():
        raise FileNotFoundError(f"Env file not found: {ENV_FILE}")

    text = ENV_FILE.read_text(encoding="utf-8")
    return {
        "host": _load_env_value(text, "DB_HOST", "127.0.0.1"),
        "port": _load_env_value(text, "DB_PORT", "5432"),
        "user": _load_env_value(text, "DB_USERNAME", "postgres"),
        "password": _load_env_value(text, "DB_PASSWORD", ""),
        "dbname": _load_env_value(text, "DB_DATABASE", "postgres"),
    }


def main() -> int:
    config = load_db_config()
    print(
        f"Connecting to PostgreSQL {config['host']}:{config['port']} / {config['dbname']} as {config['user']}..."
    )

    conn = None
    cur = None
    try:
        conn = psycopg2.connect(
            host=config["host"],
            port=int(config["port"]),
            user=config["user"],
            password=config["password"],
            dbname=config["dbname"],
        )
        cur = conn.cursor()

        cur.execute(
            """
            SELECT COUNT(*), COALESCE(SUM(stock_quantity), 0)
            FROM material
            WHERE COALESCE(is_deleted, 0) = 0
            """
        )
        before_count, before_sum = cur.fetchone()

        cur.execute(
            """
            UPDATE material
            SET stock_quantity = COALESCE(stock_quantity, 0) + 10,
                updated_at = NOW()
            WHERE COALESCE(is_deleted, 0) = 0
            """
        )
        affected_rows = cur.rowcount

        cur.execute(
            """
            SELECT COUNT(*), COALESCE(SUM(stock_quantity), 0)
            FROM material
            WHERE COALESCE(is_deleted, 0) = 0
            """
        )
        after_count, after_sum = cur.fetchone()

        conn.commit()

        print("Done.")
        print(f"Active material rows: {before_count}")
        print(f"Updated rows: {affected_rows}")
        print(f"Stock sum before: {before_sum}")
        print(f"Stock sum after : {after_sum}")
        return 0
    except Exception as exc:
        if conn is not None:
            conn.rollback()
        print(f"Failed: {exc}")
        return 1
    finally:
        if cur is not None:
            cur.close()
        if conn is not None:
            conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
