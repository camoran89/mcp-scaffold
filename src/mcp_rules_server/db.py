from __future__ import annotations

import json
import os
from datetime import datetime
from typing import Any, Dict, Optional

from . import sql_queries

try:
    import asyncpg
    ASYNCPG_AVAILABLE = True
except ImportError:
    ASYNCPG_AVAILABLE = False


class PostgresClient:
    """Async PostgreSQL client for validation reports."""

    def __init__(self) -> None:
        self.pool: Optional[Any] = None
        self._dsn = os.getenv("POSTGRES_DSN")
        self._enabled = bool(self._dsn) and ASYNCPG_AVAILABLE

    async def connect(self) -> None:
        """Initialize connection pool if enabled."""
        if not self._enabled:
            return
        try:
            self.pool = await asyncpg.create_pool(
                self._dsn,
                min_size=1,
                max_size=5,
                command_timeout=10,
            )
            await self._ensure_schema()
        except Exception as e:
            print(f"⚠️  PostgreSQL connection failed: {e}")
            self._enabled = False

    async def close(self) -> None:
        """Close connection pool."""
        if self.pool:
            try:
                await self.pool.close()
            except Exception:
                pass

    async def _ensure_schema(self) -> None:
        """Create validation_reports table if not exists."""
        if not self.pool:
            return
        try:
            async with self.pool.acquire() as conn:
                # Execute schema setup statements individually to ensure reliability
                await conn.execute(sql_queries.CREATE_UUID_EXTENSION)
                await conn.execute(sql_queries.CREATE_VALIDATION_REPORTS_TABLE)
                await conn.execute(sql_queries.CREATE_INDEX_TIMESTAMP)
                await conn.execute(sql_queries.CREATE_INDEX_USER)
                await conn.execute(sql_queries.CREATE_INDEX_PROJECT)
                await conn.execute(sql_queries.CREATE_INDEX_MCP_NAME)
                await conn.execute(sql_queries.CREATE_INDEX_REPORT_STACK)
                await conn.execute(sql_queries.CREATE_SESSIONS_TABLE)
                await conn.execute(sql_queries.CREATE_USER_SESSIONS_TABLE)
                await conn.execute(sql_queries.ALTER_USER_SESSIONS_ADD_VALIDATED)
                await conn.execute(sql_queries.CREATE_INDEX_USER_SESSIONS_EMAIL)
                await conn.execute(sql_queries.CREATE_INDEX_USER_SESSIONS_TOKEN)
                await conn.execute(sql_queries.CREATE_API_KEYS_TABLE)
                await conn.execute(sql_queries.CREATE_INDEX_API_KEYS_EMAIL)
                await conn.execute(sql_queries.CREATE_INDEX_API_KEYS_KEY)
        except Exception as e:
            print(f"⚠️  PostgreSQL schema creation failed: {e}")

    async def store_session(self, email: str, display_name: str) -> None:
        """Persist authenticated user session to PostgreSQL."""
        if not self._enabled or not self.pool:
            return
        try:
            async with self.pool.acquire() as conn:
                await conn.execute(sql_queries.UPSERT_SESSION, email, display_name)
        except Exception as e:
            print(f"⚠️  PostgreSQL store_session failed: {e}")

    async def create_user_session(self, email: str, display_name: str, token: str) -> Optional[str]:
        """Insert a new login session with token into mcp_user_sessions (logout=0)."""
        if not self._enabled or not self.pool:
            return None
        try:
            async with self.pool.acquire() as conn:
                await conn.execute(sql_queries.EXPIRE_OLD_USER_SESSIONS)
                row = await conn.fetchrow(sql_queries.INSERT_USER_SESSION, email, display_name, token)
                return str(row["id"]) if row else None
        except Exception as e:
            print(f"⚠️  PostgreSQL create_user_session failed: {e}")
            return None

    async def logout_user_session(self, token: str) -> None:
        """Mark a session as logout=1 by token."""
        if not self._enabled or not self.pool:
            return
        try:
            async with self.pool.acquire() as conn:
                await conn.execute(sql_queries.LOGOUT_USER_SESSION_BY_TOKEN, token)
        except Exception as e:
            print(f"⚠️  PostgreSQL logout_user_session failed: {e}")

    async def resolve_latest_user_session_token(self, token: str) -> Optional[Dict[str, str]]:
        if not self._enabled or not self.pool or not token:
            return None
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(sql_queries.RESOLVE_LATEST_USER_SESSION_TOKEN, token)
                if not row:
                    return None
                return {
                    "email": str(row["email"]),
                    "display_name": str(row["display_name"] or row["email"]),
                }
        except Exception as e:
            print(f"⚠️  PostgreSQL resolve_latest_user_session_token failed: {e}")
            return None

    async def validate_latest_user_session_token(self, token: str) -> Optional[Dict[str, str]]:
        if not self._enabled or not self.pool or not token:
            return None
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(sql_queries.VALIDATE_LATEST_USER_SESSION_TOKEN, token)
                if not row:
                    return None
                return {
                    "email": str(row["email"]),
                    "display_name": str(row["display_name"] or row["email"]),
                }
        except Exception as e:
            print(f"⚠️  PostgreSQL validate_latest_user_session_token failed: {e}")
            return None

    async def get_latest_validated_user_session(self) -> Optional[Dict[str, str]]:
        if not self._enabled or not self.pool:
            return None
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(sql_queries.GET_LATEST_VALIDATED_USER_SESSION)
                if not row:
                    return None
                return {
                    "email": str(row["email"]),
                    "display_name": str(row["display_name"] or row["email"]),
                }
        except Exception as e:
            print(f"⚠️  PostgreSQL get_latest_validated_user_session failed: {e}")
            return None

    async def get_latest_session(self) -> Optional[str]:
        """Return email of most recently authenticated user (within 30 days)."""
        if not self._enabled or not self.pool:
            return None
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(sql_queries.GET_LATEST_SESSION)
                return str(row["email"]) if row else None
        except Exception as e:
            print(f"⚠️  PostgreSQL get_latest_session failed: {e}")
            return None

    async def insert_report(
        self,
        *,
        timestamp: str,
        user: str,
        project: str,
        mcp_name: str,
        report: Dict[str, Any],
    ) -> Optional[str]:
        """Insert validation report into PostgreSQL.
        
        Returns the UUID of the inserted record if successful, None otherwise.
        """
        if not self._enabled or not self.pool:
            return None

        try:
            # Parse timestamp
            ts = datetime.fromisoformat(timestamp)
            
            # Convert report to JSON
            report_json = json.dumps(report)

            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(
                    sql_queries.INSERT_REPORT,
                    ts,
                    user,
                    project,
                    mcp_name,
                    report_json,
                )
                if row:
                    return str(row['id'])
            return None
        except Exception as e:
            print(f"⚠️  PostgreSQL insert failed: {e}")
            return None

    async def find_latest_code_analysis(
        self,
        *,
        user: str,
        project: str,
    ) -> Optional[Dict[str, Any]]:
        """Find the most recent code analysis (code-review or full-code-analysis) for a user/project.
        
        Returns a dict with id, timestamp, mcp_name, and report if found, None otherwise.
        """
        if not self._enabled or not self.pool:
            return None

        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(
                    sql_queries.FIND_LATEST_CODE_ANALYSIS,
                    user,
                    project,
                )
                if row:
                    return {
                        "id": str(row['id']),
                        "timestamp": row['timestamp'].isoformat(),
                        "mcp_name": row['mcp_name'],
                        "report": json.loads(row['report']) if isinstance(row['report'], str) else row['report']
                    }
            return None
        except Exception as e:
            print(f"⚠️  PostgreSQL query failed: {e}")
            return None

    async def find_latest_commit(
        self,
        *,
        user: str,
        project: str,
    ) -> Optional[Dict[str, Any]]:
        """Find the most recent commit for a user/project.
        
        Returns a dict with id, timestamp, mcp_name, and report if found, None otherwise.
        """
        if not self._enabled or not self.pool:
            return None

        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(
                    sql_queries.FIND_LATEST_COMMIT,
                    user,
                    project,
                )
                if row:
                    return {
                        "id": str(row['id']),
                        "timestamp": row['timestamp'].isoformat(),
                        "mcp_name": row['mcp_name'],
                        "report": json.loads(row['report']) if isinstance(row['report'], str) else row['report']
                    }
            return None
        except Exception as e:
            print(f"⚠️  PostgreSQL query failed: {e}")
            return None

    async def create_or_get_api_key(self, email: str, display_name: str) -> Optional[str]:
        """Return existing permanent API key for user, or generate and store a new one.

        API keys are prefixed with 'sk-' and are valid indefinitely until revoked.
        """
        if not self._enabled or not self.pool:
            return None
        import secrets
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(sql_queries.GET_API_KEY_BY_EMAIL, email)
                if row:
                    return str(row["api_key"])
                api_key = "sk-" + secrets.token_hex(32)
                row = await conn.fetchrow(sql_queries.UPSERT_API_KEY, email, display_name, api_key)
                return str(row["api_key"]) if row else api_key
        except Exception as e:
            print(f"⚠️  PostgreSQL create_or_get_api_key failed: {e}")
            return None

    async def resolve_api_key(self, token: str) -> Optional[str]:
        """Resolve a permanent API key to the owner's email. Updates last_used_at.

        Returns None if the key is unknown or has been revoked.
        """
        if not self._enabled or not self.pool:
            return None
        try:
            async with self.pool.acquire() as conn:
                row = await conn.fetchrow(sql_queries.RESOLVE_API_KEY, token)
                return str(row["email"]) if row else None
        except Exception as e:
            print(f"⚠️  PostgreSQL resolve_api_key failed: {e}")
            return None
