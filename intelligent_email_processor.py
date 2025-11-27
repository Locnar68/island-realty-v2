#!/usr/bin/env python3
"""
INTELLIGENT EMAIL PROCESSOR
Uses Claude AI to analyze ALL emails and match them to properties
"""

import sqlite3
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
import json, base64, anthropic, re, time
from datetime import datetime
from difflib import SequenceMatcher
import config

print("="*80)
print("INTELLIGENT EMAIL PROCESSOR - Claude AI Powered")
print("="*80)

# Initialize connections
conn = sqlite3.connect(config.DATABASE_PATH)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

print("\n🔐 Connecting to Gmail...")
creds = Credentials.from_authorized_user_file(config.GMAIL_TOKEN_FILE, config.GMAIL_SCOPES)
gmail = build('gmail', 'v1', credentials=creds)
print("✅ Gmail connected")

print("🤖 Initializing Claude AI...")
claude = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
print("✅ Claude ready")

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def normalize_address(address):
    """Normalize address for fuzzy matching"""
    if not address:
        return ""
    # Convert to lowercase, remove punctuation, normalize spaces
    normalized = address.lower()
    normalized = re.sub(r'[,.]', '', normalized)
    normalized = re.sub(r'\s+', ' ', normalized)
    # Standardize abbreviations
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

# ============================================================================
# CLAUDE ANALYSIS
# ============================================================================

def analyze_email_with_claude(email_data):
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
        response = claude.messages.create(
            model=config.CLAUDE_MODEL,
            max_tokens=1000,
            messages=[{"role": "user", "content": prompt}]
        )
        
        text = response.content[0].text.strip()
        # Remove markdown code blocks if present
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

# ============================================================================
# PROPERTY MATCHING
# ============================================================================

def match_property(extracted_data):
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
            
            if score > best_score and score > 0.85:  # 85% similarity threshold
                best_score = score
                best_match = prop
        
        if best_match:
            return {'mls_number': best_match['mls_number'], 'match_type': 'fuzzy_address', 'confidence': best_score}
    
    # Strategy 4: No match - will create new property
    return {'mls_number': None, 'match_type': 'no_match', 'confidence': 0.0}

# ============================================================================
# UPDATE/CREATE PROPERTY
# ============================================================================

def update_property(mls_number, email_data, extracted_data):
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

def create_property(email_data, extracted_data):
    """Create new property from email information"""
    
    # Generate unique MLS number for email-sourced properties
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

# ============================================================================
# TRACK PROCESSING
# ============================================================================

def record_processed_email(email_data, extracted_data, match_result):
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
# MAIN PROCESSING LOOP
# ============================================================================

print("\n📧 Fetching ALL emails from Gmail...")
emails = []
page_token = None
while len(emails) < 300:  # Get up to 300 emails
    try:
        result = gmail.users().messages().list(
            userId='me',
            maxResults=500,
            pageToken=page_token
        ).execute()
        
        emails.extend(result.get('messages', []))
        page_token = result.get('nextPageToken')
        
        if not page_token:
            break
    except Exception as e:
        print(f"Error fetching emails: {e}")
        break

print(f"✅ Found {len(emails)} total emails")

# Check which have been processed
cursor.execute('SELECT email_id FROM processed_emails')
processed_ids = set(row['email_id'] for row in cursor.fetchall())
unprocessed = [e for e in emails if e['id'] not in processed_ids]

print(f"📋 Already processed: {len(processed_ids)}")
print(f"🆕 Need to process: {len(unprocessed)}")

if not unprocessed:
    print("\n✅ All emails already processed!")
    conn.close()
    exit(0)

print(f"\n🔄 Processing {len(unprocessed)} emails with Claude AI...")
print("="*80)

processed_count = 0
updated_count = 0
created_count = 0
no_match_count = 0

for idx, email in enumerate(unprocessed, 1):
    try:
        # Fetch full message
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
        
        # Progress update
        if idx % 10 == 0:
            print(f"[{idx}/{len(unprocessed)}] Processed: {processed_count} | Updated: {updated_count} | Created: {created_count} | No match: {no_match_count}")
        
        # Analyze with Claude
        extracted = analyze_email_with_claude(email_data)
        
        if extracted['confidence'] == 'none':
            # Record as processed but no action
            record_processed_email(email_data, extracted, {'mls_number': None, 'match_type': 'no_property', 'confidence': 0})
            no_match_count += 1
            processed_count += 1
            continue
        
        # Match to property
        match_result = match_property(extracted)
        
        if match_result['mls_number']:
            # Update existing property
            update_property(match_result['mls_number'], email_data, extracted)
            print(f"    ✅ Updated: {match_result['mls_number']} - {extracted['property'].get('address', 'N/A')}")
            updated_count += 1
        else:
            # Create new property
            if extracted['property'].get('address'):
                new_mls = create_property(email_data, extracted)
                match_result['mls_number'] = new_mls
                print(f"    🆕 Created: {new_mls} - {extracted['property']['address']}")
                created_count += 1
            else:
                no_match_count += 1
        
        # Record processing
        record_processed_email(email_data, extracted, match_result)
        processed_count += 1
        
        # Rate limiting
        if idx % 20 == 0:
            time.sleep(1)
            
    except Exception as e:
        print(f"\n❌ Error processing email {email['id']}: {str(e)[:100]}")
        continue

conn.close()

print("\n" + "="*80)
print("✅ INTELLIGENT PROCESSING COMPLETE!")
print("="*80)
print(f"\nEmails processed: {processed_count}")
print(f"Properties updated: {updated_count}")
print(f"Properties created: {created_count}")
print(f"No property match: {no_match_count}")
print("\n🎉 Database now has intelligent notes and attachments!")
print("📧 EMAIL buttons will appear on all properties with emails")
print("📎 Attachment badges will show on properties with attachments")
print("\nRefresh website: http://54.86.44.224/")
