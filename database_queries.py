"""
Database Query Utilities
Test and verify database contents
"""

import sqlite3
from datetime import datetime

DB_PATH = 'island_realty.db'


def connect_db():
    """Connect to database"""
    return sqlite3.connect(DB_PATH)


def query_all_counts():
    """Show record counts for all tables"""
    conn = connect_db()
    cursor = conn.cursor()
    
    print("\n" + "=" * 70)
    print("📊 TABLE RECORD COUNTS")
    print("=" * 70)
    
    tables = [
        'properties',
        'status_history',
        'processed_emails',
        'agents',
        'attachments',
        'system_logs',
        'weekly_exports'
    ]
    
    for table in tables:
        cursor.execute(f'SELECT COUNT(*) FROM {table}')
        count = cursor.fetchone()[0]
        print(f"{table:.<30} {count:>5}")
    
    conn.close()


def query_property_status():
    """Show breakdown by property status"""
    conn = connect_db()
    cursor = conn.cursor()
    
    print("\n" + "=" * 70)
    print("📋 PROPERTIES BY STATUS")
    print("=" * 70)
    
    cursor.execute('''
        SELECT status, COUNT(*) as count
        FROM properties
        GROUP BY status
        ORDER BY count DESC
    ''')
    
    for status, count in cursor.fetchall():
        print(f"{status:.<30} {count:>5}")
    
    conn.close()


def query_recent_listings():
    """Show 10 most recent active listings"""
    conn = connect_db()
    cursor = conn.cursor()
    
    print("\n" + "=" * 70)
    print("🏠 RECENT ACTIVE LISTINGS")
    print("=" * 70)
    
    cursor.execute('''
        SELECT 
            mls_number,
            address,
            city,
            list_price,
            bedrooms,
            bathrooms,
            listing_date
        FROM properties
        WHERE status = 'Active'
        ORDER BY listing_date DESC
        LIMIT 10
    ''')
    
    print(f"\n{'MLS':<12} {'Address':<30} {'City':<15} {'Price':<12} {'BR':<4} {'BA':<4} {'Listed'}")
    print("─" * 100)
    
    for row in cursor.fetchall():
        mls, addr, city, price, br, ba, date = row
        price_str = f"${price:,.0f}" if price else "N/A"
        br_str = str(br) if br else "-"
        ba_str = str(ba) if ba else "-"
        print(f"{mls:<12} {addr[:28]:<30} {city[:13]:<15} {price_str:<12} {br_str:<4} {ba_str:<4} {date}")
    
    conn.close()


def query_price_ranges():
    """Show properties grouped by price ranges"""
    conn = connect_db()
    cursor = conn.cursor()
    
    print("\n" + "=" * 70)
    print("💰 ACTIVE LISTINGS BY PRICE RANGE")
    print("=" * 70)
    
    cursor.execute('''
        SELECT 
            CASE 
                WHEN list_price < 200000 THEN 'Under $200K'
                WHEN list_price < 400000 THEN '$200K - $400K'
                WHEN list_price < 600000 THEN '$400K - $600K'
                WHEN list_price < 800000 THEN '$600K - $800K'
                WHEN list_price < 1000000 THEN '$800K - $1M'
                ELSE 'Over $1M'
            END as price_range,
            COUNT(*) as count
        FROM properties
        WHERE status = 'Active' AND list_price IS NOT NULL
        GROUP BY price_range
        ORDER BY MIN(list_price)
    ''')
    
    for price_range, count in cursor.fetchall():
        bar = '█' * count
        print(f"{price_range:.<25} {count:>3}  {bar}")
    
    conn.close()


def query_property_by_mls(mls_number):
    """Show full details for a specific MLS number"""
    conn = connect_db()
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM properties WHERE mls_number = ?', (mls_number,))
    row = cursor.fetchone()
    
    if not row:
        print(f"\n❌ No property found with MLS# {mls_number}")
        conn.close()
        return
    
    # Get column names
    cursor.execute("PRAGMA table_info(properties)")
    columns = [col[1] for col in cursor.fetchall()]
    
    # Create dictionary
    property_data = dict(zip(columns, row))
    
    print("\n" + "=" * 70)
    print(f"🏠 PROPERTY DETAILS - MLS# {mls_number}")
    print("=" * 70)
    
    # Display in organized sections
    print("\n📍 Location:")
    print(f"  Address: {property_data['address']}")
    print(f"  City: {property_data['city']}, {property_data['state']} {property_data['zip']}")
    
    print("\n💰 Pricing:")
    print(f"  Current Price: ${property_data['list_price']:,.0f}" if property_data['list_price'] else "  Current Price: N/A")
    print(f"  Original Price: ${property_data['original_price']:,.0f}" if property_data['original_price'] else "  Original Price: N/A")
    if property_data['sold_price']:
        print(f"  Sold Price: ${property_data['sold_price']:,.0f}")
    
    print("\n🏡 Details:")
    print(f"  Type: {property_data['property_type']}")
    print(f"  Bedrooms: {property_data['bedrooms']}" if property_data['bedrooms'] else "  Bedrooms: N/A")
    print(f"  Bathrooms: {property_data['bathrooms']}" if property_data['bathrooms'] else "  Bathrooms: N/A")
    print(f"  Square Feet: {property_data['square_feet']:,}" if property_data['square_feet'] else "  Square Feet: N/A")
    print(f"  Year Built: {property_data['year_built']}" if property_data['year_built'] else "  Year Built: N/A")
    
    print("\n📊 Status:")
    print(f"  Current Status: {property_data['status']}")
    print(f"  Days on Market: {property_data['days_on_market']}" if property_data['days_on_market'] else "  Days on Market: N/A")
    print(f"  Listed: {property_data['listing_date']}" if property_data['listing_date'] else "  Listed: N/A")
    if property_data['close_date']:
        print(f"  Closed: {property_data['close_date']}")
    
    print("\n👤 Agent:")
    print(f"  {property_data['listing_agent_name']} (ID: {property_data['listing_agent_id']})")
    
    print("\n🔗 Link:")
    print(f"  {property_data['mls_link']}")
    
    # Show status history
    cursor.execute('''
        SELECT new_status, changed_at, source
        FROM status_history
        WHERE mls_number = ?
        ORDER BY changed_at
    ''', (mls_number,))
    
    history = cursor.fetchall()
    if history:
        print("\n📅 Status History:")
        for status, date, source in history:
            print(f"  {date} - {status} ({source})")
    
    conn.close()


def query_duplicate_mls():
    """Find any duplicate MLS numbers"""
    conn = connect_db()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT mls_number, COUNT(*) as count
        FROM properties
        GROUP BY mls_number
        HAVING COUNT(*) > 1
    ''')
    
    duplicates = cursor.fetchall()
    
    if duplicates:
        print("\n⚠️  DUPLICATE MLS NUMBERS FOUND:")
        for mls, count in duplicates:
            print(f"  {mls}: {count} records")
    else:
        print("\n✅ No duplicate MLS numbers found")
    
    conn.close()


def query_missing_data():
    """Find properties with missing critical data"""
    conn = connect_db()
    cursor = conn.cursor()
    
    print("\n" + "=" * 70)
    print("⚠️  DATA QUALITY CHECK")
    print("=" * 70)
    
    checks = [
        ('Missing List Price', 'list_price IS NULL'),
        ('Missing Address', 'address IS NULL OR address = ""'),
        ('Missing City', 'city IS NULL OR city = ""'),
        ('Missing Property Type', 'property_type IS NULL'),
        ('Missing Bedrooms', 'bedrooms IS NULL'),
        ('Missing Square Feet', 'square_feet IS NULL'),
        ('Missing Listing Date', 'listing_date IS NULL'),
    ]
    
    for check_name, condition in checks:
        cursor.execute(f'SELECT COUNT(*) FROM properties WHERE {condition}')
        count = cursor.fetchone()[0]
        
        if count > 0:
            print(f"{check_name:.<40} {count:>5} ⚠️")
        else:
            print(f"{check_name:.<40} {count:>5} ✅")
    
    conn.close()


def interactive_menu():
    """Interactive query menu"""
    while True:
        print("\n" + "=" * 70)
        print("🏠 ISLAND ADVANTAGE REALTY - DATABASE QUERIES")
        print("=" * 70)
        print("\n1. Show all table counts")
        print("2. Show properties by status")
        print("3. Show recent active listings")
        print("4. Show price range distribution")
        print("5. Search property by MLS#")
        print("6. Check for duplicates")
        print("7. Data quality check")
        print("8. Exit")
        
        choice = input("\nSelect option (1-8): ").strip()
        
        if choice == '1':
            query_all_counts()
        elif choice == '2':
            query_property_status()
        elif choice == '3':
            query_recent_listings()
        elif choice == '4':
            query_price_ranges()
        elif choice == '5':
            mls = input("Enter MLS number: ").strip()
            query_property_by_mls(mls)
        elif choice == '6':
            query_duplicate_mls()
        elif choice == '7':
            query_missing_data()
        elif choice == '8':
            print("\n👋 Goodbye!\n")
            break
        else:
            print("❌ Invalid option")
        
        input("\nPress Enter to continue...")


if __name__ == '__main__':
    try:
        interactive_menu()
    except KeyboardInterrupt:
        print("\n\n👋 Goodbye!\n")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
