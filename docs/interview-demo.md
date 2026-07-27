# Three-Minute Interview Demo

## 1. Business Problem - 30 seconds

"A media buyer cannot safely inspect every campaign every hour. This read-only agent standardizes
the first review: calculate performance, retrieve the operating playbook, classify the campaign,
and show the evidence without changing Meta Ads."

## 2. Portfolio Monitor - 45 seconds

1. Open the sample portfolio.
2. Point out spend, leads, CPL, CTR, and campaigns requiring human review.
3. Show that the table includes Scale, Monitor, and Pause Review paths.
4. Select `Shah Alam Retargeting` to show the zero-lead critical case.

## 3. Agent Logic - 45 seconds

1. Open `Agent logic`.
2. Explain the nodes: validation, metrics, retrieval, rules, approval gate, notification.
3. Show that critical and scale decisions route through `human_approval_gate`.
4. Point out that the Telegram message is a preview and is not sent automatically.

## 4. RAG and LLM Boundary - 30 seconds

1. Open `RAG evidence`.
2. Expand one retrieved playbook and the grounded LangChain prompt.
3. Explain that Gemini is optional and only explains the deterministic decision.
4. State that an LLM outage does not stop core monitoring.

## 5. Production Evidence - 30 seconds

1. Open `Run history` to show SQLite persistence and export.
2. Open `Architecture` to show the safety contract and LangSmith status.
3. Mention CI, 44+ tests, code evaluations, Docker, and Streamlit deployment.

## Likely Questions

**Why not let the LLM decide?**  Metrics and business thresholds require reproducibility and audit.
The LLM is useful for communication, not for changing facts or safety policy.

**Why lexical RAG?**  The knowledge base is small, retrieval is explainable, and there is no
embedding cost. Vector retrieval becomes useful as the playbook corpus grows.

**What changes for production?**  Read-only Meta API ingestion, PostgreSQL, authentication,
scheduling, live Telegram delivery, vector retrieval, and evaluated production prompts.

**Can it pause a campaign?**  No. The current contract is monitoring and recommendation only.
