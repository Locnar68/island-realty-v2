#!/usr/bin/env python3
import sqlite3

conn = sqlite3.connect('island_realty.db')
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

print("=" * 70)
print("MANAGED PROPERTIES vs GMAIL EMAILS")
print("=" * 70)

# Get all managed property MLS numbers
cursor.execute("SELECT mls_number FROM properties")
managed_mls = set(row['mls_number'] for row in cursor.fetchall())
print(f"\n📊 Managed properties: {len(managed_mls)}")
print(f"   Sample MLS#: {list(managed_mls)[:10]}")

# Get all MLS numbers found in emails
cursor.execute("SELECT mls_numbers_found FROM processed_emails WHERE mls_numbers_found != ''")
email_mls_all = []
for row in cursor.fetchall():
    # Split comma-separated MLS numbers
    mls_list = row['mls_numbers_found'].split(',')
    email_mls_all.extend([m.strip() for m in mls_list if m.strip()])

email_mls_unique = set(email_mls_all)
print(f"\n📧 Unique properties in Gmail: {len(email_mls_unique)}")
print(f"   Sample MLS#: {list(email_mls_unique)[:10]}")

# Find overlap
overlap = managed_mls.intersection(email_mls_unique)
print(f"\n✅ OVERLAP (properties with EMAIL buttons): {len(overlap)}")
print(f"   MLS numbers: {list(overlap)}")

# Properties in database but NOT in emails
no_emails = managed_mls - email_mls_unique
print(f"\n❌ Managed properties WITHOUT emails: {len(no_emails)}")
if len(no_emails) <= 10:
    print(f"   All of them: {list(no_emails)}")
else:
    print(f"   Sample: {list(no_emails)[:10]}")

# Emails about properties NOT in database
not_managed = email_mls_unique - managed_mls
print(f"\n⚠️  Gmail emails about NON-managed properties: {len(not_managed)}")
print(f"   Sample: {list(not_managed)[:10]}")

print("\n" + "=" * 70)
print("CONCLUSION")
print("=" * 70)

if len(overlap) < 10:
    print("\n⚠️  WARNING: Very few matches!")
    print("   Your Gmail receives emails about properties outside your managed 250.")
    print(f"   Only {len(overlap)} of your 250 managed properties have email updates.")
else:
    print(f"\n✅ Good! {len(overlap)} properties have emails.")

print(f"\n💡 INSIGHT:")
print(f"   • Gmail tracks {len(email_mls_unique)} total properties")
print(f"   • Your database manages {len(managed_mls)} properties")
print(f"   • Only {len(overlap)} overlap = EMAIL buttons on {len(overlap)} cards")

# Show which properties HAVE emails
cursor.execute("""
    SELECT mls_number, address, status 
    FROM properties 
    WHERE original_email_id IS NOT NULL
""")
print(f"\n📧 Properties that SHOULD have EMAIL buttons:")
for row in cursor.fetchall():
    print(f"   {row['mls_number']}: {row['address']} ({row['status']})")

conn.close()
