#!/usr/bin/env python3
"""
INTELLIGENT EMAIL POLLER
- Uses Claude AI to analyze emails
- Dynamic polling: 5 min (9am-6pm ET) / 2 hours (off-peak)
- Timezone-aware scheduling
"""

import sqlite3
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
import json, base64, anthropic, re, time
from datetime import datetime, time as dt_time
from difflib import SequenceMatcher
import pytz
import config

# Eastern Timezone
ET = pytz.timezone('America/New_York')

# Work hours (9 AM - 6 PM Eastern)
WORK_START = dt_time(9, 0)   # 9:00 AM
WORK_END = dt_time(18, 0)     # 6:00 PM
POLL_INTERVAL_WORK = 300      # 5 minutes (in seconds)
POLL_INTERVAL_OFFPEAK = 7200  # 2 hours (in seconds)

def get_current_time_et():
    """Get current time in Eastern timezone"""
    return datetime.now(ET)

def is_work_hours():
    """Check if current time is during work hours (9am-6pm ET)"""
    current = get_current_time_et()
    current_time = current.time()
    # Monday = 0, Sunday = 6
    is_weekday = current.weekday() < 5  # Monday-Friday
    is_business_hours = WORK_START <= current_time <= WORK_END
    return is_weekday and is_business_hours

def get_next_poll_interval():
    """Get next polling interval based on current time"""
    if is_work_hours():
        return POLL_INTERVAL_WORK
    else:
        return POLL_INTERVAL_OFFPEAK

# ============================================================================
# HELPER FUNCTIONS (same as intelligent processor)
# ============================================================================

def normalize_address(address):
    """Normalize address for fuzzy matching"""
    if not address:
        return ""
    normalized = address.lower()
    normalized = re.sub(r'[,.]', '', normalized)
    normalized = re.sub(r'\s+', ' ', normalized)
    normalized = normalized.replace(' street', ' st')
    normalized = normalized.replace(' avenue', ' ave')
    normalized = normalized.replace(' road', ' rd')
    normalized = normalized.replace(' drive', ' dr')
    normalized = normalized.replace(' lane', ' ln')
    normalized = normalized.replace(' court', ' ct')
    return normalized.strip()

def fuzzy_match_score(str1, str2):
    """Calculate similarity between two strings"""
    return SequenceMatcher(None, str1, str2).ratio()

def extract_email_body(msg):
    """Extract email body from Gmail message"""
    try:
        if 'parts' in msg['payload']:
            for part in msg['payload']['parts']:
                if part['mimeType'] == 'text/plain' and 'data' in part.get('body', {}):
                    return base64.urlsafe_b64decode(part['body']['data']).decode('utf-8', 'ignore')
        if 'body' in msg['payload'] and 'data' in msg['payload']['body']:
            return base64.urlsafe_b64decode(msg['payload']['body']['data']).decode('utf-8', 'ignore')
    except:
        pass
    return ""

def check_attachments(msg):
    """Check if message has attachments"""
    if 'parts' in msg['payload']:
        for part in msg['payload']['parts']:
            if part.get('filename'):
                return True
    return False

def analyze_email_with_claude(claude_client, email_data):
    """Use Claude to extract property information from email"""
    
    prompt = f"""You are a real estate email analyzer. Extract property information from this email.

Subject: "{email_data['subject']}"
From: {email_data['sender']}
Date: {email_data['date']}
Body: {email_data['body'][:2000]}

Extract the following information:

1. Property identification:
   - Full street address (number and street name)
   - City
   - State
   - ZIP code (if mentioned)
   - MLS number (if mentioned - look for patterns like MLS#, Listing#, or 6-8 digit numbers)

2. Email content:
   - What is this email about? (price_change, showing_request, document_request, status_update, inquiry, other)
   - Brief summary (1-2 sentences)
   - Key notes or instructions
   - Urgency level (low/medium/high)

3. Match confidence:
   - How confident are you that you identified a specific property? (high/medium/low/none)

Respond ONLY with valid JSON (no markdown, no code blocks):
{{
  "property": {{
    "address": "195 Clayton Street",
    "city": "Central Islip",
    "state": "NY",
    "zip": null,
    "mls_number": null
  }},
  "email_analysis": {{
    "type": "document_request",
    "summary": "Agent requesting FOIL documents",
    "notes": "FOIL request. Documents needed for this property.",
    "urgency": "medium"
  }},
  "confidence": "high"
}}

If no property can be identified, set confidence to "none" and property fields to null.
"""
    
    try:
        response = claude_client.messages.create(
            model=config.CLAUDE_MODEL,
            max_tokens=1000,
            messages=[{"role": "user", "content": prompt}]
        )
        
        text = response.content[0].text.strip()
        if text.startswith('```'):
            text = text.split('\n', 1)[1]
        if text.endswith('```'):
            text = text.rsplit('\n', 1)[0]
        text = text.strip()
        
        extracted = json.loads(text)
        return extracted
    except Exception as e:
        print(f"    ⚠️  Claude analysis error: {str(e)[:100]}")
        return {
            "property": {"address": None, "city": None, "state": None, "zip": None, "mls_number": None},
            "email_analysis": {"type": "other", "summary": "Could not analyze", "notes": "", "urgency": "low"},
            "confidence": "none"
        }

def match_property(cursor, extracted_data):
    """Match extracted data to database property"""
    
    # Strategy 1: Exact MLS match
    if extracted_data['property'].get('mls_number'):
        cursor.execute("SELECT mls_number, address FROM properties WHERE mls_number = ?", 
                      (extracted_data['property']['mls_number'],))
        result = cursor.fetchone()
        if result:
            return {'mls_number': result['mls_number'], 'match_type': 'exact_mls', 'confidence': 1.0}
    
    # Strategy 2: Exact address match
    address = extracted_data['property'].get('address')
    if address:
        cursor.execute("SELECT mls_number, address FROM properties WHERE address = ?", (address,))
        result = cursor.fetchone()
        if result:
            return {'mls_number': result['mls_number'], 'match_type': 'exact_address', 'confidence': 0.95}
        
        # Strategy 3: Fuzzy address match
        normalized_search = normalize_address(address)
        cursor.execute("SELECT mls_number, address FROM properties")
        all_properties = cursor.fetchall()
        
        best_match = None
        best_score = 0.0
        
        for prop in all_properties:
            normalized_db = normalize_address(prop['address'])
            score = fuzzy_match_score(normalized_search, normalized_db)
            
            if score > best_score and score > 0.85:
                best_score = score
                best_match = prop
        
        if best_match:
            return {'mls_number': best_match['mls_number'], 'match_type': 'fuzzy_address', 'confidence': best_score}
    
    return {'mls_number': None, 'match_type': 'no_match', 'confidence': 0.0}

def update_property(conn, cursor, mls_number, email_data, extracted_data):
    """Update existing property with email information"""
    
    email_note = f"[{email_data['date']}] {extracted_data['email_analysis']['notes']}"
    
    cursor.execute("""
        UPDATE properties SET
            public_remarks = CASE 
                WHEN public_remarks IS NULL OR public_remarks = '' THEN ?
                ELSE public_remarks || '

' || ?
            END,
            original_email_id = COALESCE(original_email_id, ?),
            has_attachment = CASE WHEN ? = 1 THEN 1 ELSE has_attachment END,
            last_email_date = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE mls_number = ?
    """, (email_note, email_note, email_data['id'], 
          1 if email_data['has_attachments'] else 0,
          email_data['date'], mls_number))
    
    conn.commit()

def create_property(conn, cursor, email_data, extracted_data):
    """Create new property from email information"""
    
    email_mls = f"EMAIL_{email_data['id'][:8]}"
    
    cursor.execute("""
        INSERT INTO properties (
            mls_number,
            address,
            city,
            state,
            zip,
            status,
            public_remarks,
            original_email_id,
            has_attachment,
            last_email_date,
            property_type,
            mls_link,
            created_at,
            updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
    """, (
        email_mls,
        extracted_data['property'].get('address', 'Unknown Address'),
        extracted_data['property'].get('city', ''),
        extracted_data['property'].get('state', 'NY'),
        extracted_data['property'].get('zip', ''),
        'Email-Only',
        extracted_data['email_analysis']['notes'],
        email_data['id'],
        1 if email_data['has_attachments'] else 0,
        email_data['date'],
        'Email-Sourced',
        '',
    ))
    
    conn.commit()
    return email_mls

def record_processed_email(conn, cursor, email_data, extracted_data, match_result):
    """Track which emails have been processed"""
    
    cursor.execute("""
        INSERT OR REPLACE INTO processed_emails (
            email_id,
            subject,
            received_date,
            mls_numbers_found,
            claude_response
        ) VALUES (?, ?, ?, ?, ?)
    """, (
        email_data['id'],
        email_data['subject'],
        email_data['date'],
        match_result['mls_number'] or 'NO_MATCH',
        json.dumps({
            'extracted': extracted_data,
            'match': match_result
        })[:500]
    ))
    
    conn.commit()

# ============================================================================
# POLLING LOOP
# ============================================================================

def process_new_emails():
    """Process new emails using intelligent Claude analysis"""
    
    current_time = get_current_time_et()
    work_hours = "WORK HOURS" if is_work_hours() else "OFF-PEAK"
    
    print(f"\n{'='*80}")
    print(f"🔄 POLLING AT: {current_time.strftime('%Y-%m-%d %I:%M %p %Z')} [{work_hours}]")
    print(f"{'='*80}")
    
    # Connect to database
    conn = sqlite3.connect(config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Connect to Gmail
    creds = Credentials.from_authorized_user_file(config.GMAIL_TOKEN_FILE, config.GMAIL_SCOPES)
    gmail = build('gmail', 'v1', credentials=creds)
    
    # Initialize Claude
    claude = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
    
    # Get recent emails (last 50)
    try:
        result = gmail.users().messages().list(
            userId='me',
            maxResults=50
        ).execute()
        
        emails = result.get('messages', [])
        
        if not emails:
            print("📭 No new emails")
            conn.close()
            return 0
        
        # Check which are new
        cursor.execute('SELECT email_id FROM processed_emails')
        processed_ids = set(row['email_id'] for row in cursor.fetchall())
        new_emails = [e for e in emails if e['id'] not in processed_ids]
        
        if not new_emails:
            print(f"✅ All {len(emails)} recent emails already processed")
            conn.close()
            return 0
        
        print(f"📧 Found {len(new_emails)} NEW emails to process")
        
        updated_count = 0
        created_count = 0
        
        for idx, email in enumerate(new_emails, 1):
            try:
                msg = gmail.users().messages().get(userId='me', id=email['id'], format='full').execute()
                
                headers = msg['payload']['headers']
                subject = next((h['value'] for h in headers if h['name'] == 'Subject'), '')
                sender = next((h['value'] for h in headers if h['name'] == 'From'), '')
                date_header = next((h['value'] for h in headers if h['name'] == 'Date'), '')
                
                email_data = {
                    'id': email['id'],
                    'subject': subject,
                    'sender': sender,
                    'date': date_header,
                    'body': extract_email_body(msg),
                    'has_attachments': check_attachments(msg)
                }
                
                # Analyze with Claude
                extracted = analyze_email_with_claude(claude, email_data)
                
                if extracted['confidence'] == 'none':
                    record_processed_email(conn, cursor, email_data, extracted, 
                                         {'mls_number': None, 'match_type': 'no_property', 'confidence': 0})
                    continue
                
                # Match to property
                match_result = match_property(cursor, extracted)
                
                if match_result['mls_number']:
                    update_property(conn, cursor, match_result['mls_number'], email_data, extracted)
                    print(f"  ✅ [{idx}/{len(new_emails)}] Updated: {match_result['mls_number']} - {extracted['property'].get('address', 'N/A')}")
                    updated_count += 1
                else:
                    if extracted['property'].get('address'):
                        new_mls = create_property(conn, cursor, email_data, extracted)
                        match_result['mls_number'] = new_mls
                        print(f"  🆕 [{idx}/{len(new_emails)}] Created: {new_mls} - {extracted['property']['address']}")
                        created_count += 1
                
                record_processed_email(conn, cursor, email_data, extracted, match_result)
                
            except Exception as e:
                print(f"  ❌ Error: {str(e)[:100]}")
                continue
        
        conn.close()
        
        print(f"\n✅ Processed {len(new_emails)} new emails")
        print(f"   Updated: {updated_count} | Created: {created_count}")
        
        return len(new_emails)
        
    except Exception as e:
        print(f"❌ Polling error: {e}")
        conn.close()
        return 0

# ============================================================================
# MAIN LOOP
# ============================================================================

if __name__ == '__main__':
    print("="*80)
    print("INTELLIGENT EMAIL POLLER - Started")
    print("="*80)
    print(f"Server Timezone: {ET}")
    print(f"Work Hours: {WORK_START.strftime('%I:%M %p')} - {WORK_END.strftime('%I:%M %p')} (Mon-Fri)")
    print(f"Polling Frequency:")
    print(f"  • Work Hours: Every {POLL_INTERVAL_WORK//60} minutes")
    print(f"  • Off-Peak: Every {POLL_INTERVAL_OFFPEAK//3600} hours")
    print("="*80)
    
    while True:
        try:
            process_new_emails()
            
            # Get next interval
            next_interval = get_next_poll_interval()
            next_time = get_current_time_et().timestamp() + next_interval
            next_time_str = datetime.fromtimestamp(next_time, ET).strftime('%I:%M %p %Z')
            
            print(f"\n💤 Next poll: {next_time_str} (in {next_interval//60} min)")
            
            time.sleep(next_interval)
            
        except KeyboardInterrupt:
            print("\n\n🛑 Poller stopped by user")
            break
        except Exception as e:
            print(f"\n❌ Unexpected error: {e}")
            print("⏳ Waiting 5 minutes before retry...")
            time.sleep(300)
