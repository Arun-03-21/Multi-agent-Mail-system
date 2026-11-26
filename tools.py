import os

ATTACHMENTS_DIR = "attachments"

KNOWLEDGE_BASE = {
    "pricing": "Standard workshop fee is $99/seat. Groups of 5+ receive a 20% discount ($79.20/seat).",
    "schedule": "Next AI Workshop cohort runs on December 5-6, 2026 from 10:00 AM to 4:00 PM IST.",
    "interview": "Candidate is available Monday to Friday between 10:00 AM and 5:00 PM IST.",
}

def list_available_attachments(_: str = "") -> str:
    if not os.path.exists(ATTACHMENTS_DIR):
        return "No attachments folder found."
    files = [f for f in os.listdir(ATTACHMENTS_DIR) if os.path.isfile(os.path.join(ATTACHMENTS_DIR, f))]
    return f"Available files in attachments/: {', '.join(files)}" if files else "No files found."

def read_attachment_content(filename: str) -> str:
    safe_name = os.path.basename(filename.strip())
    filepath = os.path.join(ATTACHMENTS_DIR, safe_name)
    if not os.path.exists(filepath):
        return f"Error: Attachment '{safe_name}' does not exist."
    with open(filepath, "r", encoding="utf-8") as f:
        data = f.read().strip()
        return f"Content of {safe_name}:\n{data}" if data else f"Error: {safe_name} is empty."

def lookup_verified_facts(topic: str) -> str:
    query = topic.strip().lower()
    for key, val in KNOWLEDGE_BASE.items():
        if key in query:
            return f"Verified Fact [{key}]: {val}"
    return "No verified record found for that topic. Do NOT guess or fabricate details."

TOOLS_REGISTRY = {
    "list_available_attachments": list_available_attachments,
    "read_attachment_content": read_attachment_content,
    "lookup_verified_facts": lookup_verified_facts,
}
