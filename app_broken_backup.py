"""
Island Advantage Realty - Web Dashboard v3
Flask application with email forwarding and agent settings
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
    conn = sqlite3.connect(DB_PATH)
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
            updated_at,
            original_email_id,
            has_attachment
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
        query += ' ORDER BY list_price DESC'
    elif sort_by == 'price_low':
        query += ' ORDER BY list_price ASC'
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
        if prop['list_price']:
            prop['list_price_formatted'] = f"${prop['list_price']:,.0f}"
        if prop['sold_price']:
            prop['sold_price_formatted'] = f"${prop['sold_price']:,.0f}"
        if prop['square_feet']:
            prop['square_feet_formatted'] = f"{prop['square_feet']:,} sqft"
    
    conn.close()
    
    return jsonify({
        'properties': properties,
        'total': total,
        'limit': limit,
        'offset': offset
    })

@app.route('/property/<mls_number>')
def property_details(mls_number):
    """Property details page"""
    conn = get_db()
    
    # Get property details
    property_query = '''
        SELECT * FROM properties WHERE mls_number = ?
    '''
    cursor = conn.execute(property_query, (mls_number,))
    property_data = cursor.fetchone()
    
    if not property_data:
        conn.close()
        return render_template('404.html'), 404
    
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

@app.route('/api/stats')
def get_stats():
    """Get database statistics including last sync time"""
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
    
    # Get last email sync time
    last_sync_query = '''
        SELECT MAX(received_date) as last_sync
        FROM processed_emails
    '''
    cursor = conn.execute(last_sync_query)
    last_sync_row = cursor.fetchone()
    last_sync = last_sync_row['last_sync'] if last_sync_row else None
    
    conn.close()
    
    return jsonify({
        'stats': stats,
        'cities': cities,
        'last_sync': last_sync
    })

@app.route('/api/agent-email', methods=['GET', 'POST'])
def agent_email():
    """Get or set agent email address"""
    conn = get_db()
    
    if request.method == 'POST':
        data = request.json
        email = data.get('email', '').strip()
        name = data.get('name', 'Agent')
        
        if not email:
            return jsonify({'error': 'Email required'}), 400
        
        # Check if settings exist
        cursor = conn.execute('SELECT id FROM agent_settings LIMIT 1')
        exists = cursor.fetchone()
        
        if exists:
            conn.execute('''
                UPDATE agent_settings 
                SET agent_email = ?, agent_name = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = 1
            ''', (email, name))
        else:
            conn.execute('''
                INSERT INTO agent_settings (id, agent_email, agent_name)
                VALUES (1, ?, ?)
            ''', (email, name))
        
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'email': email})
    
    else:  # GET
        cursor = conn.execute('SELECT agent_email, agent_name FROM agent_settings WHERE id = 1')
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return jsonify({
                'email': row['agent_email'],
                'name': row['agent_name']
            })
        else:
            return jsonify({'email': None, 'name': None})

@app.route('/api/forward-email/<mls_number>', methods=['POST'])
def forward_email(mls_number):
    """Forward original MLS email to agent"""
    try:
        conn = get_db()
        
        # Get property's original email ID
        cursor = conn.execute('''
            SELECT original_email_id, address
            FROM properties 
            WHERE mls_number = ?
        ''', (mls_number,))
        prop = cursor.fetchone()
        
        if not prop or not prop['original_email_id']:
            conn.close()
            return jsonify({'error': 'No email found for this property'}), 404
        
        # Get agent email
        cursor = conn.execute('SELECT agent_email FROM agent_settings WHERE id = 1')
        agent = cursor.fetchone()
        
        if not agent or not agent['agent_email']:
            conn.close()
            return jsonify({'error': 'Agent email not configured. Please set your email first.'}), 400
        
        conn.close()
        
        # Forward the email
        from gmail_forwarder import forward_email_to_agent
        success = forward_email_to_agent(prop['original_email_id'], agent['agent_email'])
        
        if success:
            return jsonify({
                'success': True, 
                'message': f'Email for {prop["address"]} forwarded to {agent["agent_email"]}'
            })
        else:
            return jsonify({'error': 'Failed to forward email'}), 500
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
