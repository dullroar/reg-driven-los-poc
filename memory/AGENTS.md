# Memory index

<!-- IMMUTABLE HEADER: do not edit the text above the BEGIN marker. -->

This folder holds memories for agents. Humans read `docs/` instead.

- One memory is one file. Many agents can write at the same time without a lock.
- Each file starts with front matter: `gist: "Read me when: <situation>"`.
- Edit the existing file for a topic. Do not add a second file for the same topic.
- **Do not put PII, secrets, keys, tokens, passwords, personal paths or private host names in a memory**, because Git tracks memory files and they can become public.
- Write in Simplified Technical English (ASD-STE100).
- This file is generated. Run `python3 scripts/build_indexes.py` after any change. Do not edit the list below by hand.

Read the list. Open only the files whose "Read me when" line matches your task.

<!-- BEGIN GENERATED INDEX -->

* [api-documents-stay-current.md](./api-documents-stay-current.md)
  Read me when: you add or change an operation, its path, its roles, its body fields or its summary.
* [audit-transfer-proof.md](./audit-transfer-proof.md)
  Read me when: you update the audit-transfer reader proof, regulatory reporting guide or compliance-file evidence.
* [row-order-and-fixed-ids.md](./row-order-and-fixed-ids.md)
  Read me when: you write a query with ORDER BY, a list shows rows in a new sequence, or an image of a walk changes with no cause.
* [sample-loan.md](./sample-loan.md)
  Read me when: you need an example loan for a document, a test or a demonstration. The sample loan is application A-2026-0002 (John and Mary Smith).

<!-- END GENERATED INDEX -->
