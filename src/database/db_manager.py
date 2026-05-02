"""
Database Manager - Handles all database operations.
Provides async interface for player data, violations, economy, and logs.
"""

import asyncio
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional
from pathlib import Path

import aiosqlite


class DatabaseManager:
    """
    Async database manager for the multi-agent system.
    
    Tables:
    - players: Player profiles and data
    - violations: Violation records
    - transactions: Economy transactions
    - incident_logs: Incident reports
    - support_tickets: Support case tracking
    """

    def __init__(self, db_path: str = "data/multi_agent.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = asyncio.Lock()

    async def initialize(self):
        """Initialize database with required tables."""
        async with aiosqlite.connect(self.db_path) as db:
            # Players table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS players (
                    id TEXT PRIMARY KEY,
                    player_name TEXT NOT NULL,
                    discord_id TEXT UNIQUE,
                    steam_id TEXT UNIQUE,
                    email TEXT,
                    age INTEGER,
                    experience TEXT,
                    referral TEXT,
                    status TEXT DEFAULT 'active',
                    reputation_score INTEGER DEFAULT 100,
                    violation_count INTEGER DEFAULT 0,
                    balance REAL DEFAULT 0.0,
                    created_at TEXT,
                    updated_at TEXT
                )
            """)

            # Violations table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS violations (
                    id TEXT PRIMARY KEY,
                    player_id TEXT NOT NULL,
                    violation_type TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    description TEXT,
                    evidence TEXT,
                    reported_by TEXT,
                    status TEXT DEFAULT 'active',
                    created_at TEXT,
                    resolved_at TEXT,
                    FOREIGN KEY (player_id) REFERENCES players(id)
                )
            """)

            # Transactions table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS transactions (
                    id TEXT PRIMARY KEY,
                    player_id TEXT NOT NULL,
                    amount REAL NOT NULL,
                    type TEXT NOT NULL,
                    description TEXT,
                    balance_after REAL,
                    timestamp TEXT,
                    FOREIGN KEY (player_id) REFERENCES players(id)
                )
            """)

            # Incident logs table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS incident_logs (
                    id TEXT PRIMARY KEY,
                    player_id TEXT,
                    incident_type TEXT NOT NULL,
                    severity TEXT,
                    description TEXT,
                    involved_players TEXT,
                    timestamp TEXT,
                    resolved BOOLEAN DEFAULT 0
                )
            """)

            # Support tickets table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS support_tickets (
                    id TEXT PRIMARY KEY,
                    player_id TEXT NOT NULL,
                    category TEXT,
                    subject TEXT,
                    description TEXT,
                    status TEXT DEFAULT 'open',
                    priority TEXT DEFAULT 'medium',
                    assigned_agent TEXT,
                    created_at TEXT,
                    updated_at TEXT,
                    resolved_at TEXT,
                    FOREIGN KEY (player_id) REFERENCES players(id)
                )
            """)

            # Content generation logs
            await db.execute("""
                CREATE TABLE IF NOT EXISTS content_logs (
                    id TEXT PRIMARY KEY,
                    content_type TEXT,
                    platform TEXT,
                    content_hash TEXT,
                    metadata TEXT,
                    generated_at TEXT
                )
            """)

            # Create indices
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_players_discord ON players(discord_id)
            """)
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_violations_player ON violations(player_id)
            """)
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_transactions_player ON transactions(player_id)
            """)
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_incidents_player ON incident_logs(player_id)
            """)
            await db.execute("""
                CREATE INDEX IF NOT EXISTS idx_tickets_status ON support_tickets(status)
            """)

            await db.commit()

    async def create_player(self, player_data: Dict[str, Any]) -> str:
        """Create a new player record."""
        import uuid
        player_id = str(uuid.uuid4())
        now = datetime.now().isoformat()

        async with self._lock:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute("""
                    INSERT INTO players (
                        id, player_name, discord_id, steam_id, email, age,
                        experience, referral, status, reputation_score,
                        violation_count, balance, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    player_id,
                    player_data.get("player_name"),
                    player_data.get("discord_id"),
                    player_data.get("steam_id"),
                    player_data.get("email"),
                    player_data.get("age"),
                    player_data.get("experience"),
                    player_data.get("referral"),
                    player_data.get("status", "active"),
                    player_data.get("reputation_score", 100),
                    player_data.get("violation_count", 0),
                    player_data.get("balance", 0.0),
                    player_data.get("created_at", now),
                    now,
                ))
                await db.commit()

        return player_id

    async def get_player(
        self,
        player_id: Optional[str] = None,
        player_name: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Get player by ID or name."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row

            if player_id:
                async with db.execute(
                    "SELECT * FROM players WHERE id = ?",
                    (player_id,)
                ) as cursor:
                    row = await cursor.fetchone()
            elif player_name:
                async with db.execute(
                    "SELECT * FROM players WHERE player_name = ?",
                    (player_name,)
                ) as cursor:
                    row = await cursor.fetchone()
            else:
                return None

            if row:
                return dict(row)
            return None

    async def get_violations(self, player_id: str) -> List[Dict[str, Any]]:
        """Get violation history for a player."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM violations WHERE player_id = ? ORDER BY created_at DESC",
                (player_id,)
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def create_violation(self, violation_data: Dict[str, Any]) -> str:
        """Create a new violation record."""
        import uuid
        violation_id = str(uuid.uuid4())

        async with self._lock:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute("""
                    INSERT INTO violations (
                        id, player_id, violation_type, severity, description,
                        evidence, reported_by, status, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    violation_id,
                    violation_data.get("player_id"),
                    violation_data.get("violation_type"),
                    violation_data.get("severity", "low"),
                    violation_data.get("description"),
                    json.dumps(violation_data.get("evidence", [])),
                    violation_data.get("reported_by", "system"),
                    violation_data.get("status", "active"),
                    violation_data.get("created_at", datetime.now().isoformat()),
                ))
                await db.commit()

        return violation_id

    async def get_incident_logs(
        self,
        player_id: Optional[str] = None,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        severity: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Query incident logs with filters."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row

            query = "SELECT * FROM incident_logs WHERE 1=1"
            params = []

            if player_id:
                query += " AND player_id = ?"
                params.append(player_id)
            if severity:
                query += " AND severity = ?"
                params.append(severity)
            if start_time:
                query += " AND timestamp >= ?"
                params.append(start_time)
            if end_time:
                query += " AND timestamp <= ?"
                params.append(end_time)

            query += " ORDER BY timestamp DESC"

            async with db.execute(query, params) as cursor:
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]

    async def increment_violation_count(self, player_id: str):
        """Increment player violation count."""
        async with self._lock:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute("""
                    UPDATE players 
                    SET violation_count = violation_count + 1, updated_at = ?
                    WHERE id = ?
                """, (datetime.now().isoformat(), player_id))
                await db.commit()

    async def update(
        self,
        table: str,
        data: Dict[str, Any],
        where: Dict[str, Any],
    ) -> int:
        """Update records in a table."""
        if not data or not where:
            return 0

        # Build update query
        set_clause = ", ".join([f"{k} = ?" for k in data.keys()])
        where_clause = " AND ".join([f"{k} = ?" for k in where.keys()])

        query = f"UPDATE {table} SET {set_clause}, updated_at = ? WHERE {where_clause}"
        params = list(data.values()) + [datetime.now().isoformat()] + list(where.values())

        async with self._lock:
            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute(query, params)
                await db.commit()
                return cursor.rowcount

    async def create_transaction(self, transaction: Dict[str, Any]) -> str:
        """Create an economy transaction."""
        import uuid
        transaction_id = str(uuid.uuid4())

        async with self._lock:
            async with aiosqlite.connect(self.db_path) as db:
                # Get current balance
                async with db.execute(
                    "SELECT balance FROM players WHERE id = ?",
                    (transaction.get("player_id"),)
                ) as cursor:
                    row = await cursor.fetchone()
                    current_balance = row[0] if row else 0.0

                new_balance = current_balance + transaction.get("amount", 0)

                # Create transaction record
                await db.execute("""
                    INSERT INTO transactions (
                        id, player_id, amount, type, description, balance_after, timestamp
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    transaction_id,
                    transaction.get("player_id"),
                    transaction.get("amount", 0),
                    transaction.get("type", "misc"),
                    transaction.get("description", ""),
                    new_balance,
                    transaction.get("timestamp", datetime.now().isoformat()),
                ))

                # Update player balance
                await db.execute("""
                    UPDATE players SET balance = ?, updated_at = ? WHERE id = ?
                """, (new_balance, datetime.now().isoformat(), transaction.get("player_id")))

                await db.commit()

        return transaction_id

    async def get_player_balance(self, player_id: str) -> float:
        """Get player's current balance."""
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute(
                "SELECT balance FROM players WHERE id = ?",
                (player_id,)
            ) as cursor:
                row = await cursor.fetchone()
                return row[0] if row else 0.0

    async def generate_activity_report(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generate player activity report."""
        async with aiosqlite.connect(self.db_path) as db:
            # New players
            async with db.execute(
                "SELECT COUNT(*) FROM players WHERE created_at >= ? AND created_at <= ?",
                (start_date or "1970-01-01", end_date or datetime.now().isoformat())
            ) as cursor:
                new_players = (await cursor.fetchone())[0]

            # Total violations
            async with db.execute(
                "SELECT COUNT(*) FROM violations WHERE created_at >= ? AND created_at <= ?",
                (start_date or "1970-01-01", end_date or datetime.now().isoformat())
            ) as cursor:
                violations = (await cursor.fetchone())[0]

            # Support tickets
            async with db.execute(
                "SELECT COUNT(*) FROM support_tickets WHERE created_at >= ? AND created_at <= ?",
                (start_date or "1970-01-01", end_date or datetime.now().isoformat())
            ) as cursor:
                tickets = (await cursor.fetchone())[0]

            return {
                "period": f"{start_date} to {end_date}",
                "new_players": new_players,
                "violations": violations,
                "support_tickets": tickets,
                "generated_at": datetime.now().isoformat(),
            }

    async def generate_violation_report(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generate violation analytics report."""
        async with aiosqlite.connect(self.db_path) as db:
            # Violations by type
            async with db.execute(
                """
                SELECT violation_type, COUNT(*) as count 
                FROM violations 
                WHERE created_at >= ? AND created_at <= ?
                GROUP BY violation_type
                """,
                (start_date or "1970-01-01", end_date or datetime.now().isoformat())
            ) as cursor:
                by_type = {row[0]: row[1] async for row in cursor}

            # Violations by severity
            async with db.execute(
                """
                SELECT severity, COUNT(*) as count 
                FROM violations 
                WHERE created_at >= ? AND created_at <= ?
                GROUP BY severity
                """,
                (start_date or "1970-01-01", end_date or datetime.now().isoformat())
            ) as cursor:
                by_severity = {row[0]: row[1] async for row in cursor}

            return {
                "period": f"{start_date} to {end_date}",
                "by_type": by_type,
                "by_severity": by_severity,
                "total": sum(by_type.values()),
                "generated_at": datetime.now().isoformat(),
            }

    async def generate_economy_report(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generate economy analytics report."""
        async with aiosqlite.connect(self.db_path) as db:
            # Total transactions
            async with db.execute(
                """
                SELECT COUNT(*), SUM(amount) 
                FROM transactions 
                WHERE timestamp >= ? AND timestamp <= ?
                """,
                (start_date or "1970-01-01", end_date or datetime.now().isoformat())
            ) as cursor:
                row = await cursor.fetchone()
                total_transactions, total_volume = row[0], row[1] or 0

            # Transactions by type
            async with db.execute(
                """
                SELECT type, COUNT(*), SUM(amount) 
                FROM transactions 
                WHERE timestamp >= ? AND timestamp <= ?
                GROUP BY type
                """,
                (start_date or "1970-01-01", end_date or datetime.now().isoformat())
            ) as cursor:
                by_type = {
                    row[0]: {"count": row[1], "volume": row[2]}
                    async for row in cursor
                }

            return {
                "period": f"{start_date} to {end_date}",
                "total_transactions": total_transactions,
                "total_volume": round(total_volume, 2),
                "by_type": by_type,
                "generated_at": datetime.now().isoformat(),
            }

    async def generate_general_report(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generate comprehensive general report."""
        async with aiosqlite.connect(self.db_path) as db:
            # Total players
            async with db.execute("SELECT COUNT(*) FROM players") as cursor:
                total_players = (await cursor.fetchone())[0]

            # Active players (with recent violations or transactions)
            async with db.execute(
                "SELECT COUNT(DISTINCT player_id) FROM violations WHERE created_at >= ?",
                (start_date or "1970-01-01",)
            ) as cursor:
                active_violations = (await cursor.fetchone())[0]

            # Total balance in economy
            async with db.execute("SELECT SUM(balance) FROM players") as cursor:
                total_balance = (await cursor.fetchone())[0] or 0

            return {
                "period": f"{start_date} to {end_date}",
                "total_players": total_players,
                "active_violations_period": active_violations,
                "total_economy_balance": round(total_balance, 2),
                "generated_at": datetime.now().isoformat(),
            }


# Fix missing import
import json
