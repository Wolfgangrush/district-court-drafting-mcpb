<div align="center">

<img src="docs/banner.png" width="820"/>

**A local-first drafting connector for India's District Courts — Sessions, Civil Judge, and Magistrate.**

Visit the live site: [wolfgangrush.github.io](https://wolfgangrush.github.io)

</div>

<div align="center">

![License](https://img.shields.io/badge/license-MIT-green.svg)
![Type](https://img.shields.io/badge/type-MCPB%20connector-8A2BE2)
![Jurisdiction](https://img.shields.io/badge/jurisdiction-India-FF9933)
![Courts](https://img.shields.io/badge/courts-Sessions%20%C2%B7%20Civil%20Judge%20%C2%B7%20Magistrate-blue)

</div>


# wolfgang_rush — District Court Drafting

**MCPB Desktop Extension** for drafting pleadings before District Courts across India.

State-config-aware: 16 State exemplars covering ~25 grouped jurisdictions. Designed for Indian advocates using **Claude Desktop App**. Local-execution. Zero data collection.

> *Also available as a Claude Code Plugin (for developers using the Claude Code CLI):*
> *[github.com/Wolfgangrush/district-court-drafting-litigation](https://github.com/Wolfgangrush/district-court-drafting-litigation)*

---

## What this connector does

Exposes the wolfgang_rush six-agent District drafting pipeline as MCP tools that Claude can orchestrate from a Claude Desktop chat. Drafts the following case types:

### Civil-side

| Case type | Statutory anchor |
|---|---|
| Specific Relief suit | Specific Relief Act 1963 |
| Plaint + Written Statement | CPC 1908 Order 6, 7, 8 |
| Petition | CPC / local rules |
| Application (interlocutory) | CPC Order 39 / Order 1 / Order 41 |
| Pleadings (generic) | CPC Order 6 |

### Criminal-side

| Case type | Statutory anchor |
|---|---|
| Criminal complaint | BNSS 2023 (replacing CrPC 1973) |
| Criminal revision | BNSS / Sessions / District Judge revisional jurisdiction |
| Bail application | BNSS Section 480 / 483 |
| Anticipatory bail | BNSS Section 482 |
| BNSS 313 / 351 statement | BNSS 2023 |

### State exemplars (16 grouped jurisdictions)

`andhra-pradesh-telangana` · `bihar-jharkhand` · `delhi` · `gujarat` · `jammu-kashmir-ladakh` · `karnataka` · `kerala` · `madhya-pradesh-chhattisgarh` · `maharashtra` · `north-east-states` · `odisha` · `punjab-haryana-chandigarh` · `rajasthan` · `tamil-nadu` · `uttar-pradesh-uttarakhand` · `west-bengal`

Each exemplar captures local Civil Manual conventions, Court-Fees Act values, Vakalatnama format, and language requirements.

---

## Install

1. Open **Claude Desktop App**
2. **Settings → Extensions → Install Extension**
3. Select `wolfgang-district-court-drafting.mcpb`
4. Enable the extension
5. Start a new chat

## System requirements

- macOS, Windows, or Linux with Claude Desktop App ≥ 0.10.0
- Python ≥ 3.10 (Claude Desktop App bundles uv runtime automatically)
- **`pandoc`** for `.docx` output (`brew install pandoc` on macOS · `apt-get install pandoc` on Linux · download from pandoc.org on Windows)
- **`pdftotext`** for PDF reading (`brew install poppler` on macOS · `apt-get install poppler-utils` on Linux)

## Usage

In a Claude Desktop chat, describe what you want to draft and specify the State. Claude will discover and call the connector's tools as needed.

Example prompts:

- *"Draft a Specific Relief suit for specific performance against [DEFENDANT] in Maharashtra. Sale agreement dated 2025-08-15 for ₹[SUM-X], defendant refusing execution since 2025-12. Plaintiff ready and willing. Court-fee for Maharashtra slab."*
- *"Draft a BNSS criminal complaint against [ACCUSED] for cheating under Section 318 BNSS in Karnataka, with five-paragraph factual matrix and prayer for cognisance."*
- *"Draft a regular bail application under BNSS Section 480 for [ACCUSED] arrested under Section 318 BNSS, in custody for 45 days, no prior conviction."*

## Tools

| Tool | Purpose |
|---|---|
| `list_case_types` | Discover the 10 available District Court case types |
| `get_case_type_format` | Retrieve the drafting template for a case type |
| `get_agent_instructions` | Retrieve instructions for a stage in the six-agent pipeline |
| `get_pleading_base` | Retrieve the universal District pleading skeleton |
| `list_states` | Discover the 16 State exemplars bundled |
| `get_state_exemplar` | Retrieve State-specific Civil Manual + Court-Fees Act content |
| `read_case_folder` | Read files in a case folder for fact extraction |
| `create_case_folder` | Create a timestamped case folder with `inputs/` subfolder |
| `save_artifact` | Save pipeline markdown artifacts (and `inputs/` text files) |
| `save_draft_as_docx` | Render markdown as filing-grade .docx |

## Privacy

This connector collects **zero** user data for the publisher (wolfgang_rush), and its MCP server runs locally on your machine with no publisher-operated remote server.

**Important:** The case documents you load are sent to the AI model you use (Claude or Gemini), and the model sees real names, numbers, and figures. This connector does **not** perform automatic local pseudonymisation or re-substitution. Any `[Placeholder]` labels in `case-facts.md` are a **drafting aid, not a privacy control**. If confidentiality requires it, remove or mask client identifiers before loading documents (you can optionally use the separate `pseudonymisation-gateway` repository by hand as a manual step).

Canonical privacy policy: **<https://wolfgangrush.github.io/privacy/>**

## Confidentiality and professional privilege

Case-folder contents passed to this connector may include material attracting attorney-client privilege under **Section 132 of the Bharatiya Sakshya Adhiniyam 2023** / **Section 126 of the Indian Evidence Act 1872**. Because unmasked documents loaded into the chat are processed by your AI model provider, the user remains professionally responsible for client confidentiality and privilege consistent with Bar Council of India rules and client-engagement terms.


## Architecture · how the six agents work

This connector coordinates a strict six-agent pipeline using local MCP file tools and your AI model:

| Agent | What it does | Output |
|---|---|---|
| **Reader** | Reads every input document. Extracts facts with per-document audit log. Supports `[Placeholder]` labels as a drafting aid (not a privacy control — see below). Flags missing statute PDFs or incomplete property schedules. | `case-facts.md` |
| **Format** | Loads the case-type-specific skill + State exemplar + pleading base. Maps Reader's facts into the format shell. | `format-shell.md` |
| **Drafter** | Writes the first complete draft — Cause Title, Statutory Opening, Synopsis, Statement of Facts, Grounds, Prayer, Verification, Counsel Block, Index, Annexure List. | `draft-v1.md` + `draft-v1.docx` |
| **Verifier** | Anti-hallucination firewall. Compares draft-v1 against case-facts.md fact-by-fact. Flags hallucinated dates, fabricated citations, unsupported assertions, orphan annexure markers, missing factual basis. | `verification-report.md` |
| **Refiner** | Applies every Verifier flag. Polishes language to formal Indian pleading register. Enforces Registry formatting. Strips AI-style markers. | `draft-v2.md` + `draft-v2.docx` |
| **Overseer** | Reads draft-v2 with opposing-counsel lens. Finds weak prayers, contradictory facts, attackable defects, missing limbs of argument. Suggests hardening. | `opposing-notes.md` + `final-draft.md` + `final-draft.docx` |

The pipeline is **forced by the connector itself** — the `get_agent_instructions()` tool is the mandatory first call when you ask for a draft and returns the full orchestration script that names every agent's tool call. The Drafter cannot legitimately produce final output without the Reader having saved `case-facts.md` first. The `save_artifact` tool's allow-list rejects standalone python-docx or JavaScript generator scripts.

→ **Full pipeline architecture: [wolfgangrush.github.io/mcpb/agents/](https://wolfgangrush.github.io/mcpb/agents/)**

## Drafting placeholders vs. manual pseudonymisation

This connector does **not** run a pseudonymisation gateway or local re-substitution. **The case documents you load are sent to the AI model you use (Claude or Gemini), and the model sees real names, numbers, and figures.**

When `case-facts.md` uses structural labels such as `[Petitioner-A]`, `[Respondent-B]`, `[Address-Placeholder]`, `[PAN-Placeholder]`, `[Crime-No-Placeholder]`, or `[Amount-Placeholder]`, those `[Placeholder]` labels are a **drafting aid only, NOT a privacy control**.

If confidentiality or client instructions require masking identifying details before AI processing, remove or mask client identifiers before loading documents into the conversation. As an optional manual step, you can use the separate **`pseudonymisation-gateway`** repository by hand before loading files here.

## ⚖️ DPDP Act 2023 — what this means for you

**Publisher position.** wolfgang_rush, in its capacity as software publisher, is **neither a Data Fiduciary nor a Data Processor** under the DPDP Act 2023 in respect of this connector. The MCP server runs locally on your machine with no wolfgang_rush server, no telemetry, and no API endpoint controlled by the publisher. Section 2(i) requires "determining purpose and means of processing" — wolfgang_rush determines neither.

**User position.** You — the advocate using this connector — are the **Data Fiduciary** for your own client's personal data. This was true before installing the connector and remains true after. Your obligations under Sections 4, 5, 6, 8, 9, 11, 13 of the DPDP Act 2023 continue independent of this connector.

**What the connector helps with.** The Reader's per-document audit log supports data accuracy (Section 8(8)). Because this connector does not automatically pseudonymise data before sending prompts to your AI model, you should manually remove or mask client identifiers (or optionally use the separate `pseudonymisation-gateway` repository by hand) whenever your Section 8(5) safeguards require it. The Section 17(2)(a) exemption ("personal data processed for the purposes of any legal proceeding") covers much everyday advocate processing.

**What the connector does not do.** It does not, by itself, satisfy any DPDP notice / consent / grievance-redressal obligation, nor does it block data from reaching your chosen AI model provider (Claude or Gemini) — that processing is governed by your AI provider's own terms.

→ **Full DPDP applicability analysis: [wolfgangrush.github.io/mcpb/dpdp/](https://wolfgangrush.github.io/mcpb/dpdp/)**

## Multilingual install guides

[हिन्दी](https://wolfgangrush.github.io/mcpb/hi/) · [मराठी](https://wolfgangrush.github.io/mcpb/mr/) · [தமிழ்](https://wolfgangrush.github.io/mcpb/ta/) · [తెలుగు](https://wolfgangrush.github.io/mcpb/te/) · [বাংলা](https://wolfgangrush.github.io/mcpb/bn/) · [ગુજરાતી](https://wolfgangrush.github.io/mcpb/gu/) · [ಕನ್ನಡ](https://wolfgangrush.github.io/mcpb/kn/) · [ਪੰਜਾਬੀ](https://wolfgangrush.github.io/mcpb/pa/) · [മലയാളം](https://wolfgangrush.github.io/mcpb/ml/) · [اردو](https://wolfgangrush.github.io/mcpb/ur/)

## ⚠️ AI verification disclaimer · Data handling notice

> **⚠️ AI can make mistakes — please verify the information before filing.**
> Every draft produced by this connector is a STARTING POINT. The Verifier
> agent runs an anti-hallucination firewall and the Overseer agent runs an
> opposing-counsel review, but neither replaces an advocate's independent
> verification of statutory references, citation accuracy, factual fidelity,
> and Registry-formatting compliance with the user's District / Trial Court.
> The advocate filing the pleading remains responsible for the contents.
>
> **Data handling notice:** Case documents you load are sent to the AI model
> you use (Claude or Gemini), which sees real names, numbers, and figures.
> `[Placeholder]` labels in `case-facts.md` are a drafting aid, **not** a
> privacy control. Remove or mask client identifiers before loading documents
> if confidentiality requires it (you may optionally use the separate
> `pseudonymisation-gateway` repository by hand as a manual step).

## License

MIT. See LICENSE.

## Publisher

**wolfgang_rush** — independent open-source legal-tech publisher. Contact: wolfgangrush@gmail.com

## Source

<https://github.com/Wolfgangrush/district-court-drafting-mcpb>

## Sample cases

See `SAMPLE-CASES/` for three inline example prompts and one bundled synthetic case folder (`SAMPLE-CASES/synthetic-specific-relief-suit-pune/`) that the reviewer can use to invoke the tools.
