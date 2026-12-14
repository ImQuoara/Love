# QUOARA Maze — video sales research engine

A **read-only, no-paid-API** prototype that scans public Google News RSS searches for possible video-production buyer signals, ranks them with a transparent heuristic, and creates reviewable reports. It is intentionally separate from QuoaraAI and unrelated projects.

**Important:** RSS mentions are only *unverified leads*. A strong score is not proof of an active job, a verified buyer, a budget, an email address, or revenue. No messages are sent, no purchases occur, and no account credentials are required. Google News coverage is incomplete and subject to availability.

## Run on a computer (Python 3.11+)

```bash
python maze.py --config sources.json --out reports
python -m unittest discover -s tests -v
```

The outputs are `reports/report.md`, `reports/candidates.csv`, and `reports/run.json`. The scheduled GitHub Action uploads these as private-to-repository-access workflow artifacts, though this **repository itself is currently public** and workflow artifacts may be accessible to people with appropriate permissions. Do not enter personal data, customer lists, passwords, business emails, or private portfolio links in this repository or its action logs.

## Automation

The `QUOARA Maze Scan` workflow executes once daily at **17:15 UTC**, and supports manual runs from the Actions tab. It requires no secrets, uses the Python standard library for discovery, and does not send outreach. GitHub Actions usage may count toward your plan's free allocation and can incur charges if account limits/settings permit; monitor usage before enabling more frequent runs.

## Decision process

1. Monitor public signals across **multiple kinds of buyers**, not just video-editor jobs. This starter feed focuses on explicit editor demand; add launch/event/agency sources as separately validated connectors later.
2. Flag dated candidate posts using terms and recency (heuristic, not predictive probability).
3. Verify original buyer, budget, contact method, portfolio accessibility and duplicate outreach independently.
4. Draft a tailored offer and obtain authorization before any message or commitment.
5. Track **received payments**, not projected contract value, as actual revenue.

## Limitations and future expansion

- Public news RSS often misses direct job listings and can return commentary, so leads require manual review.
- Some RSS requests may fail or be blocked; failures appear in the report rather than being treated as zero market demand.
- No authenticated marketplace access, email sending, website scraping, Supabase integration, or persistent server is implemented.
- A private repository is recommended before adding nonpublic CRM data or credentials.

## Starter offer for manual adaptation

> Hello — I saw your [verified current video need]. QUOARA can deliver short promotional edits or AI-assisted video content using an existing portfolio of sample work. My short vertical promo packages start at C$95, subject to scope and review requirements. Would it be useful if I sent a relevant example and a fixed-scope proposal?

Only send after verifying recipient, project fit, pricing, permission, and portfolio access. No mass outreach.
