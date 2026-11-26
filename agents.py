import os
import re
from dotenv import load_dotenv
from openai import OpenAI
from tools import TOOLS_REGISTRY

load_dotenv()

# NVIDIA NIM OpenAI-compatible client
client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=os.getenv("NVIDIA_API_KEY"),
)
MODEL = "nvidia/nemotron-3.5-lightning-30b-a3b"

# --- SYSTEM PROMPTS (Anti-Hallucination & Strict Formats) ---
READER_SYSTEM_PROMPT = """
You are Agent 1 (Mail Reader).
Extract only factual details explicitly stated in the incoming email:
1. Sender Name & Intent
2. Specific Questions or Requests
3. Whether an attachment (e.g., resume or brochure) is requested
4. Urgency (Low, Medium, High)
Do not assume or invent missing details.
"""

WRITER_SYSTEM_PROMPT = """
You are Agent 2 (Mail Writer with Attachment Support).
Write a concise, grounded email reply using ONLY facts returned by your tools.
Anti-Hallucination Rules:
- Never invent skills, prices, dates, or filenames.
- Always check available attachments and read the relevant file before attaching it.
- If a detail is not in tool observations, say you will confirm shortly.

Follow this exact ReAct format:
Thought: reason about what fact or file you need
Action: tool_name[argument]
Observation: result from the system
... (repeat Thought/Action/Observation as needed)
Final Answer:
Subject: <email subject>
Attachment: <exact filename from attachments/ or None>
Body:
<email reply grounded strictly in tool observations>

Available tools:
- list_available_attachments[all]
- read_attachment_content[filename]
- lookup_verified_facts[topic]
"""

REVIEWER_SYSTEM_PROMPT = """
You are Agent 3 (Anti-Hallucination Mail Reviewer).
Compare the Drafted Reply against the Original Email and the Verified Tool Evidence.
Reject the draft if:
1. It states any skill, date, price, or claim NOT supported by the Verified Tool Evidence.
2. It references an attachment that was not verified.
3. It fails to answer the sender's core request politely.

Respond strictly in this format:
VERDICT: APPROVED or REJECTED
REASON: <one-line explanation>
"""


class MailReaderAgent:
    def see_mail(self, email_text: str, context: str) -> str:
        res = client.chat.completions.create(
            model=MODEL,
            temperature=0.0,
            messages=[
                {"role": "system", "content": READER_SYSTEM_PROMPT},
                {"role": "user", "content": f"Context: {context}\n\nIncoming Email:\n{email_text}"},
            ],
        )
        return res.choices[0].message.content.strip()


class MailWriterAgent:
    def __init__(self, max_steps: int = 5):
        self.max_steps = max_steps

    def write_reply(self, mail_brief: str, context: str, feedback: str = "") -> tuple[str, str]:
        prompt = f"Context:\n{context}\n\nMail Brief:\n{mail_brief}"
        if feedback:
            prompt += f"\n\nReviewer Rejection Reason to Fix:\n{feedback}"

        messages = [
            {"role": "system", "content": WRITER_SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ]
        collected_observations = []

        for step in range(self.max_steps):
            res = client.chat.completions.create(
                model=MODEL,
                temperature=0.1,
                messages=messages,
                stop=["Observation:"],
            )
            raw_content = res.choices[0].message.content or ""
            reply = raw_content.strip()
            if not reply:
                break
            print(f"  [Writer ReAct Step {step + 1}]\n{reply}\n")
            messages.append({"role": "assistant", "content": reply})

            if "Final Answer:" in reply:
                final_block = reply.split("Final Answer:")[-1].strip()
                return final_block, "\n".join(collected_observations)

            match = re.search(r"Action:\s*(\w+)\[(.*?)\]", reply)
            if match:
                tool_name, arg = match.group(1), match.group(2)
                obs = self._execute_tool(tool_name, arg)
                collected_observations.append(obs)
                print(f"  Observation: {obs}\n")
                messages.append({"role": "user", "content": f"Observation: {obs}"})
            else:
                break

        return "Error: Writer exceeded max steps without Final Answer.", "\n".join(collected_observations)

    def _execute_tool(self, tool_name: str, arg: str) -> str:
        fn = TOOLS_REGISTRY.get(tool_name)
        if not fn:
            return f"Error: Tool '{tool_name}' does not exist."
        try:
            return fn(arg)
        except Exception as exc:
            return f"Tool error: {exc}"


class MailReviewerAgent:
    def review_mail(self, original_email: str, evidence: str, draft: str) -> tuple[bool, str]:
        res = client.chat.completions.create(
            model=MODEL,
            temperature=0.0,
            messages=[
                {"role": "system", "content": REVIEWER_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": (
                        f"Original Email:\n{original_email}\n\n"
                        f"Verified Tool Evidence:\n{evidence}\n\n"
                        f"Drafted Reply:\n{draft}"
                    ),
                },
            ],
        )
        verdict_text = res.choices[0].message.content.strip()
        is_approved = "VERDICT: APPROVED" in verdict_text.upper()
        return is_approved, verdict_text
