# Sample Cases — Reviewer Examples

Three anonymised District Court fact patterns the Anthropic reviewer can use to invoke the connector's tools and exercise the drafting pipeline.

All party names are placeholders. No real client data appears here.

---

## Example 1 — Specific Relief suit (Maharashtra)

**Prompt to use in Claude Desktop chat:**

> *"Draft a Specific Relief suit for specific performance against [DEFENDANT] before the Civil Judge Sr. Div. at Pune (Maharashtra). Sale agreement dated 2025-08-15 for residential property at [PROPERTY-X] for ₹[SUM-A]. Plaintiff paid earnest of ₹[SUM-B]; defendant refusing execution since 2025-12-01 demanding extra ₹[SUM-C]. Plaintiff ready and willing throughout. Court-fee per Maharashtra slab. Prayer: specific performance + alternative relief of refund with interest + costs."*

**Expected tool sequence (per `get_agent_instructions()`):**
1. `get_agent_instructions()` → retrieves the full orchestration script
2. `create_case_folder("specific-relief-suit")` → creates the timestamped case folder (`case_folder`)
3. `save_artifact(case_folder, "inputs/source-document.txt", ...)` → saves user inputs (if attachments supplied)
4. `get_case_type_format("specific-relief-suit")` + `get_pleading_base()` + `get_state_exemplar("maharashtra")` → retrieves the SR Act 1963 template, District skeleton, and Maharashtra conventions
5. `get_agent_instructions("reader")` → `save_artifact(case_folder, "case-facts.md", ...)`
6. `get_agent_instructions("format")` → `save_artifact(case_folder, "format-shell.md", ...)`
7. `get_agent_instructions("drafter")` → `save_artifact(case_folder, "draft-v1.md", ...)` + `save_draft_as_docx(..., f"{case_folder}/draft-v1.docx")`
8. `get_agent_instructions("verifier")` → `save_artifact(case_folder, "verification-report.md", ...)`
9. `get_agent_instructions("refiner")` → `save_artifact(case_folder, "draft-v2.md", ...)` + `save_draft_as_docx(..., f"{case_folder}/draft-v2.docx")`
10. `get_agent_instructions("overseer")` → `save_artifact(case_folder, "opposing-notes.md", ...)` + `save_artifact(case_folder, "final-draft.md", ...)` + `save_draft_as_docx(..., f"{case_folder}/final-draft.docx")`

---

## Example 2 — BNSS criminal complaint (Karnataka)

**Prompt to use in Claude Desktop chat:**

> *"Draft a BNSS criminal complaint before the Chief Judicial Magistrate at Bengaluru (Karnataka) against [ACCUSED] for cheating under Section 318 BNSS 2023. Complainant transferred ₹[SUM-X] on 2025-09-10 pursuant to investment promise; accused refused refund and absconded since 2025-11. Five-paragraph factual matrix with documentary trail. Prayer for cognisance + summons + Section 223 BNSS pre-cognisance inquiry direction."*

**Expected tool sequence (per `get_agent_instructions()`):**
1. `get_agent_instructions()` → retrieves the full orchestration script
2. `create_case_folder("criminal-complaint")` → creates the timestamped case folder (`case_folder`)
3. `save_artifact(case_folder, "inputs/source-document.txt", ...)` → saves user inputs (if attachments supplied)
4. `get_case_type_format("criminal-complaint")` + `get_pleading_base()` + `get_state_exemplar("karnataka")` → retrieves the BNSS 2023 complaint template, District skeleton, and Karnataka conventions
5. `get_agent_instructions("reader")` → `save_artifact(case_folder, "case-facts.md", ...)`
6. `get_agent_instructions("format")` → `save_artifact(case_folder, "format-shell.md", ...)`
7. `get_agent_instructions("drafter")` → `save_artifact(case_folder, "draft-v1.md", ...)` + `save_draft_as_docx(..., f"{case_folder}/draft-v1.docx")`
8. `get_agent_instructions("verifier")` → `save_artifact(case_folder, "verification-report.md", ...)`
9. `get_agent_instructions("refiner")` → `save_artifact(case_folder, "draft-v2.md", ...)` + `save_draft_as_docx(..., f"{case_folder}/draft-v2.docx")`
10. `get_agent_instructions("overseer")` → `save_artifact(case_folder, "opposing-notes.md", ...)` + `save_artifact(case_folder, "final-draft.md", ...)` + `save_draft_as_docx(..., f"{case_folder}/final-draft.docx")`

---

## Example 3 — Regular bail under BNSS Section 480 (Delhi)

**Prompt to use in Claude Desktop chat:**

> *"Draft a regular bail application under BNSS Section 480 for [ACCUSED] in custody at Tihar Jail (Delhi) since 2025-12-15, arrested in FIR No. [FIR-N] under Sections 318 + 316 BNSS. Accused has clean antecedent record, permanent Delhi resident with verifiable address, willing to abide by any conditions. Chargesheet not yet filed (45 days completed). Co-accused [CO-A] already on bail by Sessions Court order dated 2026-01-10. Parity ground available."*

**Expected tool sequence (per `get_agent_instructions()`):**
1. `get_agent_instructions()` → retrieves the full orchestration script
2. `create_case_folder("bail")` → creates the timestamped case folder (`case_folder`)
3. `save_artifact(case_folder, "inputs/source-document.txt", ...)` → saves user inputs (if attachments supplied)
4. `get_case_type_format("bail")` + `get_pleading_base()` + `get_state_exemplar("delhi")` → retrieves the BNSS bail template, District skeleton, and Delhi conventions
5. `get_agent_instructions("reader")` → `save_artifact(case_folder, "case-facts.md", ...)`
6. `get_agent_instructions("format")` → `save_artifact(case_folder, "format-shell.md", ...)`
7. `get_agent_instructions("drafter")` → `save_artifact(case_folder, "draft-v1.md", ...)` + `save_draft_as_docx(..., f"{case_folder}/draft-v1.docx")`
8. `get_agent_instructions("verifier")` → `save_artifact(case_folder, "verification-report.md", ...)`
9. `get_agent_instructions("refiner")` → `save_artifact(case_folder, "draft-v2.md", ...)` + `save_draft_as_docx(..., f"{case_folder}/draft-v2.docx")`
10. `get_agent_instructions("overseer")` → `save_artifact(case_folder, "opposing-notes.md", ...)` + `save_artifact(case_folder, "final-draft.md", ...)` + `save_draft_as_docx(..., f"{case_folder}/final-draft.docx")`

---

## Notes for the reviewer

- These examples use placeholder party names (`[ACCUSED]`, `[DEFENDANT]`, `[CO-A]`, `[SUM-X]`, `[PROPERTY-X]`, `[FIR-N]`, etc.) — no real client data.
- The connector does not require any external API keys or accounts.
- The `read_case_folder(path)` tool is optional and only used when the user has prepared a case-files folder on their machine.
- The `save_draft_as_docx` tool requires `pandoc` to be installed on the user's machine.
- **Data handling:** Case documents loaded into the chat are sent to the AI model you use (Claude or Gemini), which sees real names, numbers, and figures. Any `[Placeholder]` labels in `case-facts.md` are a drafting aid, **not** a privacy control. If confidentiality requires it, remove or mask client identifiers before loading documents (you may optionally use the separate `pseudonymisation-gateway` repository by hand as a manual step).
- The 16 State exemplars are bundled in `state-config/exemplars/` — invoking `list_states()` returns the available identifiers.

---

## Synthetic case folder for Anthropic reviewer

A fully-fictional, pre-masked case folder is bundled at:

`SAMPLE-CASES/synthetic-specific-relief-suit-pune/`

It contains 3 source documents (.docx) plus a `case-facts-background.md` narrative.

**To exercise the pipeline end-to-end**, point `read_case_folder(path)` at this folder and follow the orchestration script returned by `get_agent_instructions()`. The Reader stage will extract facts, the Format stage will load the case-type SKILL.md template, and the remaining four agents (Drafter → Verifier → Refiner → Overseer) will produce `final-draft.docx`.

All identifiers in the bundled documents are fictional `[Placeholder]` labels used as a drafting aid. The connector does **not** run automatic pseudonymisation or local re-substitution; any unmasked text loaded by a user is seen by the AI model (Claude or Gemini), so real client identifiers should be masked manually beforehand (or via the separate `pseudonymisation-gateway` repository) when confidentiality requires it.

