"""
Reprocess Old Emails - Extract Notes & Attachments
Updates existing properties WITHOUT creating duplicates
"""

import sqlite3
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
import json
import base64
from email.mime.text import MIMEText
import anthropic
import re
import config

print("=" * 70)
print("REPROCESS OLD EMAILS - EXTRACT NOTES & ATTACHMENTS")
print("=" * 70)

# Connect to database
conn = sqlite3.connect(config.DATABASE_PATH)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

# Get Gmail service
creds = Credentials.from_authorized_user_file(config.GMAIL_TOKEN_FILE, config.GMAIL_SCOPES)
gmail_service = build('gmail', 'v1', credentials=creds)

# Initialize Claude
claude_client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)

# Get all processed emails
cursor.execute('SELECT email_id, subject FROM processed_emails ORDER BY received_date DESC')
processed_emails = cursor.fetchall()

print(f"\n📧 Found {len(processed_emails)} processed emails")
print("🔄 Reprocessing to extract notes and attachments...\n")

updated_count = 0
skipped_count = 0

for email_row in processed_emails:
    email_id = email_row['email_id']
    subject = email_row['subject']
    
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
                    if part['mimeType'] == 'text/plain':
                        return base64.urlsafe_b64decode(part['body']['data']).decode('utf-8')
            elif 'body' in message['payload'] and 'data' in message['payload']['body']:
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
            skipped_count += 1
            continue
        
        # Use Claude to extract notes
        prompt = f"""Extract property information from this MLS email.

Subject: {subject}
Body: {body[:2000]}

Respond with ONLY valid JSON in this format:
{{
    "public_remarks": "Extract any notes, instructions, or important details from the email. Include showing instructions, property highlights, highest & best notifications, etc."
}}

IMPORTANT: If there are no notes/remarks, use "public_remarks": ""
Respond with ONLY valid JSON. No markdown, no explanations."""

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
            
            # Update each property
            for mls_number in mls_numbers:
                # Check if property exists
                cursor.execute('SELECT mls_number FROM properties WHERE mls_number = ?', (mls_number,))
                if cursor.fetchone():
                    # Update with notes and attachment info
                    updates = []
                    values = []
                    
                    if public_remarks:
                        updates.append('public_remarks = ?')
                        values.append(public_remarks)
                    
                    updates.append('original_email_id = ?')
                    values.append(email_id)
                    
                    updates.append('has_attachment = ?')
                    values.append(has_attachment)
                    
                    if updates:
                        values.append(mls_number)
                        sql = f"UPDATE properties SET {', '.join(updates)} WHERE mls_number = ?"
                        cursor.execute(sql, values)
                        conn.commit()
                        
                        print(f"✅ Updated {mls_number}")
                        if public_remarks:
                            print(f"   📝 Notes: {public_remarks[:60]}...")
                        if has_attachment:
                            print(f"   📎 Has attachment")
                        updated_count += 1
        
        except Exception as e:
            print(f"⚠️  Error processing {subject[:50]}: {str(e)}")
            continue
    
    except Exception as e:
        print(f"⚠️  Error fetching email {email_id}: {str(e)}")
        continue

conn.close()

print("\n" + "=" * 70)
print(f"✅ REPROCESSING COMPLETE!")
print(f"   Updated: {updated_count} properties")
print(f"   Skipped: {skipped_count} emails (no MLS numbers)")
print("=" * 70)
print("\nRefresh the website to see the notes!")
