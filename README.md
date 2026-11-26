# Multi-Agent Mail Assistant (NVIDIA NIM + Anti-Hallucination Harness)

A modular multi-agent email workflow built in Python using **NVIDIA NIM** (`meta/llama-3.3-70b-instruct`). It reads incoming emails, verifies facts and attachments through a ReAct tool loop, audits drafts against source evidence to prevent hallucinations, and requires Human-in-the-Loop approval before sending.

## Workflow Architecture

```text
[Incoming Email]
       │
       ▼
1. Input Guardrail (Blocks empty input & prompt injection)
       │
       ▼
2. Agent 1: Mail Reader (Extracts intent, questions & attachment needs)
       │
       ▼
3. Agent 2: Mail Writer [ReAct Loop]
       ├── Thought -> Action (list_available_attachments / read_attachment_content / lookup_verified_facts)
       └── Drafts reply + selects verified file from attachments/
       │
       ▼
4. Output Guardrail (Verifies attachment exists on disk & checks numeric claims)
       │
       ▼
5. Agent 3: Mail Reviewer (Audits draft strictly against tool observations)
       │
       ▼
6. Human-in-the-Loop Gate (Terminal confirmation: yes / edit / no)
```

