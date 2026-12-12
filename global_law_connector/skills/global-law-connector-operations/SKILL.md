---
name: global-law-connector-operations
skill_type: skill
domain: connector
description: >-
  Research provisions, corpora and legal change through the read-only proxy
  tools. Use when answering legal-research questions from the served
  jurisdiction tree.
license: MIT
tags: [global-law-connector, operations, connector, legal-research]
tier: repository
metadata:
  author: Knuckles-Team
  version: '0.2.0'
---

# Global Law Connector operations

The connector proxies the self-hosted jurisdiction tree read-only: every tool
answers from the served record, nothing is changed or deleted, and every answer
keeps the upstream citations and caveats. This is a research aid, not legal
advice — point the reader to the official text.

## Procedure

1. Scope first: call `list_jurisdictions` (with an optional `jurisdiction`
   prefix) to see which jurisdictions and bodies of law the served tree holds.
2. Find: call `find_provision` with the question's terms and the jurisdiction
   scope; read the hits with `read_law`.
3. Scan when the question is broad: `search_law` for terms, `list_provisions`
   to page a corpus, `laws_between` for a citation window.
4. Time: `world_on_date` reconstructs the law as of a date; `provision_history`
   and `compare_dates` trace one provision; `who_wrote` attributes it.
5. Change: `upcoming_changes` and `changes_between` report what changed, when,
   and where.
6. Answer with the upstream citations, caveats and the served tree commit.
   Nothing found means nothing in the record searched — never that the law is
   silent.

## Refusals

- `QUEUE_FULL`: the call queue is at its depth bound. Retry; the call was
  refused, not dropped.
- `CALL_TIMEOUT`: the child did not answer within the per-call budget. Retry;
  the upstream's own caps stay under the budget.
- A refusal from the upstream (for example unknown arguments) passes through
  unedited; report it as the upstream states it.
