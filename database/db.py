# database/db.py

import sqlite3
import os

def get_connection():
    db_path = os.path.abspath(os.path.join(
        os.path.dirname(__file__), "../sqlite/bmcdatabase.db"))
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 3000")
    return conn
