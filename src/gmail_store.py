import os
import base64
from email.mime.text import MIMEText
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Full Gmail access (read + send)
SCOPES = ['https://mail.google.com/']

# Paths - credentials.json is in project root, token.json will be created there too
PROJECT_ROOT = Path(__file__).parent.parent
CREDENTIALS_PATH = PROJECT_ROOT / 'credentials.json'
TOKEN_PATH = PROJECT_ROOT / 'token.json'


def _get_gmail_service():
    """Authenticate and return Gmail API service."""
    creds = None
    
    # Load existing token if available
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)
    
    # If no valid creds, do OAuth flow
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDENTIALS_PATH.exists():
                raise FileNotFoundError(
                    f"credentials.json not found at {CREDENTIALS_PATH}. "
                    "Download it from Google Cloud Console."
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_PATH), SCOPES)
            creds = flow.run_local_server(port=0)
        
        # Save token for next time
        with open(TOKEN_PATH, 'w') as token:
            token.write(creds.to_json())
    
    return build('gmail', 'v1', credentials=creds)


def list_emails(max_results: int = 10) -> list:
    """List recent emails from inbox."""
    service = _get_gmail_service()
    
    results = service.users().messages().list(
        userId='me',
        maxResults=max_results,
        labelIds=['INBOX']
    ).execute()
    
    messages = results.get('messages', [])
    
    email_list = []
    for msg in messages:
        # Get basic info for each email
        msg_data = service.users().messages().get(
            userId='me',
            id=msg['id'],
            format='metadata',
            metadataHeaders=['From', 'Subject', 'Date']
        ).execute()
        
        headers = {h['name']: h['value'] for h in msg_data['payload']['headers']}
        
        email_list.append({
            'id': msg['id'],
            'from': headers.get('From', 'Unknown'),
            'subject': headers.get('Subject', '(no subject)'),
            'date': headers.get('Date', 'Unknown'),
            'snippet': msg_data.get('snippet', '')[:100]
        })
    
    return email_list


def read_email(email_id: str) -> dict:
    """Read full content of a specific email. Accepts email ID, number from list, or subject."""
    service = _get_gmail_service()
    
    # If it's a small number, get that email from recent list
    if email_id.isdigit() and int(email_id) <= 20:
        index = int(email_id) - 1  # Convert to 0-based index
        results = service.users().messages().list(
            userId='me',
            maxResults=20,
            labelIds=['INBOX']
        ).execute()
        messages = results.get('messages', [])
        if index < len(messages):
            email_id = messages[index]['id']
        else:
            return {'error': f'Email {email_id} not found'}
    
    # Try to fetch by ID
    try:
        msg = service.users().messages().get(
            userId='me',
            id=email_id,
            format='full'
        ).execute()
    except:
        return {'error': f'Email "{email_id}" not found'}
    
    headers = {h['name']: h['value'] for h in msg['payload']['headers']}
    
    # Extract body
    body = ''
    payload = msg['payload']
    
    if 'body' in payload and payload['body'].get('data'):
        body = base64.urlsafe_b64decode(payload['body']['data']).decode('utf-8')
    elif 'parts' in payload:
        for part in payload['parts']:
            if part['mimeType'] == 'text/plain' and part['body'].get('data'):
                body = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8')
                break
    
    return {
        'id': email_id,
        'from': headers.get('From', 'Unknown'),
        'to': headers.get('To', 'Unknown'),
        'subject': headers.get('Subject', '(no subject)'),
        'date': headers.get('Date', 'Unknown'),
        'body': body or msg.get('snippet', '')
    }


def send_email(to: str, subject: str, body: str) -> dict:
    """Send an email."""
    service = _get_gmail_service()
    
    message = MIMEText(body)
    message['to'] = to
    message['subject'] = subject
    
    raw = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
    
    sent = service.users().messages().send(
        userId='me',
        body={'raw': raw}
    ).execute()
    
    return {
        'success': True,
        'message_id': sent['id'],
        'to': to,
        'subject': subject
    }