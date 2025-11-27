#!/usr/bin/env python3
"""
Smart Email Reprocessor - Only Updates Properties Missing Notes
Won't duplicate or overwrite existing notes!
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

print("=" * 70)
print("SMART EMAIL REPROCESSOR - NO DUPLICATES")
print("=" * 70)

# Connect to database
conn = sqlite3.connect(config.DATABASE_PATH)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

# Get counts BEFORE
cursor.execute("SELECT COUNT(*) as total FROM properties")
total_props = cursor.fetchone()['total']

cursor.execute("SELECT COUNT(*) as with_notes FROM properties WHERE public_remarks IS NOT NULL AND public_remarks != ''")
props_with_notes = cursor.fetchone()['with_notes']

cursor.execute("SELECT COUNT(*) as with_email FROM properties WHERE original_email_id IS NOT NULL")
props_with_email = cursor.fetchone()['with_email']

print(f"\n📊 Current Status:")
print(f"   Total properties: {total_props}")
print(f"   With notes: {props_with_notes}")
print(f"   With email IDs: {props_with_email}")
print(f"   Missing notes: {total_props - props_with_notes}")
print()

# Get Gmail service
print("🔐 Connecting to Gmail...")
creds = Credentials.from_authorized_user_file(config.GMAIL_TOKEN_FILE, config.GMAIL_SCOPES)
gmail_service = build('gmail', 'v1', credentials=creds)
print("✅ Gmail connected")

# Initialize Claude
print("🤖 Initializing Claude AI...")
claude_client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
print("✅ Claude ready")

# Get all processed emails (most recent first)
cursor.execute('SELECT email_id, subject FROM processed_emails ORDER BY received_date DESC LIMIT 100')
processed_emails = cursor.fetchall()

print(f"\n📧 Processing last {len(processed_emails)} emails...")
print("=" * 70)

updated_count = 0
skipped_count = 0
error_count = 0

for idx, email_row in enumerate(processed_emails, 1):
    email_id = email_row['email_id']
    subject = email_row['subject']
    
    print(f"\n[{idx}/{len(processed_emails)}] {subject[:60]}...")
    
    try:
        # Fetch email from Gmail
        message = gmail_service.users().messages().get(
            userId='me',
            id=email_id,
            format='full'
        ).execute()
        
        # Extract email body
        def get_body(message):
            if 'parts' in message['payload']:
                for part in message['payload']['parts']:
                    if part['mimeType'] == 'text/plain' and 'data' in part.get('body', {}):
                        return base64.urlsafe_b64decode(part['body']['data']).decode('utf-8')
            if 'body' in message['payload'] and 'data' in message['payload']['body']:
                return base64.urlsafe_b64decode(message['payload']['body']['data']).decode('utf-8')
            return ""
        
        body = get_body(message)
        
        # Check for attachments
        has_attachment = 0
        if 'parts' in message['payload']:
            for part in message['payload']['parts']:
                if part.get('filename'):
                    has_attachment = 1
                    break
        
        # Extract MLS numbers from subject
        mls_numbers = re.findall(r'\b[A-Z]?\d{6,8}\b', subject)
        
        if not mls_numbers:
            print("   ⏭️  No MLS numbers found")
            skipped_count += 1
            continue
        
        # Check which properties need updates
        properties_to_update = []
        for mls_number in mls_numbers:
            cursor.execute('''
                SELECT mls_number, public_remarks, original_email_id 
                FROM properties 
                WHERE mls_number = ?
            ''', (mls_number,))
            
            prop = cursor.fetchone()
            if prop:
                # Only update if missing notes OR missing email ID
                needs_notes = not prop['public_remarks'] or prop['public_remarks'] == ''
                needs_email = not prop['original_email_id']
                
                if needs_notes or needs_email:
                    properties_to_update.append({
                        'mls_number': mls_number,
                        'needs_notes': needs_notes,
                        'needs_email': needs_email
                    })
        
        if not properties_to_update:
            print("   ✓ All properties already updated")
            skipped_count += 1
            continue
        
        # Use Claude to extract notes (only if needed)
        public_remarks = ""
        needs_claude = any(p['needs_notes'] for p in properties_to_update)
        
        if needs_claude and body:
            prompt = f"""Extract property information from this MLS email.

Subject: {subject}
Body: {body[:2000]}

Respond with ONLY valid JSON:
{{
    "public_remarks": "Extract showing instructions, property highlights, price changes, highest & best notifications, or any important notes. If none, use empty string."
}}

IMPORTANT: Respond with ONLY valid JSON. No markdown, no explanations."""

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
                public_remarks = data.get('public_remarks', '')
                
            except Exception as e:
                print(f"   ⚠️  Claude error: {str(e)[:50]}")
                pass
        
        # Update each property that needs it
        for prop_info in properties_to_update:
            mls_number = prop_info['mls_number']
            updates = []
            values = []
            
            # Add notes if needed and available
            if prop_info['needs_notes'] and public_remarks:
                updates.append('public_remarks = ?')
                values.append(public_remarks)
            
            # Always update email ID and attachment status
            if prop_info['needs_email']:
                updates.append('original_email_id = ?')
                values.append(email_id)
                
                updates.append('has_attachment = ?')
                values.append(has_attachment)
            
            if updates:
                values.append(mls_number)
                sql = f"UPDATE properties SET {', '.join(updates)} WHERE mls_number = ?"
                cursor.execute(sql, values)
                conn.commit()
                
                print(f"   ✅ Updated {mls_number}")
                if prop_info['needs_notes'] and public_remarks:
                    print(f"      📝 Added notes: {public_remarks[:50]}...")
                if prop_info['needs_email']:
                    print(f"      📧 Added email ID & attachment flag")
                
                updated_count += 1
    
    except Exception as e:
        print(f"   ❌ Error: {str(e)[:100]}")
        error_count += 1
        continue

# Get counts AFTER
cursor.execute("SELECT COUNT(*) as with_notes FROM properties WHERE public_remarks IS NOT NULL AND public_remarks != ''")
final_props_with_notes = cursor.fetchone()['with_notes']

cursor.execute("SELECT COUNT(*) as with_email FROM properties WHERE original_email_id IS NOT NULL")
final_props_with_email = cursor.fetchone()['with_email']

conn.close()

print("\n" + "=" * 70)
print("✅ REPROCESSING COMPLETE!")
print("=" * 70)
print(f"\n📊 Results:")
print(f"   Properties updated: {updated_count}")
print(f"   Emails skipped: {skipped_count}")
print(f"   Errors: {error_count}")
print(f"\n📈 Before → After:")
print(f"   With notes: {props_with_notes} → {final_props_with_notes} (+{final_props_with_notes - props_with_notes})")
print(f"   With email IDs: {props_with_email} → {final_props_with_email} (+{final_props_with_email - props_with_email})")
print("\n✅ No duplicates created - only missing data was added!")
print("\nRefresh website: http://54.86.44.224/")
