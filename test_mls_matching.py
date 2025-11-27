#!/usr/bin/env python3
import sqlite3
import re

conn = sqlite3.connect('island_realty.db')
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

print("=== Testing MLS Number Matching ===\n")

# Get some MLS numbers from database
cursor.execute("SELECT mls_number FROM properties WHERE mls_number IS NOT NULL LIMIT 5")
db_mls_numbers = [row['mls_number'] for row in cursor.fetchall()]
print(f"Sample MLS numbers from database: {db_mls_numbers}")
print(f"Type: {type(db_mls_numbers[0]) if db_mls_numbers else 'N/A'}")
print()

# Get some MLS numbers from emails
cursor.execute("SELECT mls_numbers_found FROM processed_emails WHERE mls_numbers_found != '' LIMIT 5")
email_mls_numbers = [row['mls_numbers_found'] for row in cursor.fetchall()]
print(f"Sample MLS numbers from emails: {email_mls_numbers}")
print()

# Test regex pattern
test_strings = [
    "MLS# 810833",
    "MLS #810833",
    "810833",
    "L3520267",
    "Property 123456"
]

pattern = r'\b[A-Z]?\d{6,8}\b'
print("Testing regex pattern:", pattern)
for test in test_strings:
    matches = re.findall(pattern, test)
    print(f"  '{test}' -> {matches}")

print()

# Check if any emails have matching properties
cursor.execute("""
    SELECT pe.mls_numbers_found, p.mls_number 
    FROM processed_emails pe 
    JOIN properties p ON p.mls_number = pe.mls_numbers_found
    LIMIT 5
""")
matches = cursor.fetchall()
print(f"Direct matches found: {len(matches)}")
for match in matches:
    print(f"  Email MLS: '{match[0]}' -> Property MLS: '{match[1]}'")

conn.close()
