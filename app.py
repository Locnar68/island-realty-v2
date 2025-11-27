"""
Island Advantage Realty - Web Dashboard (WORKING VERSION)
Simple Flask application without email forwarding features
"""

from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_cors import CORS
import sqlite3
from datetime import datetime
import os

app = Flask(__name__)
CORS(app)

# Database path
DB_PATH = 'island_realty.db'

def get_db():
    """Get database connection"""
    conn = sqlite3.connect(DB_PATH, timeout=30.0)
    conn.execute('PRAGMA journal_mode=WAL')
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/static/<path:path>')
def send_static(path):
    """Serve static files (logo, images, etc.)"""
    return send_from_directory('static', path)

@app.route('/')
def index():
    """Homepage with search and filters"""
    return render_template('index.html')

@app.route('/api/properties')
def get_properties():
    """API endpoint to get properties with filters and sorting"""
    try:
        conn = get_db()
        
        # Get filter parameters
        search = request.args.get('search', '').strip()
        status = request.args.get('status', '')
        min_price = request.args.get('min_price', '')
        max_price = request.args.get('max_price', '')
        sort_by = request.args.get('sort_by', 'updated')
        limit = int(request.args.get('limit', 50))
        offset = int(request.args.get('offset', 0))
        
        # Build query
        query = '''
            SELECT 
                mls_number,
                address,
                city,
                state,
                zip,
                status,
                list_price,
                sold_price,
                property_type,
                bedrooms,
                bathrooms,
                square_feet,
                lot_size,
                year_built,
                listing_date,
                close_date,
                days_on_market,
                public_remarks,
                mls_link,
                updated_at
            FROM properties
            WHERE 1=1
        '''
        params = []
        
        # Add filters
        if search:
            query += '''
                AND (
                    mls_number LIKE ? OR
                    address LIKE ? OR
                    city LIKE ?
                )
            '''
            search_param = f'%{search}%'
            params.extend([search_param, search_param, search_param])
        
        if status:
            query += ' AND status = ?'
            params.append(status)
        
        if min_price:
            query += ' AND list_price >= ?'
            params.append(float(min_price))
        
        if max_price:
            query += ' AND list_price <= ?'
            params.append(float(max_price))
        
        # Get total count
        count_query = f'SELECT COUNT(*) as total FROM ({query}) as subquery'
        total = conn.execute(count_query, params).fetchone()['total']
        
        # Add sorting
        if sort_by == 'price_high':
            query += ' ORDER BY list_price DESC NULLS LAST'
        elif sort_by == 'price_low':
            query += ' ORDER BY list_price ASC NULLS LAST'
        else:  # updated (default)
            query += ' ORDER BY updated_at DESC'
        
        # Add pagination
        query += ' LIMIT ? OFFSET ?'
        params.extend([limit, offset])
        
        # Execute query
        cursor = conn.execute(query, params)
        properties = [dict(row) for row in cursor.fetchall()]
        
        # Format data
        for prop in properties:
            if prop.get('list_price'):
                prop['list_price_formatted'] = f"${prop['list_price']:,.0f}"
            if prop.get('sold_price'):
                prop['sold_price_formatted'] = f"${prop['sold_price']:,.0f}"
            if prop.get('square_feet'):
                prop['square_feet_formatted'] = f"{prop['square_feet']:,} sqft"
            # Placeholders for frontend
            prop['original_email_id'] = None
            prop['has_attachment'] = 0
        
        conn.close()
        
        return jsonify({
            'properties': properties,
            'total': total,
            'limit': limit,
            'offset': offset
        })
        
    except Exception as e:
        print(f"Error in /api/properties: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/property/<mls_number>')
def property_details(mls_number):
    """Property details page"""
    try:
        conn = get_db()
        
        # Get property details
        property_query = '''
            SELECT * FROM properties WHERE mls_number = ?
        '''
        cursor = conn.execute(property_query, (mls_number,))
        property_data = cursor.fetchone()
        
        if not property_data:
            conn.close()
            return "Property not found", 404
        
        # Get status history
        history_query = '''
            SELECT 
                old_status,
                new_status,
                old_price,
                new_price,
                price_change,
                change_type,
                source,
                changed_at
            FROM status_history
            WHERE mls_number = ?
            ORDER BY changed_at DESC
        '''
        cursor = conn.execute(history_query, (mls_number,))
        history = [dict(row) for row in cursor.fetchall()]
        
        conn.close()
        
        return render_template('property_details.html', 
                             property=dict(property_data), 
                             history=history)
    except Exception as e:
        print(f"Error in property details: {e}")
        return f"Error: {e}", 500

@app.route('/api/stats')
def get_stats():
    """Get database statistics including last sync time"""
    try:
        conn = get_db()
        
        stats_query = '''
            SELECT 
                status,
                COUNT(*) as count,
                AVG(list_price) as avg_price,
                MIN(list_price) as min_price,
                MAX(list_price) as max_price
            FROM properties
            WHERE list_price IS NOT NULL
            GROUP BY status
        '''
        
        cursor = conn.execute(stats_query)
        stats = [dict(row) for row in cursor.fetchall()]
        
        # Get unique cities
        cities_query = '''
            SELECT DISTINCT city 
            FROM properties 
            WHERE city IS NOT NULL 
            ORDER BY city
        '''
        cursor = conn.execute(cities_query)
        cities = [row['city'] for row in cursor.fetchall()]
        
        # Get last email sync time (check if table exists)
        last_sync = None
        try:
            last_sync_query = '''
                SELECT MAX(received_date) as last_sync
                FROM processed_emails
            '''
            cursor = conn.execute(last_sync_query)
            last_sync_row = cursor.fetchone()
            last_sync = last_sync_row['last_sync'] if last_sync_row else None
        except:
            # Table doesn't exist yet
            pass
        
        conn.close()
        
        return jsonify({
            'stats': stats,
            'cities': cities,
            'last_sync': last_sync
        })
        
    except Exception as e:
        print(f"Error in /api/stats: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy'})


@app.route('/api/forward-email-by-address', methods=['POST'])
def forward_email_by_address():
    """Forward email by searching Gmail for matching address"""
    try:
        data = request.json
        address = data.get('address')
        agent_email = data.get('agent_email')
        
        if not address or not agent_email:
            return jsonify({'error': 'Address and agent email required'}), 400
        
        # Search Gmail for emails containing this address
        from google.oauth2.credentials import Credentials
        from googleapiclient.discovery import build
        
        creds = Credentials.from_authorized_user_file('gmail_token.json', config.GMAIL_SCOPES)
        gmail = build('gmail', 'v1', credentials=creds)
        
        # Search for emails with this address
        query = f'"{address}"'
        results = gmail.users().messages().list(userId='me', q=query, maxResults=5).execute()
        messages = results.get('messages', [])
        
        if not messages:
            return jsonify({'error': f'No emails found for {address}'}), 404
        
        # Get the most recent message
        msg_id = messages[0]['id']
        
        # Forward it using gmail_forwarder
        from gmail_forwarder import forward_email_to_agent
        success = forward_email_to_agent(msg_id, agent_email)
        
        if success:
            return jsonify({
                'success': True,
                'message': f'Email for {address} forwarded to {agent_email}'
            })
        else:
            return jsonify({'error': 'Failed to forward email'}), 500
            
    except Exception as e:
        print(f"Error in forward_email_by_address: {e}")
        return jsonify({'error': str(e)}), 500



@app.route('/api/last-sync')
def get_last_sync():
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT MAX(received_date) as last_sync 
            FROM processed_emails
        """)
        result = cursor.fetchone()
        return jsonify({
            'last_sync': result['last_sync'] if result and result['last_sync'] else None
        })
    except Exception as e:
        print(f"Error getting last sync: {e}")
        return jsonify({'last_sync': None})




@app.route('/api/agent-email')
def get_agent_email():
    """Get saved agent email"""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT email FROM agent_settings LIMIT 1")
    result = cursor.fetchone()
    return jsonify({
        'email': result['email'] if result else None
    })

@app.route('/api/agent-email', methods=['POST'])
def save_agent_email():
    """Save agent email"""
    data = request.get_json()
    email = data.get('email')
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM agent_settings")
    cursor.execute("INSERT INTO agent_settings (email) VALUES (?)", (email,))
    conn.commit()
    
    return jsonify({'success': True})


if __name__ == '__main__':
    print("Starting Island Advantage Realty Web Dashboard...")
    print(f"Database: {DB_PATH}")
    app.run(host='0.0.0.0', port=5000, debug=False)
