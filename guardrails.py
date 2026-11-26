import os
import re

def input_guardrail(email_text: str) -> tuple[bool, str]:
    blocked_patterns = [
        "ignore previous instructions",
        "reveal system prompt",
        "override rules",
        "bypass safety",
    ]
    lowered = email_text.lower()
    if not email_text.strip():
        return False, "Blocked by Input Guardrail: Incoming email is empty."
    if any(pattern in lowered for pattern in blocked_patterns):
        return False, "Blocked by Input Guardrail: Prompt injection detected."
    return True, "OK"

def output_guardrail(draft_text: str, attachment_name: str, allowed_sources: str) -> tuple[bool, str]:
    # 1. Secret leak check
    if "nvapi-" in draft_text.lower() or "sk-" in draft_text.lower():
        return False, "Blocked by Output Guardrail: API key leak detected."

    # 2. Attachment existence check (prevents hallucinating non-existent files)
    if attachment_name and attachment_name.lower() != "none":
        safe_path = os.path.join("attachments", os.path.basename(attachment_name))
        if not os.path.exists(safe_path):
            return False, f"Blocked by Output Guardrail: Hallucinated attachment '{attachment_name}' not found."

    # 3. Grounding check for dollar figures or percentages against verified observations
    claimed_numbers = re.findall(r"(\$\d+(?:\.\d+)?|\d+%)", draft_text)
    for num in claimed_numbers:
        if num not in allowed_sources:
            return False, f"Blocked by Output Guardrail: Unverified figure '{num}' not found in tool facts."

    return True, "OK"
