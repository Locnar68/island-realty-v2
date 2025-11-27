#!/usr/bin/env python3
"""
Import ALL MLS properties from CSV (not filtered by agent)
"""
import sqlite3
import csv
import sys
from datetime import datetime

DB_PATH = 'island_realty.db'

print("=" * 70)
print("UNIVERSAL MLS PROPERTY IMPORTER")
print("=" * 70)

if len(sys.argv) < 2:
    print("\nUsage: python3 import_all_properties.py <csv_file>")
    print("\nAvailable CSV files:")
    import os
    for f in os.listdir('.'):
        if f.endswith('.csv'):
            size = os.path.getsize(f) / 1024
            print(f"  {f} ({size:.1f} KB)")
    sys.exit(1)

csv_file = sys.argv[1]

print(f"\n📁 Reading: {csv_file}")

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Clear existing data
print("🗑️  Clearing old data...")
cursor.execute("DELETE FROM properties")
conn.commit()
print("✅ Cleared")

imported = 0
skipped = 0

with open(csv_file, 'r', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    
    print(f"\n📋 Columns in CSV: {reader.fieldnames[:10]}...\n")
    
    for row in reader:
        try:
            # Map CSV columns (adjust based on actual CSV structure)
            mls_number = row.get('MLS Number') or row.get('Listing Number') or row.get('ListingKey')
            
            if not mls_number:
                skipped += 1
                continue
            
            cursor.execute("""
                INSERT OR REPLACE INTO properties (
                    mls_number, address, city, state, zip,
                    list_price, bedrooms, bathrooms, square_feet,
                    property_type, status, agent_name, agent_email, agent_phone,
                    mls_link, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                mls_number,
                row.get('Address') or row.get('UnparsedAddress') or '',
                row.get('City') or '',
                row.get('State') or 'NY',
                row.get('Zip') or row.get('PostalCode') or '',
                row.get('ListPrice') or row.get('Price') or None,
                row.get('Bedrooms') or row.get('BedroomsTotal') or None,
                row.get('Bathrooms') or row.get('BathroomsTotalInteger') or None,
                row.get('SqFt') or row.get('LivingArea') or None,
                row.get('PropertyType') or 'Residential',
                row.get('Status') or row.get('StandardStatus') or 'Active',
                row.get('AgentName') or row.get('ListAgentFullName') or 'Unknown',
                row.get('AgentEmail') or row.get('ListAgentEmail') or '',
                row.get('AgentPhone') or row.get('ListAgentPhone') or '',
                f"https://portal.onehome.com/property/{mls_number}",
                datetime.now()
            ))
            
            imported += 1
            
            if imported % 100 == 0:
                print(f"  Imported {imported} properties...")
                conn.commit()
                
        except Exception as e:
            skipped += 1
            if skipped < 5:
                print(f"  ⚠️  Skipped row: {str(e)[:50]}")

conn.commit()
conn.close()

print("\n" + "=" * 70)
print("✅ IMPORT COMPLETE!")
print("=" * 70)
print(f"\nImported: {imported} properties")
print(f"Skipped: {skipped} rows")
