"""
Island Advantage Realty - Initial Database Import (CUSTOMIZED)
Imports Todd Yovino's listings from CSV exports into SQLite database
CUSTOMIZED FOR YOUR ACTUAL CSV FORMAT
"""

import sqlite3
import csv
import sys
import os
from datetime import datetime
from pathlib import Path

# Database file path
DB_PATH = 'island_realty.db'

# CSV file paths
CSV_FILES = {
    'Active': 'todd_listings_active.csv',
    'Pending': 'todd_listings_pending.csv',
    'Closed': 'todd_listings_closed.csv'
}

# Todd Yovino's info
TODD_AGENT_ID = '9048648'
TODD_AGENT_NAME = 'Todd Yovino'


def init_database():
    """Create the database and initialize schema"""
    print("\n📊 Initializing database schema...")
    
    # Read schema file
    schema_file = Path(__file__).parent / 'database_schema.sql'
    if not schema_file.exists():
        print(f"❌ Error: {schema_file} not found!")
        sys.exit(1)
    
    with open(schema_file, 'r', encoding='utf-8') as f:
        schema_sql = f.read()
    
    # Create database and execute schema
    conn = sqlite3.connect(DB_PATH)
    
    try:
        # Use executescript to run the entire SQL file at once
        conn.executescript(schema_sql)
        print("✅ Database schema initialized")
    except sqlite3.Error as e:
        print(f"❌ Error creating database schema: {e}")
        sys.exit(1)
    
    return conn


def generate_mls_link(mls_number):
    """Generate OneHome link for manual viewing"""
    base_url = "https://portal.onehome.com/property"
    return f"{base_url}/{mls_number}"


def clean_price(price_str):
    """Clean price string: $123,456.78 -> 123456.78"""
    if not price_str or str(price_str).strip() == '':
        return None
    
    cleaned = str(price_str).replace('$', '').replace(',', '').replace(' ', '').strip()
    
    try:
        return float(cleaned) if cleaned else None
    except ValueError:
        return None


def clean_integer(value):
    """Clean integer values"""
    if not value or str(value).strip() == '':
        return None
    
    try:
        return int(float(str(value).replace(',', '')))
    except ValueError:
        return None


def build_address(row):
    """Build full address from street components"""
    parts = []
    
    # Street number
    if row.get('StreetNumber'):
        parts.append(row['StreetNumber'].strip())
    
    # Street direction prefix (N, S, E, W)
    if row.get('StreetDirPrefix'):
        parts.append(row['StreetDirPrefix'].strip())
    
    # Street name
    if row.get('StreetName'):
        parts.append(row['StreetName'].strip())
    
    # Street suffix (Street, Avenue, Road, etc.)
    if row.get('StreetSuffix'):
        parts.append(row['StreetSuffix'].strip())
    
    # Street direction suffix
    if row.get('StreetDirSuffix'):
        parts.append(row['StreetDirSuffix'].strip())
    
    return ' '.join(parts) if parts else None


def map_csv_columns(row):
    """
    Map CSV columns to database columns
    CUSTOMIZED FOR YOUR ACTUAL CSV FORMAT
    """
    
    # Build complete address from parts
    address = build_address(row)
    
    # Get city (prefer PostalCity over City)
    city = row.get('PostalCity') or row.get('City')
    
    # Map columns to database fields
    return {
        'mls_number': row.get('ListingId', '').strip(),
        'address': address,
        'city': city.strip() if city else None,
        'state': 'NY',  # Default to NY
        'zip': None,  # Not in CSV
        'list_price': clean_price(row.get('ListPrice')),
        'original_price': clean_price(row.get('ListPrice')),  # Use current as original for now
        'sold_price': clean_price(row.get('ClosePrice')),
        'property_type': row.get('PropertyType', '').strip() or None,
        'bedrooms': clean_integer(row.get('BedroomsTotal')),
        'bathrooms': clean_price(row.get('BathroomsTotalInteger')),  # Using clean_price for decimal
        'half_baths': None,  # Not in CSV
        'square_feet': clean_integer(row.get('LivingArea')),
        'lot_size': row.get('LotSizeAcres', '').strip() + ' acres' if row.get('LotSizeAcres') else None,
        'year_built': clean_integer(row.get('YearBuilt')),
        'garage_spaces': None,  # Not in CSV
        'listing_date': None,  # Not in CSV
        'close_date': None,  # Not in CSV (would need date field)
        'days_on_market': None,  # Not in CSV
        'public_remarks': None,  # Not in CSV
        'private_remarks': None,  # Not in CSV
        'financing_type': None,  # Not in CSV
        'tax_amount': None,  # Not in CSV
        'listing_office': row.get('ListOfficeName', '').strip() or None,
    }


def import_csv_file(conn, csv_file, status):
    """Import a single CSV file into the database"""
    
    if not os.path.exists(csv_file):
        print(f"⚠️  File not found: {csv_file} - Skipping")
        return 0
    
    print(f"\n📁 Importing {csv_file}...")
    print(f"   Status: {status}")
    
    cursor = conn.cursor()
    imported = 0
    errors = 0
    skipped = 0
    
    try:
        with open(csv_file, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            
            for row_num, row in enumerate(reader, start=2):
                try:
                    # Map CSV columns to database fields
                    data = map_csv_columns(row)
                    
                    # Validate required fields
                    if not data['mls_number']:
                        print(f"   ⚠️  Row {row_num}: Missing MLS number - skipping")
                        skipped += 1
                        continue
                    
                    if not data['address']:
                        print(f"   ⚠️  Row {row_num}: Missing address - skipping")
                        skipped += 1
                        continue
                    
                    # Map status (CSV uses "Sold", we use "Closed")
                    db_status = 'Closed' if status == 'Closed' else status
                    
                    # Generate MLS link
                    mls_link = generate_mls_link(data['mls_number'])
                    
                    # Insert or update property
                    cursor.execute('''
                        INSERT OR REPLACE INTO properties (
                            mls_number, address, city, state, zip, status,
                            list_price, original_price, sold_price,
                            property_type, bedrooms, bathrooms, half_baths,
                            square_feet, lot_size, year_built, garage_spaces,
                            listing_date, close_date, days_on_market,
                            public_remarks, private_remarks, financing_type,
                            tax_amount, listing_office,
                            mls_link, listing_agent_name, listing_agent_id,
                            data_source, updated_at
                        ) VALUES (
                            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
                        )
                    ''', (
                        data['mls_number'], data['address'], data['city'], 
                        data['state'], data['zip'], db_status,
                        data['list_price'], data['original_price'], data['sold_price'],
                        data['property_type'], data['bedrooms'], data['bathrooms'], 
                        data['half_baths'], data['square_feet'], data['lot_size'], 
                        data['year_built'], data['garage_spaces'],
                        data['listing_date'], data['close_date'], data['days_on_market'],
                        data['public_remarks'], data['private_remarks'], 
                        data['financing_type'], data['tax_amount'], data['listing_office'],
                        mls_link, TODD_AGENT_NAME, TODD_AGENT_ID,
                        'manual_import', datetime.now()
                    ))
                    
                    # Add to status history
                    cursor.execute('''
                        INSERT INTO status_history (
                            mls_number, new_status, source, changed_at
                        ) VALUES (?, ?, ?, ?)
                    ''', (
                        data['mls_number'], db_status, 'manual_import', datetime.now()
                    ))
                    
                    imported += 1
                    
                    # Progress indicator
                    if imported % 25 == 0:
                        print(f"   ... {imported} records imported")
                    
                except Exception as e:
                    errors += 1
                    if errors <= 5:  # Show first 5 errors
                        print(f"   ❌ Row {row_num} error: {e}")
        
        conn.commit()
        print(f"✅ Successfully imported {imported} {status} listings")
        if skipped > 0:
            print(f"⚠️  {skipped} rows skipped (missing data)")
        if errors > 0:
            print(f"⚠️  {errors} rows had errors")
        
        return imported
        
    except Exception as e:
        print(f"❌ Fatal error importing {csv_file}: {e}")
        return 0


def add_todd_to_agents(conn):
    """Add Todd Yovino to agents table"""
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR IGNORE INTO agents (agent_id, name, is_active)
        VALUES (?, ?, 1)
    ''', (TODD_AGENT_ID, TODD_AGENT_NAME))
    conn.commit()


def show_statistics(conn):
    """Display import statistics"""
    cursor = conn.cursor()
    
    print("\n" + "=" * 70)
    print("📊 DATABASE STATISTICS")
    print("=" * 70)
    
    # Count by status
    cursor.execute('''
        SELECT 
            status,
            COUNT(*) as count,
            ROUND(AVG(list_price), 2) as avg_price,
            MIN(list_price) as min_price,
            MAX(list_price) as max_price
        FROM properties
        GROUP BY status
        ORDER BY 
            CASE status 
                WHEN 'Active' THEN 1 
                WHEN 'Pending' THEN 2 
                WHEN 'Closed' THEN 3 
                ELSE 4 
            END
    ''')
    
    results = cursor.fetchall()
    
    total = 0
    for row in results:
        status, count, avg_price, min_price, max_price = row
        total += count
        
        print(f"\n{status}:")
        print(f"  Count: {count}")
        if avg_price:
            print(f"  Avg Price: ${avg_price:,.0f}")
            print(f"  Range: ${min_price:,.0f} - ${max_price:,.0f}")
    
    print(f"\n{'─' * 70}")
    print(f"TOTAL PROPERTIES: {total}")
    print(f"CSV had: 250 (119 active + 32 pending + 99 sold)")
    
    if total == 250:
        print("✅ Perfect match!")
    else:
        print(f"⚠️  Difference: {total - 250}")
    
    # Property type breakdown
    cursor.execute('''
        SELECT property_type, COUNT(*) as count
        FROM properties
        WHERE property_type IS NOT NULL
        GROUP BY property_type
        ORDER BY count DESC
    ''')
    
    print(f"\nProperty Types:")
    for prop_type, count in cursor.fetchall():
        print(f"  {prop_type:.<30} {count:>5}")
    
    # City breakdown
    cursor.execute('''
        SELECT city, COUNT(*) as count
        FROM properties
        WHERE city IS NOT NULL
        GROUP BY city
        ORDER BY count DESC
        LIMIT 10
    ''')
    
    print(f"\nTop 10 Cities:")
    for city, count in cursor.fetchall():
        print(f"  {city[:30]:.<30} {count:>5}")
    
    print("\n" + "=" * 70)


def main():
    """Main import process"""
    print("\n" + "=" * 70)
    print("🏠 ISLAND ADVANTAGE REALTY - DATABASE IMPORT")
    print("=" * 70)
    print(f"\nAgent: {TODD_AGENT_NAME} (ID: {TODD_AGENT_ID})")
    print(f"Database: {DB_PATH}")
    print(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Initialize database
    conn = init_database()
    
    # Add Todd to agents table
    add_todd_to_agents(conn)
    
    # Import CSV files
    total_imported = 0
    
    for status, csv_file in CSV_FILES.items():
        count = import_csv_file(conn, csv_file, status)
        total_imported += count
    
    # Show statistics
    show_statistics(conn)
    
    # Close connection
    conn.close()
    
    print("\n🎉 Import complete!")
    print("\nNext steps:")
    print("1. Verify data: python database_queries.py")
    print("2. View sample properties in database")
    print("3. Setup Gmail API and email poller")
    print()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Import interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
