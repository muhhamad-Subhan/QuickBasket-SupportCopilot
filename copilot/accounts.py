"""Persistent customer accounts created by the local QuickBasket sign-up form."""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path


class CustomerAccounts:
    """Save sign-ups in the configured SQLite database and load them on startup."""

    def __init__(self, db_path: str | Path = 'db/quickbasket.db') -> None:
        self.db_path = str(db_path)
        if self.db_path != ':memory:':
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as db:
            db.execute('''CREATE TABLE IF NOT EXISTS customer_accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                phone TEXT NOT NULL UNIQUE,
                area TEXT NOT NULL
            )''')

    @staticmethod
    def normalize_phone(phone: str) -> str:
        return re.sub(r'\D', '', phone)

    def create(self, name: str, phone: str, area: str) -> dict:
        """Create an account with a new customer ID, or return a clear error."""
        name, area = name.strip(), area.strip()
        digits = self.normalize_phone(phone)
        if not 2 <= len(name) <= 80:
            return {'ok': False, 'status': 422, 'error': 'Enter a name between 2 and 80 characters.'}
        if not 10 <= len(digits) <= 15:
            return {'ok': False, 'status': 422, 'error': 'Enter a valid phone number.'}
        if not 2 <= len(area) <= 100:
            return {'ok': False, 'status': 422, 'error': 'Enter an area between 2 and 100 characters.'}
        try:
            with sqlite3.connect(self.db_path) as db:
                cursor = db.execute(
                    'INSERT INTO customer_accounts(customer_id, name, phone, area) '
                    "VALUES ((SELECT 'C-' || printf('%03d', 125 + COALESCE(MAX(id), 0) + 1) FROM customer_accounts), ?, ?, ?)",
                    (name, digits, area),
                )
                row = db.execute('SELECT customer_id, name, phone, area FROM customer_accounts WHERE id = ?',
                                 (cursor.lastrowid,)).fetchone()
        except sqlite3.IntegrityError:
            return {'ok': False, 'status': 409, 'error': 'An account already uses that phone number.'}
        return {'ok': True, 'customer': {
            'customer_id': row[0], 'name': row[1], 'phone': row[2], 'area': row[3], 'order_ids': []
        }}

    def load(self) -> dict[str, dict]:
        """Load saved accounts in the shape expected by the customer assistant."""
        with sqlite3.connect(self.db_path) as db:
            rows = db.execute('SELECT customer_id, name, phone, area FROM customer_accounts ORDER BY id').fetchall()
        return {row[0]: {'customer_id': row[0], 'name': row[1], 'phone': row[2],
                         'area': row[3], 'order_ids': []} for row in rows}
