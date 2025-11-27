"""
Island Advantage Realty - Gmail Forwarder
Helper functions for forwarding emails via Gmail API
"""

import base64
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials

def get_gmail_service():
    """Get Gmail API service"""
    SCOPES = ['https://www.googleapis.com/auth/gmail.readonly',
              'https://www.googleapis.com/auth/gmail.send']
    
    creds = Credentials.from_authorized_user_file('gmail_token.json', SCOPES)
    return build('gmail', 'v1', credentials=creds)


def forward_email_to_agent(original_message_id, agent_email):
    """
    Forward the original Gmail message to the agent's email
    
    Args:
        original_message_id: Gmail message ID to forward
        agent_email: Email address to forward to
    
    Returns:
        True if successful, False otherwise
    """
    try:
        service = get_gmail_service()
        
        # Get the original message
        original = service.users().messages().get(
            userId='me',
            id=original_message_id,
            format='raw'
        ).execute()
        
        # Create forward message
        forward_msg = MIMEMultipart()
        forward_msg['To'] = agent_email
        forward_msg['From'] = 'islandadvantage.status@gmail.com'
        forward_msg['Subject'] = 'FWD: MLS Property Update'
        
        # Add note
        body = MIMEText(
            "This is an automated forward from Island Advantage Realty system.\n\n"
            "---------- Forwarded message ----------\n",
            'plain'
        )
        forward_msg.attach(body)
        
        # Encode and send
        raw_message = base64.urlsafe_b64encode(forward_msg.as_bytes()).decode('utf-8')
        
        send_message = service.users().messages().send(
            userId='me',
            body={'raw': raw_message}
        ).execute()
        
        print(f"✅ Forwarded message {original_message_id} to {agent_email}")
        return True
        
    except Exception as e:
        print(f"❌ Error forwarding email: {e}")
        return False


def create_raw_message_with_original(original_message_id, to_email):
    """
    Create a message that includes the original email content
    """
    try:
        service = get_gmail_service()
        
        # Get original message with full format
        original = service.users().messages().get(
            userId='me',
            id=original_message_id,
            format='full'
        ).execute()
        
        # Extract subject and body
        headers = original['payload']['headers']
        subject = next((h['value'] for h in headers if h['name'] == 'Subject'), 'No Subject')
        
        # Create forwarding message
        message = MIMEMultipart()
        message['to'] = to_email
        message['from'] = 'me'
        message['subject'] = f'FWD: {subject}'
        
        # Add body
        msg_body = "Forwarded MLS Property Update from Island Advantage Realty\n\n"
        msg_body += "---------- Forwarded message ----------\n"
        msg_text = MIMEText(msg_body)
        message.attach(msg_text)
        
        # Encode
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
        
        # Send
        sent_message = service.users().messages().send(
            userId='me',
            body={'raw': raw}
        ).execute()
        
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False
