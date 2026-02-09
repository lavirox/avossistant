from datetime import datetime, timedelta, timezone
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Calendar + Gmail scopes (need both since we're sharing token)
SCOPES = [
    'https://mail.google.com/',
    'https://www.googleapis.com/auth/calendar'
]

# Paths - same as gmail_store
PROJECT_ROOT = Path(__file__).parent.parent
CREDENTIALS_PATH = PROJECT_ROOT / 'credentials.json'
TOKEN_PATH = PROJECT_ROOT / 'token.json'


def _get_calendar_service():
    """Authenticate and return Google Calendar API service."""
    creds = None
    
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)
    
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
        
        with open(TOKEN_PATH, 'w') as token:
            token.write(creds.to_json())
    
    return build('calendar', 'v3', credentials=creds, cache_discovery=False)


def list_events(days: int = 7) -> list:
    """List upcoming calendar events for the next N days."""
    service = _get_calendar_service()
    
    now = datetime.now(timezone.utc)
    time_min = now.isoformat()
    time_max = (now + timedelta(days=days)).isoformat()
    
    results = service.events().list(
        calendarId='primary',
        timeMin=time_min,
        timeMax=time_max,
        maxResults=20,
        singleEvents=True,
        orderBy='startTime'
    ).execute()
    
    events = results.get('items', [])
    
    event_list = []
    for event in events:
        start = event['start'].get('dateTime', event['start'].get('date'))
        end = event['end'].get('dateTime', event['end'].get('date'))
        
        event_list.append({
            'id': event['id'],
            'title': event.get('summary', '(no title)'),
            'start': start,
            'end': end,
            'location': event.get('location', ''),
            'description': event.get('description', '')[:100] if event.get('description') else ''
        })
    
    return event_list


def get_event(event_id: str) -> dict:
    """Get details of a specific calendar event."""
    service = _get_calendar_service()
    
    event = service.events().get(
        calendarId='primary',
        eventId=event_id
    ).execute()
    
    start = event['start'].get('dateTime', event['start'].get('date'))
    end = event['end'].get('dateTime', event['end'].get('date'))
    
    return {
        'id': event['id'],
        'title': event.get('summary', '(no title)'),
        'start': start,
        'end': end,
        'location': event.get('location', ''),
        'description': event.get('description', ''),
        'attendees': [a.get('email') for a in event.get('attendees', [])]
    }


def create_event(title: str, start: str, end: str, description: str = None, location: str = None) -> dict:
    """Create a new calendar event.
    
    Args:
        title: Event title
        start: Start time as ISO string (e.g. "2025-01-20T10:00:00")
        end: End time as ISO string (e.g. "2025-01-20T11:00:00")
        description: Optional event description
        location: Optional event location
    """
    service = _get_calendar_service()
    
    event_body = {
        'summary': title,
        'start': {
            'dateTime': start,
            'timeZone': 'America/Los_Angeles',  # Adjust to your timezone
        },
        'end': {
            'dateTime': end,
            'timeZone': 'America/Los_Angeles',
        },
    }
    
    if description:
        event_body['description'] = description
    if location:
        event_body['location'] = location
    
    event = service.events().insert(
        calendarId='primary',
        body=event_body
    ).execute()
    
    return {
        'success': True,
        'id': event['id'],
        'title': title,
        'start': start,
        'end': end,
        'link': event.get('htmlLink', '')
    }


def delete_event(event_id: str) -> dict:
    """Delete a calendar event by ID or title."""
    service = _get_calendar_service()
    
    # If it looks like an ID, try direct delete
    try:
        service.events().delete(
            calendarId='primary',
            eventId=event_id
        ).execute()
        return {'success': True, 'deleted_id': event_id}
    except:
        pass
    
    # Otherwise search by title
    now = datetime.now(timezone.utc)
    time_max = (now + timedelta(days=30)).isoformat()
    
    results = service.events().list(
        calendarId='primary',
        timeMin=now.isoformat(),
        timeMax=time_max,
        maxResults=50,
        singleEvents=True,
        q=event_id  # Search by title
    ).execute()
    
    events = results.get('items', [])
    if not events:
        return {'success': False, 'error': f'No event found matching "{event_id}"'}
    
    event = events[0]
    service.events().delete(
        calendarId='primary',
        eventId=event['id']
    ).execute()
    
    return {'success': True, 'deleted': event.get('summary', '')}