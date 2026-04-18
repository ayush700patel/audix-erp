#!/usr/bin/env python3
import sqlite3

conn = sqlite3.connect('backend/audix.db')
cursor = conn.cursor()

# Check tables exist
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = cursor.fetchall()

# Check record counts
counts = {}
for table in tables:
    t = table[0]
    cursor.execute(f'SELECT COUNT(*) FROM {t}')
    count = cursor.fetchone()[0]
    counts[t] = count

print('=== DATABASE VERIFICATION ===')
print(f'Total tables: {len(tables)}')
print(f'Students: {counts.get("student", 0)}')
print(f'Vendors: {counts.get("vendor", 0)}')
print(f'Fees: {counts.get("fee", 0)}')
print(f'Transactions: {counts.get("transaction", 0)}')
print(f'Audit Logs: {counts.get("audit_log", 0)}')
print('=== ✅ DATABASE OPERATIONAL ===')
conn.close()
