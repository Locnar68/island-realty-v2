#!/usr/bin/env python3
"""
BULK Email Processor - Process ALL Gmail emails at once
Extracts MLS numbers from BODY (not just subject)
Populates database with notes, attachments, and email IDs
"""

import sqlite3
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
import json
import base64
import anthropic
import re
import config
from datetime import datetime
import time

print("=" * 70)
print("BULK EMAIL PROCESSOR - PROCESS ALL GMAIL EMAILS")
print("=" * 70)

# Connect to database
conn = sqlite3.connect(config.DATABASE_PATH)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

# Get Gmail service
print("\n🔐 Connecting to Gmail...")
creds = Credentials.from_authorized_user_file(config.GMAIL_TOKEN_FILE, config.GMAIL_SCOPES)
gmail_service = build('gmail', 'v1', credentials=creds)
print("✅ Gmail connected")

# Initialize Claude
print("🤖 Initializing Claude AI...")
claude_client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
print("✅ Claude ready")

# Get ALL MLS-related emails (not just unread)
print("\n📧 Fetching ALL MLS emails from Gmail...")
all_emails = []
page_token = None

# Search for emails from MLS sources
query = ''  # Get ALL emails

while True:
    try:
        if page_token:
            results = gmail_service.users().messages().list(
                userId='me',
                q=query,
                maxResults=500,
                pageToken=page_token
            ).execute()
        else:
            results = gmail_service.users().messages().list(
                userId='me',
                q=query,
                maxResults=500
            ).execute()
        
        messages = results.get('messages', [])
        all_emails.extend(messages)
        
        page_token = results.get('nextPageToken')
        if not page_token:
            break
            
        print(f"   Fetched {len(all_emails)} emails so far...")
        
    except Exception as e:
        print(f"⚠️  Error fetching emails: {e}")
        break

print(f"✅ Found {len(all_emails)} total MLS emails in Gmail")

# Get already processed email IDs
cursor.execute('SELECT email_id FROM processed_emails')
processed_ids = set(row['email_id'] for row in cursor.fetchall())
print(f"📋 Already processed: {len(processed_ids)} emails")

# Filter to unprocessed emails
unprocessed = [e for e in all_emails if e['id'] not in processed_ids]
print(f"🆕 Need to process: {len(unprocessed)} emails")

if not unprocessed:
    print("\n✅ All emails already processed!")
    conn.close()
    exit(0)

print(f"\n🔄 Processing {len(unprocessed)} emails...")
print("=" * 70)

processed_count = 0
error_count = 0
updated_properties = 0

for idx, email_msg in enumerate(unprocessed[:200], 1):  # Process up to 200 at a time
    email_id = email_msg['id']
    
    try:
        # Fetch full email
        message = gmail_service.users().messages().get(
            userId='me',
            id=email_id,
            format='full'
        ).execute()
        
        # Get subject
        headers = message['payload']['headers']
        subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
        from_email = next((h['value'] for h in headers if h['name'] == 'From'), '')
        date_header = next((h['value'] for h in headers if h['name'] == 'Date'), '')
        
        # Extract email body
        def get_body(msg):
            body = ""
            if 'parts' in msg['payload']:
                for part in msg['payload']['parts']:
                    if part['mimeType'] == 'text/plain' and 'data' in part.get('body', {}):
                        body += base64.urlsafe_b64decode(part['body']['data']).decode('utf-8', errors='ignore')
            elif 'body' in msg['payload'] and 'data' in msg['payload']['body']:
                body = base64.urlsafe_b64decode(msg['payload']['body']['data']).decode('utf-8', errors='ignore')
            return body
        
        body = get_body(message)
        
        # Check for attachments
        has_attachment = 0
        if 'parts' in message['payload']:
            for part in message['payload']['parts']:
                if part.get('filename'):
                    has_attachment = 1
                    break
        
        # Extract MLS numbers from BOTH subject AND body
        mls_pattern = r'\b[A-Z]?\d{6,8}\b'
        mls_in_subject = re.findall(mls_pattern, subject)
        mls_in_body = re.findall(mls_pattern, body[:1000])  # Check first 1000 chars
        mls_numbers = list(set(mls_in_subject + mls_in_body))  # Combine and deduplicate
        
        if idx % 10 == 0:
            print(f"[{idx}/{len(unprocessed[:200])}] Processed {processed_count} emails, updated {updated_properties} properties...")
        
        if not mls_numbers:
            # Still mark as processed even if no MLS found
            cursor.execute('''
                INSERT OR IGNORE INTO processed_emails 
                (email_id, subject, received_date, mls_numbers_found, claude_response)
                VALUES (?, ?, ?, ?, ?)
            ''', (email_id, subject, datetime.now(), '', 'No MLS numbers found'))
            conn.commit()
            processed_count += 1
            continue
        
        # Use Claude to extract property details and notes
        prompt = f"""Extract MLS property information from this email.

Subject: {subject}
From: {from_email}
Body (first 2000 chars): {body[:2000]}

MLS Numbers detected: {', '.join(mls_numbers)}

Extract any important notes like: showing instructions, price changes, highest & best notifications, 
property highlights, special requirements, or any agent instructions.

Respond with ONLY valid JSON:
{{
    "public_remarks": "All important notes, instructions, and details from the email. Empty string if none."
}}

CRITICAL: Respond with ONLY valid JSON. No markdown, no explanations."""

        try:
            response = claude_client.messages.create(
                model=config.CLAUDE_MODEL,
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            response_text = response.content[0].text.strip()
            if response_text.startswith('```json'):
                response_text = response_text[7:]
            if response_text.endswith('```'):
                response_text = response_text[:-3]
            
            data = json.loads(response_text.strip())
            public_remarks = data.get('public_remarks', '').strip()
            
        except Exception as e:
            public_remarks = ""
        
        # Update each property found
        for mls_number in mls_numbers:
            cursor.execute('SELECT mls_number FROM properties WHERE mls_number = ?', (mls_number,))
            if cursor.fetchone():
                # Update property with email info
                updates = []
                values = []
                
                # Always add email ID and attachment flag
                updates.append('original_email_id = ?')
                values.append(email_id)
                
                updates.append('has_attachment = ?')
                values.append(has_attachment)
                
                # Add notes if available
                if public_remarks:
                    updates.append('public_remarks = ?')
                    values.append(public_remarks)
                
                values.append(mls_number)
                sql = f"UPDATE properties SET {', '.join(updates)} WHERE mls_number = ?"
                cursor.execute(sql, values)
                updated_properties += 1
        
        # Mark email as processed
        cursor.execute('''
            INSERT OR IGNORE INTO processed_emails 
            (email_id, subject, received_date, mls_numbers_found, claude_response)
            VALUES (?, ?, ?, ?, ?)
        ''', (email_id, subject, datetime.now(), ','.join(mls_numbers), public_remarks[:500]))
        
        conn.commit()
        processed_count += 1
        
        # Small delay to avoid rate limits
        if idx % 20 == 0:
            time.sleep(1)
        
    except Exception as e:
        print(f"\n❌ Error processing email {idx}: {str(e)[:100]}")
        error_count += 1
        continue

conn.close()

print("\n" + "=" * 70)
print("✅ BULK PROCESSING COMPLETE!")
print("=" * 70)
print(f"\n📊 Results:")
print(f"   Emails processed: {processed_count}")
print(f"   Properties updated: {updated_properties}")
print(f"   Errors: {error_count}")
print(f"\n🎉 Database now has email IDs and attachments!")
print(f"\n📧 EMAIL buttons will now appear on {updated_properties} properties")
print(f"📎 Attachment badges will show on properties with attachments")
print("\nRefresh website: http://54.86.44.224/")
print("Press Ctrl+Shift+R for hard refresh!")
