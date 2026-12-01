---
name: _drafting_common
description: Shared reference for all District Court drafting skills in this connector. Holds the enforcement rules, architecture constraints, District Court AI-use risk context, and standard District Court formatting conventions. NOT invoked directly — retrieved via get_pleading_base() (from skills/_drafting_common/SKILL.md).
allowed-tools: []
---

# Shared Drafting Common — Rules & Constraints (District Courts of India)

This file is referenced from every drafting skill in the `district-court-drafting` plugin. It is NOT invoked on its own.

## THE ENFORCEMENT RULES (non-negotiable)

1. **No external-memory MCP tools in drafting skills.** Drafting skill `allowed-tools:` lists MUST exclude any external-memory, vault, or cloud-sync MCP tool. A drafting skill operates strictly on the case folder.

2. **Case-folder scoping.** Every drafting skill auto-fires only when the user is working inside a case folder. No hardcoded case path in the plugin.

3. **Per-case CLAUDE.md is OPT-IN, self-contained.** Case context only — parties, court (the specific District Judge / Civil Judge Senior Division / Junior Division / Additional District Judge / Civil Court of Small Causes / etc.), key dates, advocate name and Bar Council enrolment number, court-fee paid status.

4. **Drafting skills do not interact with any general note-taking / archive skill.** Out of scope; hygiene recommendation only.

5. **External diary / project tracker** should reference cases by code or pattern only — never by quoting draft text or party names verbatim.

6. **🔴 LAYER 2 IS APPEND-ONLY FROM SKILL/AGENT SIDE.**
   - Skills/agents may: READ existing files in case folder, WRITE new draft files, EDIT files they themselves created in this session
   - Skills/agents may NOT: rm, mv, rmdir, trash, rename, delete, overwrite-without-versioning
   - Enforcement recommendations: `allowed-tools:` whitelist excludes destructive Bash patterns; user-side hooks block destructive operations on case-folder paths

6.1. **🔴 WORKING-COPY RULE — never operate on originals.**
   Conversion / extraction / transformation of any existing case file is performed only on a copy under `<case-folder>/_working-copies/<case-name>/`. The original file is never opened-for-write.

## LOCKED CONSTRAINTS (District Court AI-use risk)

> Indian Courts have publicly cautioned advocates against AI-generated content with fabricated citations or unverified facts. District-Court matters are the highest-volume practice surface; a single fabricated FIR number, fabricated property survey number, fabricated date, or fabricated citation can be disastrous for the underlying matter.

These rules apply to every drafting agent:

- **NO internet for facts.** No WebSearch, no WebFetch for case content or for citations.
- **Statutes available from training data:** Constitution of India, Code of Civil Procedure 1908, Specific Relief Act 1963, Indian Contract Act 1872, Transfer of Property Act 1882, Indian Succession Act 1925, Indian Penal Code 1860 / Bharatiya Nyaya Sanhita 2023, Code of Criminal Procedure 1973 / Bharatiya Nagarik Suraksha Sanhita 2023, Indian Evidence Act 1872 / Bharatiya Sakshya Adhiniyam 2023, Limitation Act 1963, Court-Fees Act 1870, Suits Valuation Act 1887. **All other statutes** (e.g., Hindu Marriage Act, Hindu Succession Act, Muslim Personal Law, Christian Marriage Act, Special Marriage Act, Family Courts Act, POCSO, NDPS, IT Act, Arbitration and Conciliation Act, Negotiable Instruments Act for Section 138 specifically, Consumer Protection Act, MV Act, GST Acts, Income Tax Act, RERA, IBC, and so on) must be supplied by the user as PDF before they can be cited. The Reader agent halts the pipeline if any required statute is missing.

- **State-specific instruments are user-supplied.** Each State has its own Court-Fees Schedule (often amended), its own Civil Manual, its own Criminal Manual, its own Vakalatnama format, and its own Court Rules made under Section 122 / Section 482 of the relevant Code. These are NOT in training data; the user supplies the State-specific PDFs.

- **Case citations — strict.** Every case citation in the output must trace to a citation supplied in the user's case folder (`citations.md`). The Drafter never generates a case name + citation pair from memory. Where a ground requires support and no user-supplied citation matches, the Drafter writes a `[CITATION NEEDED: <legal proposition>]` placeholder and the Verifier flags it.

- **File-based pipeline.** Each agent writes its output to a file → next agent reads. Auditable chain of custody.

- **Triple-verify.** Verifier + Refiner + Overseer = 3 independent passes before the draft is shown to the user.

- **Final draft must be indistinguishable from an advocate-authored pleading.** No AI-style markers, no bullet-list dumps where prose is expected, no markdown formatting in the .docx body, no first-person AI framing.

- **The user remains the responsible advocate.** The plugin is a drafting aid; every draft must be reviewed before filing. The advocate's signature on the pleading is the advocate's responsibility.

## DISTRICT COURT FORMATTING CONVENTIONS

These conventions reflect the standard practice of District Courts across India as governed by the CPC (civil) and BNSS (criminal), supplemented by State-specific Civil Manuals and Criminal Manuals. No template in this plugin reflects any specific client matter; all conventions are public procedural knowledge.

### Civil-side conventions (CPC-governed)

- **Court header:** `IN THE COURT OF [JUDICIAL OFFICER DESIGNATION per state-config.md Section 2] AT [PLACE], DISTRICT [DISTRICT NAME]` — the JUDICIAL OFFICER DESIGNATION value varies by State and is sourced from `get_state_exemplar(state)` (or `<case-folder>/state-config.md` if supplied). Examples by State: `THE CIVIL JUDGE, SENIOR DIVISION` (Maharashtra/UP/Bengal-style); `THE SUBORDINATE JUDGE` (Tamil Nadu); `THE SUB COURT` (Kerala); `THE SENIOR CIVIL JUDGE` (Karnataka/AP/TG/Rajasthan/Delhi); `THE SUB JUDGE` (Bihar/Jharkhand/Punjab/Haryana); `THE CIVIL JUDGE CLASS I` (MP/Chhattisgarh). See `get_state_exemplar(state)` (`state-config/exemplars/`) for the validated per-State court designation taxonomy.
- **Case number line:** `[SUIT / REGULAR CIVIL SUIT / SPECIAL CIVIL SUIT / MISCELLANEOUS CIVIL APPLICATION] NO. _____ OF [YEAR]`
- **Parties separator:** `...VERSUS...` (preferred) or `///VERSUS///` (acceptable in some State practices)
- **Section heads:** Title Case bold (e.g., `Statement of Facts`, `Particulars of Claim`, `Cause of Action`, `Limitation`, `Court-Fee`, `Jurisdiction`, `Verification`)
- **Salutation opener:** `The Plaintiff above-named most humbly and respectfully begs to submit as under:`
- **Inline annexure marker (District):** `...a copy whereof is filed herewith and marked as EXHIBIT [A / B / C ...]`
  *(Note: Some States use the "ANNEXURE-A" convention; user-controlled via `format-from-user.md`. Default is `EXHIBIT [letter]`.)*
- **Schedule of Property block:** mandatory for any suit involving immovable property — placed at the end of the plaint with boundary description (N / S / E / W), survey number, area, sub-division, mutation entries (where applicable).
- **Court-Fee block:** mandatory — states the value of suit, the court-fee paid, the schedule of the State Court-Fees Act under which the fee is paid.
- **Limitation block:** mandatory — states the cause of action date(s) and the applicable Article of the Limitation Act 1963 Schedule.
- **Jurisdiction block:** mandatory — states the territorial and pecuniary basis for the chosen forum.
- **Verification block:** verbatim per CPC Order VI Rule 15, with separate sub-blocks for paragraphs based on personal knowledge and paragraphs based on information believed to be true.
- **Advocate's signature block:**
  ```
  PLACE: [Place]                              ([NAME], Advocate)
  DATE: <DD.MM.YYYY>                          [Bar Council Enrolment No.]
                                              ADVOCATE FOR THE PLAINTIFF
  ```
- **Vakalatnama (separate document):** mandatory · State-specific format · stamped per State Stamp Schedule.

### Criminal-side conventions (BNSS-governed, shipping v0.2.0)

- **Court header:** `IN THE COURT OF [JUDICIAL OFFICER DESIGNATION] AT [PLACE]` (e.g., `IN THE COURT OF THE JUDICIAL MAGISTRATE FIRST CLASS AT [PLACE]`)
- **Case number line:** `[CRIMINAL CASE / COMPLAINT CASE / R.C.C. / S.C.C.] NO. _____ OF [YEAR]`
- **Dual citation discipline:** every reference to CrPC must be paired with BNSS, every IPC reference paired with BNS, every IEA reference paired with BSA. Pattern:
  `Section [N] of the Bharatiya Nagarik Suraksha Sanhita 2023 (corresponding to Section [N] of the Code of Criminal Procedure 1973 — applicable where the offence is registered before 1 July 2024)`

## ANNEXURE MECHANISM (District convention)

Inline marker in Facts → consolidated table at end of pleading. Default convention is `EXHIBIT [letter]` (overridable via `format-from-user.md` to `ANNEXURE-[letter]` for users from States that prefer that style).

```
STATEMENT OF FACTS
- "...the Agreement to Sell dated <DD.MM.YYYY> ... a copy whereof is filed herewith and marked as EXHIBIT A."
- "...the legal notice dated <DD.MM.YYYY> ... EXHIBIT B."
- "...the reply received ... EXHIBIT C."

LIST OF DOCUMENTS / EXHIBITS
| Sr.No | Exhibit | Particulars                            | Date            | Pages |
| 1     | A       | Agreement to Sell dated <DD.MM.YYYY>   | <DD.MM.YYYY>    | <N>   |
| 2     | B       | Legal Notice                            | <DD.MM.YYYY>    | <N>   |
| 3     | C       | Reply to Legal Notice                   | <DD.MM.YYYY>    | <N>   |
```

Drafter MUST keep inline markers and List of Documents in sync. Verifier checks for orphan markers.

## STANDARD PLEADING SECTIONS (in order, all in one .docx)

For every District Court civil pleading, the .docx contains (in this order):

1. Cause Title
2. Parties block (with addresses, ages, occupations — placeholders only)
3. Statement of Facts
4. Particulars of Claim / Cause of Action
5. Jurisdiction
6. Limitation (with the specific Article of Schedule to the Limitation Act 1963)
7. Court-Fee (with the specific Schedule of the State Court-Fees Act)
8. Prayer
9. Verification (per CPC Order VI Rule 15)
10. Place + Date + Advocate signature block + Bar Council Enrolment No.
11. Schedule of Property (where the suit involves immovable property)
12. List of Documents / Exhibits

For District Court criminal pleadings, the structure adjusts per the case-type (Bail Application, Anticipatory Bail Application, Criminal Complaint, Revision, etc.) — see case-type SKILL.md for each.

## OUTPUT FORMAT

- **File type:** `.docx` (so the user can open in Word and apply tracked-changes review)
- **Conversion tool:** `save_draft_as_docx` (pandoc with `reference.docx` and `fix_docx_tables.py`)
- **Output filename convention:** `draft-v1.md` / `draft-v1.docx`, `draft-v2.md` / `draft-v2.docx`, `final-draft.md` / `final-draft.docx` inside `<case-folder>/`
- **NEVER overwrite an earlier stage's draft** (`draft-v1` is preserved when `draft-v2` and `final-draft` are created).

## RECOVERY / AUDIT

The audit chain: `case-facts.md` → `format-shell.md` → `draft-v1.md/docx` → `verification-report.md` → `draft-v2.md/docx` → `opposing-notes.md` → `final-draft.md/docx`. Every file timestamped. Every input listed in `case-facts.md` Section 1. Every fact in the final draft traces to the case folder.


---

## Render Discipline (load-bearing — Drafter must follow)

**`save_draft_as_docx` (pandoc + `reference.docx` + `fix_docx_tables.py`).** The Drafter writes Markdown using the heading discipline below and calls `save_draft_as_docx(markdown_text, output_path)`. Pandoc converts the Markdown to `.docx` using the bundled `reference.docx` at `skills/_district_pleading_base/reference.docx` — configured for District Court conventions (per `FORMATTING.md`):

- **Body (Normal)** — TNR 14pt, 1.5 line spacing, justified, 0.5cm first-line indent
- **Heading 1** — TNR 14pt **bold + centered** (NOT underlined) — for the Court header line and the case-number line
- **Heading 2** — TNR 14pt **bold + centered** (Title Case, unspaced per `FORMATTING.md`) — for section headers (`Statement of Facts`, `Grounds`, `Prayer`, `Index`, `Synopsis`, `List of Exhibits`, `Verification`)
- **Heading 3** — TNR 14pt **bold + UNDERLINED + centered** — for sub-headers (`Jurisdiction, Limitation & Court-Fee`, `Acts & Rules`, `Citations`) and statutory opening (`SUIT FOR SPECIFIC PERFORMANCE UNDER SECTION 10 OF THE SPECIFIC RELIEF ACT, 1963` …)
- **Heading 4** — TNR 14pt **bold + UNDERLINED + left-aligned** — for left-anchored bold-underlined headings (`Most Humbly Sheweth:`)
- **Tables** — `tblLayout = fixed`; first row bold centered; cell margins locked

### Markdown heading mapping

| Markdown | Rendered as | Used for |
|---|---|---|
| `# Heading 1` | Bold centered (no underline) | Court header line; case-number line; cover-page anchors |
| `## Heading 2` | Bold centered (Title Case) | Section headers (`## Statement of Facts`, `## Grounds`, `## Prayer`, `## Index`, `## Synopsis`, `## List of Exhibits`, `## Verification`) |
| `### Heading 3` | Bold centered UNDERLINED | Sub-headers + statutory opening |
| `#### Heading 4` | Bold left UNDERLINED | `#### Most Humbly Sheweth:` |
| Body paragraph | TNR 14pt justified 1.5 spacing 0.5cm first-line indent | Everything else |
| `**Bold inline**` | Bold | Property descriptors / annexure markers / key terms inline within Facts narrative |

### Bold-number paragraph convention

Facts and Grounds paragraphs use **BOLD NUMBERS**: `**1.**`, `**2.**`, `**3.**` followed by a tab + body. Renders as the gold-standard pleading layout.

### Pandoc + Table-Width Fix (automated in `save_draft_as_docx`)

`save_draft_as_docx` automatically runs `pandoc` with `--from=markdown+pipe_tables+raw_tex` and `--reference-doc` pointing to the bundled `reference.docx`, and runs `fix_docx_tables.py` to force column widths on every table — 5-col (Sr.No / Exh / Particulars / Date / Pgs) = 8/8/60/14/10; 4-col = 10/10/65/15; 3-col = 10/75/15; 2-col Dates–Events = 18/82 — and lock first-row bold + centered + vertically-centered cells.

### Cover-page discipline

INDEX, SYNOPSIS, LIST OF EXHIBITS each begin on a new page (`\newpage` in Markdown) and carry ONLY: forum header (`#`) + case-number line (`#`) + short cause-title (Plaintiff/Petitioner short name `...VERSUS...` Defendant/Respondent short name) + section header (`##`) + table + Counsel block. DO NOT repeat the full party address block on cover pages.

### Mandatory six-stage pipeline

All six stages (Reader → Format → Drafter → Verifier → Refiner → Overseer) are **mandatory**. Do NOT skip Verifier or Overseer. After `draft-v1.md` and `draft-v1.docx` are saved, proceed through Verifier (`verification-report.md`), Refiner (`draft-v2.md` + `draft-v2.docx`), and Overseer (`opposing-notes.md` + `final-draft.md` + `final-draft.docx`).

---

## MCPB Artifact-Saving Discipline (every agent must follow)

Every pipeline artifact is saved using the MCP tools (`save_artifact` for `.md` files and `save_draft_as_docx` for `.docx` draft files) — never via Bash or standalone scripts:

| Agent | `.md` output (`save_artifact`) | `.docx` output (`save_draft_as_docx`) |
|---|---|---|
| Reader | `case-facts.md` | — |
| Format | `format-shell.md` | — |
| Drafter | `draft-v1.md` | `draft-v1.docx` |
| Verifier | `verification-report.md` | — |
| Refiner | `draft-v2.md` | `draft-v2.docx` |
| Overseer | `opposing-notes.md` + `final-draft.md` | `final-draft.docx` |
