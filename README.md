# OnboardX: Multi-Agent KYC Onboarding System

A mini project that automates client onboarding and KYC compliance checks with a team of cooperating AI agents. Straightforward cases are decided automatically. Uncertain cases are routed to a human reviewer on Slack with a summarized rationale.

**Tech:** Python · LangGraph · LangChain · ChromaDB (RAG) · n8n · Slack API · HTML/CSS/JS web UI

## Problem

Manual KYC review is slow and repetitive. Most applications are either clearly fine or clearly invalid, and only a minority need a human. OnboardX handles the easy majority automatically and spends reviewer time only where judgement is needed.

## Architecture

```
                      +--------------------+
 application -------> |  Document Intake   | --- missing docs ---> PENDING_DOCUMENTS
                      |  Agent             |
                      +---------+----------+
                                | complete
                      +---------v----------+      +-----------------------+
                      |  Compliance Check  | <--> | ChromaDB: KYC policy  |
                      |  Agent (RAG)       |      | (retrieved + cited)   |
                      +---------+----------+      +-----------------------+
                      +---------v----------+
                      |  Risk Scoring      |
                      |  Agent  (0-100)    |
                      +----+-----+-----+---+
          hard violation   |     |     |  low risk, no findings
          -> REJECTED <----+     |     +----> APPROVED
                                 | uncertain
                      +----------v---------+   webhook   +-------+   +-------+
                      |  Escalation Agent  | ----------> |  n8n  |-->| Slack |--> human reviewer
                      +--------------------+             +-------+   +-------+
```

| Agent | Job |
|---|---|
| **Document Intake** | Checks that every required document and profile field is present (individual vs business). |
| **Compliance Check (RAG)** | For each check, retrieves the matching clause from the KYC policy in ChromaDB, applies it, and cites the rule ID and text in the finding. |
| **Risk Scoring** | Converts findings and profile traits (occupation, volume, business account) into a 0-100 score: LOW / MEDIUM / HIGH. |
| **Escalation** | Builds a summarized case (Claude-written if an API key is set) and triggers an n8n workflow that posts to Slack. |

**Decision logic**

- Missing documents → `PENDING_DOCUMENTS`
- Any *hard* violation (minor, sanctions match) → `REJECTED`
- Score LOW and no findings → `APPROVED`
- Everything else → `ESCALATED` to a human

## Run it

```bash
pip install -r requirements.txt

python server.py          # starts the web app and opens http://127.0.0.1:8000
python main.py            # optional: runs the 6 sample applicants in the terminal
pytest -q                 # automated tests
```

The web app has no extra dependencies (it uses Python's built-in web server). No API keys are needed for the demo.
The three status pills at the top of the page show whether the agents run on LangGraph, whether policy search uses
ChromaDB, and whether Slack is connected or in demo mode. Press Ctrl+C in the terminal to stop it.

## Going live (optional)

1. **Slack escalation via n8n:** import `n8n/escalation_workflow.json` into n8n, set your Slack credential and channel ID, activate it, then:
   ```bash
   export N8N_WEBHOOK_URL="https://<your-n8n>/webhook/onboardx-escalation"
   ```
   Without this variable, escalations are saved to `outbox/escalations.jsonl` (dry run).
2. **LLM-written summaries:** `export ANTHROPIC_API_KEY=...` and Claude writes the reviewer summary. Otherwise a template is used.

## Project layout

```
main.py             CLI demo               graph.py         LangGraph flow + routing
web/index.html      the web UI             ui_helpers.py    plain-language results
server.py           web server + API       knowledge_base.py  ChromaDB RAG (+ fallback)
samples.py          6 demo applicants      llm.py           optional Claude summaries
agents/             intake, compliance, risk, escalation
data/kyc_rules.md   KYC policy (the RAG knowledge base)
data/watchlists.json  sanctions / high risk countries (fictional)
n8n/                Slack escalation workflow
tests/              pytest suite
```

## Sample cases in the demo

| Case | Expected outcome |
|---|---|
| Clean applicant | Approved |
| Missing documents | Pending documents |
| Politically exposed person | Escalated |
| 16 year old applicant | Rejected |
| Name mismatch + expired ID + bad PAN + old address | Escalated (risk 90) |
| Name on sanctions list | Rejected |

## Limitations and future work

- The KYC policy and watchlists are fictional and simplified. This is a learning project, not a compliance product.
- Rules are applied deterministically after retrieval. A future version could let an LLM interpret clauses and read real document images (OCR).
- Human reviewer decisions could flow back from Slack to update the case status.
