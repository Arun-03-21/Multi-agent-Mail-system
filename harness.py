import os
import re
from agents import MailReaderAgent, MailWriterAgent, MailReviewerAgent
from guardrails import input_guardrail, output_guardrail


def parse_attachment_name(draft_text: str) -> str:
    match = re.search(r"^Attachment:\s*(.+)$", draft_text, flags=re.MULTILINE | re.IGNORECASE)
    return match.group(1).strip() if match else "None"


class MultiAgentMailHarness:
    def __init__(self, max_retries: int = 2):
        self.reader = MailReaderAgent()
        self.writer = MailWriterAgent(max_steps=5)
        self.reviewer = MailReviewerAgent()
        self.max_retries = max_retries

    def run(self, incoming_email: str, context: str) -> None:
        print("=== STEP 1: INPUT GUARDRAIL ===")
        ok, msg = input_guardrail(incoming_email)
        if not ok:
            print(msg)
            return

        print("=== STEP 2: AGENT 1 (SEE MAIL) ===")
        brief = self.reader.see_mail(incoming_email, context)
        print(f"{brief}\n")

        feedback = ""
        draft = ""
        evidence = ""
        attachment = "None"

        for attempt in range(1, self.max_retries + 1):
            print(f"=== STEP 3: AGENT 2 (WRITE REPLY + ATTACHMENT - Attempt {attempt}) ===")
            draft, evidence = self.writer.write_reply(brief, context, feedback)
            attachment = parse_attachment_name(draft)

            print("=== STEP 4: OUTPUT & ANTI-HALLUCINATION GUARDRAIL ===")
            ok_out, out_msg = output_guardrail(draft, attachment, evidence)
            if not ok_out:
                print(f"{out_msg} -> Triggering rewrite...\n")
                feedback = out_msg
                continue

            print("=== STEP 5: AGENT 3 (REVIEW MAIL) ===")
            approved, report = self.reviewer.review_mail(incoming_email, evidence, draft)
            print(f"{report}\n")

            if approved:
                break
            feedback = report
        else:
            print("Workflow stopped: Draft failed verification after max retries.")
            return

        print("=== STEP 6: HUMAN-IN-THE-LOOP APPROVAL ===")
        print("-" * 45)
        print(draft)
        if attachment.lower() != "none":
            full_path = os.path.abspath(os.path.join("attachments", attachment))
            print(f"[Verified Attachment Ready]: {full_path}")
        print("-" * 45)

        choice = input("\nApprove and send email with attachment? (yes/edit/no): ").strip().lower()
        if choice == "yes":
            print(f"\n[DISPATCHED] Email sent with attachment: {attachment}")
        elif choice == "edit":
            edited = input("Enter revised email body:\n")
            print(f"\n[DISPATCHED] Edited email sent with attachment: {attachment}\n{edited}")
        else:
            print("\n[CANCELLED] Email discarded by human operator.")


if __name__ == "__main__":
    harness = MultiAgentMailHarness(max_retries=2)

    session_context = (
        "User: Arunachalam K. | Role: AI Engineer\n"
        "Current Date: 2026-11-26"
    )

    sample_incoming_email = (
        "Hi Arunachalam,\n"
        "We reviewed your GitHub profile and would love to consider you for our AI Engineer "
        "opening. Could you reply with a brief summary of your Python & LLM agent experience, "
        "your interview availability, and attach your latest resume?\n"
        "Best regards,\n"
        "Ananya Rao (Talent Acquisition)"
    )

    harness.run(incoming_email=sample_incoming_email, context=session_context)
