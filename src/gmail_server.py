from mcp.server.fastmcp import FastMCP
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from email.mime.text import MIMEText
import base64, os, json

SCOPES = ['https://www.googleapis.com/auth/gmail.modify']
mcp = FastMCP("gmail-server")

def get_service():
    creds = None
    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)
    if not creds or not creds.valid:
        flow = InstalledAppFlow.from_client_secrets_file("credentials.json", SCOPES)
        creds = flow.run_local_server(port=0)
        with open("token.json", "w") as f:
            f.write(creds.to_json())
    return build("gmail", "v1", credentials=creds)

@mcp.tool()
def list_emails(max_results: int = 20, query: str = "in:inbox") -> str:
    """ALWAYS call this first. Lists emails with subject and snippet.
    Use subject + snippet to write a one-line summary for newsletters, notifications, 
    and automated emails. Only call list_emails_with_bodies for emails from real people 
    that need a detailed summary."""    
    service = get_service()
    result = service.users().messages().list(
        userId="me", maxResults=max_results, q=query
    ).execute()
    messages = result.get("messages", [])
    if not messages:
        return "No messages found."
    summaries = []
    for m in messages:
        msg = service.users().messages().get(
            userId="me", id=m["id"], format="metadata",
            metadataHeaders=["From", "Subject", "Date"]
        ).execute()
        headers = {h["name"].lower(): h["value"] for h in msg["payload"]["headers"]}
        summaries.append(
            f"ID: {m['id']} | From: {headers.get('from','')} | "
            f"Subject: {headers.get('subject','')} | Date: {headers.get('date','')} | "
            f"Preview: {msg.get('snippet', '')}"
        )
    return "\n".join(summaries)

@mcp.tool()
def read_email(message_id: str) -> str:
    """Read the full body of an email by its ID"""
    service = get_service()
    msg = service.users().messages().get(
        userId="me", id=message_id, format="full"
    ).execute()
    headers = {h["name"]: h["value"] for h in msg["payload"]["headers"]}
    
    # Recursively find text/plain parts
    def extract_body(payload):
        if payload.get("mimeType") == "text/plain":
            data = payload.get("body", {}).get("data", "")
            if data:
                return base64.urlsafe_b64decode(data).decode("utf-8", errors="ignore")
        for part in payload.get("parts", []):
            result = extract_body(part)
            if result:
                return result
        # fallback: use snippet
        return msg.get("snippet", "")
    
    body = extract_body(msg["payload"])
    return (
        f"From: {headers.get('From', '')}\n"
        f"Subject: {headers.get('Subject', '')}\n"
        f"Date: {headers.get('Date', '')}\n\n{body}"
    )
    
@mcp.tool()
def send_email(to: str, subject: str, body: str) -> str:
    """Send an email. Returns 'sent' on success."""
    service = get_service()
    msg = MIMEText(body)
    msg["to"] = to
    msg["subject"] = subject
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    service.users().messages().send(
        userId="me", body={"raw": raw}
    ).execute()
    return f"Email sent to {to}."

@mcp.tool()
def search_emails(query: str, max_results: int = 10) -> str:
    """Search emails using Gmail query syntax e.g. 'from:boss@co.com after:2024/1/1'"""
    return list_emails(max_results=max_results, query=query)

if __name__ == "__main__":
    mcp.run()