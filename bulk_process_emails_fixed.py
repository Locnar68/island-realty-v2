#!/usr/bin/env python3
import sqlite3
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials
import json, base64, anthropic, re, config, time
from datetime import datetime

print("="*70)
print("FIXED BULK EMAIL PROCESSOR")
print("="*70)

conn = sqlite3.connect(config.DATABASE_PATH)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

print("\nConnecting to Gmail...")
creds = Credentials.from_authorized_user_file(config.GMAIL_TOKEN_FILE, config.GMAIL_SCOPES)
gmail = build('gmail', 'v1', credentials=creds)
print("✅ Gmail connected")

print("Initializing Claude...")
claude = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
print("✅ Claude ready")

print("\nFetching emails...")
emails = []
page_token = None
while len(emails) < 200:
    try:
        result = gmail.users().messages().list(
            userId='me', maxResults=500, pageToken=page_token
        ).execute()
        emails.extend(result.get('messages', []))
        page_token = result.get('nextPageToken')
        if not page_token:
            break
    except Exception as e:
        print(f"Error: {e}")
        break

print(f"✅ Found {len(emails)} emails")

cursor.execute('SELECT email_id FROM processed_emails')
processed = set(r['email_id'] for r in cursor.fetchall())
unprocessed = [e for e in emails[:200] if e['id'] not in processed]
print(f"Need to process: {len(unprocessed)}")

if not unprocessed:
    print("\n✅ All done!")
    conn.close()
    exit(0)

print(f"\nProcessing {len(unprocessed)} emails...")
print("="*70)

processed_count = 0
updated_count = 0

for idx, email in enumerate(unprocessed, 1):
    try:
        msg = gmail.users().messages().get(userId='me', id=email['id'], format='full').execute()
        
        headers = msg['payload']['headers']
        subject = next((h['value'] for h in headers if h['name']=='Subject'), '')
        
        def get_body(m):
            if 'parts' in m['payload']:
                for p in m['payload']['parts']:
                    if p['mimeType']=='text/plain' and 'data' in p.get('body',{}):
                        return base64.urlsafe_b64decode(p['body']['data']).decode('utf-8','ignore')
            if 'body' in m['payload'] and 'data' in m['payload']['body']:
                return base64.urlsafe_b64decode(m['payload']['body']['data']).decode('utf-8','ignore')
            return ""
        
        body = get_body(msg)
        
        has_attach = 0
        if 'parts' in msg['payload']:
            for p in msg['payload']['parts']:
                if p.get('filename'):
                    has_attach = 1
                    break
        
        # Extract MLS numbers
        pattern = r'\b[A-Z]?\d{6,8}\b'
        mls_nums = list(set(re.findall(pattern, subject + ' ' + body[:1000])))
        
        if idx % 10 == 0:
            print(f"[{idx}/{len(unprocessed)}] Processed {processed_count}, updated {updated_count}")
        
        if not mls_nums:
            cursor.execute('INSERT OR IGNORE INTO processed_emails (email_id,subject,received_date,mls_numbers_found,claude_response) VALUES (?,?,?,?,?)',
                (email['id'], subject, datetime.now(), '', 'No MLS'))
            conn.commit()
            processed_count += 1
            continue
        
        # Get notes from Claude
        prompt = f"Extract property notes from this email.\nSubject: {subject}\nBody: {body[:2000]}\nRespond ONLY with JSON: {{\"public_remarks\":\"notes or empty string\"}}"
        
        notes = ""
        try:
            resp = claude.messages.create(model=config.CLAUDE_MODEL, max_tokens=1000, messages=[{"role":"user","content":prompt}])
            text = resp.content[0].text.strip()
            if text.startswith('```json'):
                text = text[7:]
            if text.endswith('```'):
                text = text[:-3]
            data = json.loads(text.strip())
            notes = data.get('public_remarks','').strip()
        except:
            pass
        
        # Update EACH MLS number individually
        for mls in mls_nums:
            cursor.execute('SELECT mls_number FROM properties WHERE mls_number=?', (mls,))
            if cursor.fetchone():
                updates = ['original_email_id=?', 'has_attachment=?']
                values = [email['id'], has_attach]
                if notes:
                    updates.append('public_remarks=?')
                    values.append(notes)
                values.append(mls)
                cursor.execute(f"UPDATE properties SET {','.join(updates)} WHERE mls_number=?", values)
                updated_count += 1
                print(f"    ✅ Updated MLS# {mls}")
        
        # Store as comma-separated string (NOT JSON array!)
        cursor.execute('INSERT OR IGNORE INTO processed_emails (email_id,subject,received_date,mls_numbers_found,claude_response) VALUES (?,?,?,?,?)',
            (email['id'], subject, datetime.now(), ','.join(mls_nums), notes[:500]))
        conn.commit()
        processed_count += 1
        
        if idx % 20 == 0:
            time.sleep(0.5)
            
    except Exception as e:
        print(f"\n❌ Error: {str(e)[:100]}")
        continue

conn.close()

print("\n"+"="*70)
print("✅ COMPLETE!")
print("="*70)
print(f"\nEmails processed: {processed_count}")
print(f"Properties updated: {updated_count}")
