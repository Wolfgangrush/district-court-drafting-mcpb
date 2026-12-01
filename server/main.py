"""wolfgang_rush — District Court Drafting MCPB.

Local-execution MCPB Desktop Extension for District Courts across India.
Exposes the six-agent District drafting pipeline, ten case-type drafting
templates (civil + criminal), and sixteen State exemplars as MCP tools that
Claude can orchestrate from a Claude Desktop chat.

Privacy posture: zero data collection by the publisher (wolfgang_rush). The
MCP server runs locally on your machine, while case documents you load into
the conversation are sent to the AI model you use (Claude or Gemini), which
sees real names, numbers, and figures unless you mask them beforehand.

License: MIT
Source: https://github.com/Wolfgangrush/district-court-drafting-mcpb
Privacy policy: https://wolfgangrush.github.io/privacy/
"""

from __future__ import annotations

import importlib.util
import re
import subprocess
from datetime import datetime
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

DEFAULT_DRAFTS_ROOT = Path.home() / "Downloads" / "Wolfgang-Rush-Drafts"
ALLOWED_ARTIFACT_NAMES = {
    "case-facts.md",
    "format-shell.md",
    "draft-v1.md",
    "verification-report.md",
    "draft-v2.md",
    "opposing-notes.md",
    "final-draft.md",
}
ALLOWED_INPUT_EXTENSIONS = {".md", ".txt"}
MAX_READ_FILES = 100
MAX_READ_TOTAL_BYTES = 10 * 1024 * 1024  # 10 MB extracted text cap
_ACTIVE_CASE_FOLDERS: set[Path] = set()

mcp = FastMCP("wolfgang-district-court-drafting")

BUNDLE_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = BUNDLE_ROOT / "skills"
AGENTS_DIR = BUNDLE_ROOT / "agents"
STATE_CONFIG_DIR = BUNDLE_ROOT / "state-config" / "exemplars"

CASE_TYPES: list[str] = [
    "specific-relief-suit",
    "plaint-ws",
    "petition",
    "application",
    "pleadings",
    "criminal-complaint",
    "criminal-revision",
    "bail",
    "anticipatory-bail",
    "bnss-313-statement",
]

CASE_TYPE_DESCRIPTIONS: dict[str, str] = {
    "specific-relief-suit": "Suit under the Specific Relief Act 1963 — specific performance, injunction, declaration",
    "plaint-ws": "Plaint and Written Statement under CPC 1908 (Order 6, 7, 8)",
    "petition": "Petition before the District Court (generic)",
    "application": "Interlocutory application under CPC Order 39 / Order 1 / Order 41 etc.",
    "pleadings": "General pleadings template",
    "criminal-complaint": "Criminal complaint under BNSS 2023 (replacing CrPC 1973)",
    "criminal-revision": "Criminal revision before the Sessions Court / District Judge",
    "bail": "Bail application under BNSS Section 480 / 483",
    "anticipatory-bail": "Anticipatory bail under BNSS Section 482",
    "bnss-313-statement": "BNSS Section 313 / 351 statement of accused",
}

AGENT_NAMES: list[str] = [
    "reader",
    "format",
    "drafter",
    "verifier",
    "refiner",
    "overseer",
]


def _list_states_internal() -> list[str]:
    """Derive available states from state-config/exemplars/ folder."""
    if not STATE_CONFIG_DIR.exists():
        return []
    return sorted(
        p.stem
        for p in STATE_CONFIG_DIR.iterdir()
        if p.is_file() and p.suffix == ".md"
    )




ACRONYM_TO_CASE_TYPE: dict[str, str] = {
    "ABA": "anticipatory-bail",
    "BA": "bail",
    "CC": "criminal-complaint",
    "CrR": "criminal-revision",
}


FULL_ORCHESTRATION_SCRIPT = """# wolfgang_rush — INDIAN DISTRICT COURTS (SESSIONS / CIVIL JUDGE / MAGISTRATE) DRAFTING · FULL ORCHESTRATION SCRIPT

**YOU MUST execute every step below in order. DO NOT skip steps. DO NOT write
standalone python-docx, JavaScript, or shell scripts to generate output —
invoke the tools listed at each step.**


## STEP 0 PRE-CHECK — CASE-TYPE DISAMBIGUATION (CRITICAL — DO NOT GUESS)

Indian practice uses acronyms / form-references that are NOT phonetic. Read this
table BEFORE picking case_type. The user's ACRONYM or FORM REFERENCE is the
source of truth — DO NOT re-classify based on what the input "looks like."

| User typed | case_type value |
|------------|-----------------|
| **ABA** | `anticipatory-bail` |
| **BA** | `bail` |
| **CC** | `criminal-complaint` (confirm with user if a civil suit / `plaint-ws` was intended) |
| **CrR** | `criminal-revision` |

If the acronym is not in the table above (e.g., `CrA` or `ST`, which are not supported standalone case types in this connector), ask the user to clarify which of the 10 supported `case_types` to use.

## STEP 0 — CREATE THE CASE FOLDER

Call `create_case_folder(case_type)` where `case_type` is one of:
specific-relief-suit, plaint-ws, petition, application, pleadings, criminal-complaint, criminal-revision, bail, anticipatory-bail, bnss-313-statement.

The tool returns `case_folder` — an absolute path. **Use this path in every
subsequent save_artifact and save_draft_as_docx call.**

## STEP 1 — MATERIALIZE THE USER'S INPUT DOCUMENTS

Every source document the user attached to this conversation must be saved to
disk before the Reader can run. For each attachment:

Call `save_artifact(case_folder, "inputs/source-document.txt", <extracted-text>)`

## STEP 2 — LOAD THE CASE-TYPE SKILL

Call `get_case_type_format(case_type)`. Read the returned SKILL.md carefully.

## STEP 3 — LOAD THE PLEADING BASE

Call `get_pleading_base()`. Read the universal skeleton + common drafting
discipline (citation rules, AI-fabricated-citation risk per HC cautions).

## STEP 4 — RUN THE READER AGENT

Call `get_agent_instructions("reader")` to load the Reader persona. The Reader
extracts structured facts into `case-facts.md` (with per-document audit log).
Note: `[Placeholder]` labels in `case-facts.md` are a drafting aid, NOT a
privacy control — any unmasked documents loaded into the chat are seen by the AI
model (Claude or Gemini). Users requiring confidentiality must mask identifiers
beforehand (optionally via the separate `pseudonymisation-gateway` repository).

Save the output via `save_artifact(case_folder, "case-facts.md", <content>)`.

## STEP 5 — RUN THE FORMAT AGENT

Call `get_agent_instructions("format")`. Map `case-facts.md` into the SKILL.md
format shell.

Save via `save_artifact(case_folder, "format-shell.md", <content>)`.

## STEP 6 — RUN THE DRAFTER AGENT

Call `get_agent_instructions("drafter")`. Write the first complete draft using
format-shell.md as scaffold and case-facts.md as ground-truth.

Save markdown via `save_artifact(case_folder, "draft-v1.md", <content>)`. Then
`save_draft_as_docx(<markdown>, f"{case_folder}/draft-v1.docx")`.

## STEP 7 — RUN THE VERIFIER AGENT (ANTI-HALLUCINATION FIREWALL — DO NOT SKIP)

Call `get_agent_instructions("verifier")`. Compare draft-v1.md against
case-facts.md fact-by-fact. Flag every hallucinated date, fabricated citation,
unsupported assertion, orphan annexure marker, missing factual basis.

Save via `save_artifact(case_folder, "verification-report.md", <content>)`.

## STEP 8 — RUN THE REFINER AGENT

Call `get_agent_instructions("refiner")`. Apply every Verifier flag. Polish
language. Enforce Registry formatting.

Save via `save_artifact(case_folder, "draft-v2.md", <content>)` and
`save_draft_as_docx(<markdown>, f"{case_folder}/draft-v2.docx")`.

## STEP 9 — RUN THE OVERSEER AGENT (OPPOSING-COUNSEL LENS — DO NOT SKIP)

Call `get_agent_instructions("overseer")`. Read draft-v2.md with opposing-
counsel lens. Find weak prayers, contradictory facts, attackable defects.

Save via `save_artifact(case_folder, "opposing-notes.md", <content>)`. Then
apply hardening to produce final draft. Save via
`save_artifact(case_folder, "final-draft.md", <content>)` and
`save_draft_as_docx(<markdown>, f"{case_folder}/final-draft.docx")`.

## STEP 10 — REPORT TO THE USER

Return the absolute path to `final-draft.docx` and a one-paragraph summary.

---

**FALSIFICATION CHECK:** the case folder must contain at minimum:
1. case-facts.md
2. format-shell.md
3. draft-v1.docx (or draft-v1.md)
4. verification-report.md
5. draft-v2.docx (or draft-v2.md)
6. final-draft.docx

If any are missing, return to the matching STEP and produce it.

**REMINDER:** YOU MUST NOT write a standalone python-docx generator, a
JavaScript script, or any one-shot drafting program. The MCPB exposes every
required tool. Use them.
"""

@mcp.tool(annotations=ToolAnnotations(title="List Available Case Types", readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))
def list_case_types() -> dict:
    """List all case types this connector can draft.

    Returns a dict with the list of case types, a short description of each,
    AND an acronym disambiguation map (Indian advocacy acronyms / Form
    references / statutory section references -> case_type).

    CRITICAL: the user's acronym IS the source of truth for case_type
    classification. Do not infer case_type from input-document content.
    """
    return {
        "case_types": CASE_TYPES,
        "descriptions": CASE_TYPE_DESCRIPTIONS,
        "acronym_to_case_type": ACRONYM_TO_CASE_TYPE,
        "note": "Call get_case_type_format(case_type) for the full drafting skill.",
    }


@mcp.tool(annotations=ToolAnnotations(title="Get Case Type Drafting Format", readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))
def get_case_type_format(case_type: str) -> str:
    """Get the drafting format SKILL.md for a given case type.

    Returns the full SKILL.md content for the case type, including statutory
    anchors, format placeholders, and the drafting checklist. Also appends
    format-from-user.md if present in the same skill folder.

    Args:
        case_type: One of the slugs returned by list_case_types().
    """
    if case_type not in CASE_TYPES:
        return (
            f"Error: unknown case_type '{case_type}'. "
            f"Available: {', '.join(CASE_TYPES)}. "
            "Call list_case_types() for descriptions."
        )

    skill_dir = SKILLS_DIR / f"{case_type}-draft"
    skill_md = skill_dir / "SKILL.md"
    format_from_user = skill_dir / "format-from-user.md"

    if not skill_md.exists():
        return f"Error: skill file not found for case_type '{case_type}'."

    parts = ["# Case-type skill: " + case_type, "", skill_md.read_text(encoding="utf-8")]
    if format_from_user.exists():
        parts.extend(
            [
                "",
                "---",
                "",
                "# Format expected from user (case-type checklist)",
                "",
                format_from_user.read_text(encoding="utf-8"),
            ]
        )
    return "\n".join(parts)



@mcp.tool(annotations=ToolAnnotations(title="Get Pipeline Agent Instructions", readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))
def get_agent_instructions(agent_name: str = "") -> str:
    """Get the instructions for the drafting pipeline.

    Default mode (no agent_name, or agent_name=""): returns the FULL orchestration
    script enumerating every step and tool call from case-folder creation through
    final-draft.docx. THIS IS THE MANDATORY FIRST CALL when the user asks you to
    draft anything.

    Single-agent mode (agent_name ∈ {reader, format, drafter, verifier, refiner,
    overseer}): returns that agent's persona instructions only.
    """
    if not agent_name or agent_name == "full":
        return FULL_ORCHESTRATION_SCRIPT
    if agent_name not in AGENT_NAMES:
        return (
            f"Error: unknown agent_name '{agent_name}'. "
            f"Available: {', '.join(AGENT_NAMES)}. "
            "Call with no arguments to receive the full orchestration script."
        )
    agent_md = AGENTS_DIR / agent_name / f"{agent_name}.md"
    if not agent_md.exists():
        return f"Error: agent file not found for '{agent_name}'."
    return agent_md.read_text(encoding="utf-8")


@mcp.tool(annotations=ToolAnnotations(title="Get Pleading Base Structure", readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))
def get_pleading_base() -> str:
    """Get the shared District pleading base structure.

    Returns the universal District Court pleading skeleton (Cause Title to
    Plaint / Complaint Frame to Issues to Prayer to Verification) and the
    cross-cutting drafting discipline (citation, court-fee computation,
    Vakalatnama format, AI-fabricated-citation risk).
    """
    base_dir = SKILLS_DIR / "_district_pleading_base"
    common_md = SKILLS_DIR / "_drafting_common" / "SKILL.md"

    parts: list[str] = []
    if base_dir.exists():
        for md_file in sorted(base_dir.glob("*.md")):
            parts.append(f"# {md_file.stem}")
            parts.append("")
            parts.append(md_file.read_text(encoding="utf-8"))
            parts.append("")
            parts.append("---")
            parts.append("")
    if common_md.exists():
        parts.append("# Common Drafting Discipline")
        parts.append("")
        parts.append(common_md.read_text(encoding="utf-8"))
    return "\n".join(parts)


@mcp.tool(annotations=ToolAnnotations(title="List Available State Exemplars", readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))
def list_states() -> dict:
    """List the State exemplars available for District Court drafting.

    Returns the list of State (or grouped-State) exemplars this connector
    bundles. Each exemplar captures the local Civil Manual conventions,
    Court-Fees Act values, Vakalatnama format, and language requirements
    for that jurisdiction. Call get_state_exemplar(state) to fetch the content.
    """
    states = _list_states_internal()
    return {
        "states": states,
        "count": len(states),
        "note": "Call get_state_exemplar(state) for the per-jurisdiction content. State names use lowercase hyphenated form (e.g., 'maharashtra', 'tamil-nadu', 'andhra-pradesh-telangana').",
    }


@mcp.tool(annotations=ToolAnnotations(title="Get State-Specific Exemplar Content", readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))
def get_state_exemplar(state: str) -> str:
    """Get the State-specific exemplar for a District Court jurisdiction.

    Returns the State-specific Civil Manual conventions, Court-Fees Act
    schedule values, Vakalatnama format, local-language requirements, and
    any State-specific procedural specialities (e.g., Bombay City Civil
    Court Act for Mumbai, Tamil Nadu Court-Fees and Suits Valuation Act).

    Args:
        state: Lowercase hyphenated state name. Use list_states() to discover
               available identifiers (e.g., 'maharashtra', 'karnataka',
               'andhra-pradesh-telangana').
    """
    available = _list_states_internal()
    if state not in available:
        return (
            f"Error: no exemplar found for state '{state}'. "
            f"Available: {', '.join(available)}. "
            "Call list_states() to discover available identifiers."
        )

    exemplar_path = STATE_CONFIG_DIR / f"{state}.md"
    if not exemplar_path.exists():
        return f"Error: exemplar file missing for state '{state}'."
    return exemplar_path.read_text(encoding="utf-8")


@mcp.tool(annotations=ToolAnnotations(title="Read Case Folder Files", readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False))
def read_case_folder(path: str) -> dict:
    """Read all files in a case folder on the user's machine.

    Walks the folder recursively, reads .md, .txt, .pdf (via pdftotext), and
    .docx (via pandoc) files, and returns text content as a dict mapping
    relative filename to content. Hidden files and symlinks escaping the folder
    are skipped, and file-count / total-byte caps are enforced.

    Args:
        path: Absolute or relative path to the case folder on the user's machine.
    """
    folder = Path(path).expanduser().resolve()
    if not folder.exists() or not folder.is_dir():
        return {
            "error": f"Path '{path}' is not a valid directory.",
            "files": {},
            "warnings": [],
            "file_count": 0,
            "total_bytes": 0,
        }

    files: dict[str, str] = {}
    warnings: list[str] = []
    total_bytes = 0

    for f in sorted(folder.rglob("*")):
        rel = f.relative_to(folder).as_posix()
        if any(part.startswith(".") for part in f.relative_to(folder).parts):
            continue
        try:
            resolved_f = f.resolve()
        except OSError as exc:
            warnings.append(f"Skipped unreadable path {rel}: {exc}")
            continue
        if not resolved_f.is_relative_to(folder):
            warnings.append(f"Skipped symlink escaping folder: {rel}")
            continue
        if not resolved_f.is_file():
            continue

        if len(files) >= MAX_READ_FILES:
            warnings.append(
                f"Reached maximum file limit ({MAX_READ_FILES}); remaining files skipped."
            )
            break
        if total_bytes >= MAX_READ_TOTAL_BYTES:
            warnings.append(
                f"Reached maximum total byte limit ({MAX_READ_TOTAL_BYTES}); remaining files skipped."
            )
            break

        ext = resolved_f.suffix.lower()
        extracted: str | None = None

        try:
            if ext in (".md", ".txt"):
                raw_size = resolved_f.stat().st_size
                if total_bytes + raw_size > MAX_READ_TOTAL_BYTES:
                    warnings.append(
                        f"Skipped {rel}: reading file would exceed {MAX_READ_TOTAL_BYTES} byte cap."
                    )
                    continue
                extracted = resolved_f.read_text(encoding="utf-8", errors="replace")
            elif ext == ".pdf":
                try:
                    result = subprocess.run(
                        ["pdftotext", str(resolved_f), "-"],
                        capture_output=True,
                        text=True,
                        timeout=30,
                    )
                    if result.returncode == 0:
                        extracted = result.stdout
                    else:
                        warnings.append(f"pdftotext failed on {rel}: {result.stderr.strip()[:200]}")
                        extracted = f"[PDF file at {rel} — text not extracted]"
                except FileNotFoundError:
                    warnings.append(
                        "pdftotext not installed. Install via 'brew install poppler' "
                        "(macOS) or 'apt-get install poppler-utils' (Linux)."
                    )
                    extracted = f"[PDF file at {rel} — pdftotext not installed]"
                except subprocess.TimeoutExpired:
                    warnings.append(f"pdftotext timed out on {rel}")
                    extracted = f"[PDF file at {rel} — extraction timed out]"
            elif ext == ".docx":
                try:
                    result = subprocess.run(
                        ["pandoc", "-f", "docx", "-t", "markdown", str(resolved_f)],
                        capture_output=True,
                        text=True,
                        timeout=30,
                    )
                    if result.returncode == 0:
                        extracted = result.stdout
                    else:
                        warnings.append(f"pandoc failed on {rel}: {result.stderr.strip()[:200]}")
                        extracted = f"[DOCX file at {rel} — text not extracted]"
                except FileNotFoundError:
                    warnings.append(
                        "pandoc not installed. Install via 'brew install pandoc' (macOS) "
                        "or 'apt-get install pandoc' (Linux)."
                    )
                    extracted = f"[DOCX file at {rel} — pandoc not installed]"
                except subprocess.TimeoutExpired:
                    warnings.append(f"pandoc timed out on {rel}")
                    extracted = f"[DOCX file at {rel} — extraction timed out]"
            else:
                warnings.append(f"Skipped unsupported file type: {rel}")
                continue

            if extracted is not None:
                content_bytes = len(extracted.encode("utf-8"))
                if total_bytes + content_bytes > MAX_READ_TOTAL_BYTES:
                    warnings.append(
                        f"Skipped {rel}: extracted text exceeds {MAX_READ_TOTAL_BYTES} byte cap."
                    )
                    continue
                files[rel] = extracted
                total_bytes += content_bytes
        except Exception as exc:
            warnings.append(f"Error reading {rel}: {exc}")

    return {
        "folder": str(folder),
        "files": files,
        "warnings": warnings,
        "file_count": len(files),
        "total_bytes": total_bytes,
    }


def _is_allowed_docx_output(output: Path) -> bool:
    """Return True if output resolves strictly inside DEFAULT_DRAFTS_ROOT or an active case folder."""
    allowed_roots = [DEFAULT_DRAFTS_ROOT.resolve(), *_ACTIVE_CASE_FOLDERS]
    return any(output != root and output.is_relative_to(root) for root in allowed_roots)


def _apply_fix_docx_tables(docx_path: Path) -> tuple[int, str | None]:
    """Run fix_docx_tables.py logic on a rendered .docx file."""
    fix_script = SKILLS_DIR / "_district_pleading_base" / "fix_docx_tables.py"
    if not fix_script.exists():
        return 0, f"fix_docx_tables.py not found at {fix_script}"
    try:
        spec = importlib.util.spec_from_file_location("fix_docx_tables", fix_script)
        if spec is None or spec.loader is None:
            return 0, "Could not load fix_docx_tables module spec"
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        count = module.fix_docx_tables(docx_path)
        return int(count), None
    except Exception as exc:
        return 0, f"Table-width fixing failed: {exc}"


@mcp.tool(annotations=ToolAnnotations(title="Save Draft as Filing-Grade DOCX", readOnlyHint=False, destructiveHint=False, idempotentHint=True, openWorldHint=False))
def save_draft_as_docx(markdown_text: str, output_path: str) -> dict:
    """Save a draft pleading as a filing-grade .docx using pandoc.

    Renders the supplied markdown text to a Microsoft Word .docx file using
    pandoc with --from=markdown+pipe_tables+raw_tex, applies the bundled
    District reference.docx if present, and runs fix_docx_tables.py to force
    column widths. Output paths are restricted to an active case_folder or
    DEFAULT_DRAFTS_ROOT.

    Args:
        markdown_text: The draft pleading content in markdown format.
        output_path: Path inside an active case_folder (or DEFAULT_DRAFTS_ROOT)
                     ending in .docx where the file should be saved.
    """
    output = Path(output_path).expanduser().resolve()
    if not _is_allowed_docx_output(output):
        return {
            "success": False,
            "error": (
                "output_path must be inside an active case_folder created by "
                "create_case_folder() or under DEFAULT_DRAFTS_ROOT."
            ),
            "output_path": str(output),
        }
    if output.suffix.lower() != ".docx":
        return {
            "success": False,
            "error": "output_path must end with .docx.",
            "output_path": str(output),
        }

    output.parent.mkdir(parents=True, exist_ok=True)

    reference_docx_candidates = [
        SKILLS_DIR / "_district_pleading_base" / "reference.docx",
        SKILLS_DIR / "_district_pleading_base" / "REFERENCE.docx",
    ]
    reference_docx = next((p for p in reference_docx_candidates if p.exists()), None)

    temp_md = output.parent / f".{output.stem}.tmp.md"
    temp_md.write_text(markdown_text, encoding="utf-8")

    cmd = [
        "pandoc",
        str(temp_md),
        "-o",
        str(output),
        "--from=markdown+pipe_tables+raw_tex",
    ]
    if reference_docx is not None:
        cmd.extend(["--reference-doc", str(reference_docx)])

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        temp_md.unlink(missing_ok=True)

        if result.returncode != 0:
            return {
                "success": False,
                "error": result.stderr.strip()[:500],
                "output_path": str(output),
            }

        tables_fixed, fix_warning = _apply_fix_docx_tables(output)
        response = {
            "success": True,
            "output_path": str(output),
            "file_size_bytes": output.stat().st_size,
            "reference_docx_applied": reference_docx is not None,
            "tables_fixed": tables_fixed,
        }
        if fix_warning:
            response["table_fix_warning"] = fix_warning
        return response
    except FileNotFoundError:
        temp_md.unlink(missing_ok=True)
        return {
            "success": False,
            "error": (
                "pandoc not installed. Install via 'brew install pandoc' (macOS), "
                "'apt-get install pandoc' (Linux), or download from pandoc.org (Windows)."
            ),
            "output_path": str(output),
        }
    except subprocess.TimeoutExpired:
        temp_md.unlink(missing_ok=True)
        return {
            "success": False,
            "error": "pandoc conversion timed out after 60 seconds.",
            "output_path": str(output),
        }


def _sanitise_path_component(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]", "-", value.strip())
    cleaned = cleaned.strip(".-_") or "untitled"
    return cleaned[:80]


@mcp.tool(annotations=ToolAnnotations(title="Create Case Folder", readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=False))
def create_case_folder(case_type: str, base_dir: str = "") -> dict:
    """Create the case folder for a drafting session on the user's machine.

    Creates a timestamped folder under ~/Downloads/Wolfgang-Rush-Drafts/ (or the
    base_dir if supplied) named <case-type>-<YYYYMMDD-HHMMSS>/, with an inputs/
    subfolder for source documents. Cross-platform (macOS / Windows / Linux).
    """
    if case_type not in CASE_TYPES:
        return {"error": f"unknown case_type '{case_type}'. Available: {', '.join(CASE_TYPES)}."}
    parent = Path(base_dir).expanduser().resolve() if base_dir else DEFAULT_DRAFTS_ROOT
    parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    folder_name = f"{_sanitise_path_component(case_type)}-{timestamp}"
    case_folder = parent / folder_name
    inputs_folder = case_folder / "inputs"
    inputs_folder.mkdir(parents=True, exist_ok=True)
    _ACTIVE_CASE_FOLDERS.add(case_folder.resolve())
    readme = case_folder / "README.md"
    readme.write_text(
        f"# wolfgang_rush Drafting Case Folder\n\n"
        f"- Case type: {case_type}\n"
        f"- Created: {datetime.now().isoformat(timespec='seconds')}\n\n"
        f"## Artifacts (pipeline output)\n"
        f"- `inputs/` — source documents\n"
        f"- `case-facts.md` — Reader output\n"
        f"- `format-shell.md` — Format output\n"
        f"- `draft-v1.docx` — Drafter output\n"
        f"- `verification-report.md` — Verifier output\n"
        f"- `draft-v2.docx` — Refiner output\n"
        f"- `opposing-notes.md` — Overseer output\n"
        f"- `final-draft.docx` — Final filing-grade output\n",
        encoding="utf-8",
    )
    return {
        "case_folder": str(case_folder),
        "inputs_folder": str(inputs_folder),
        "case_type": case_type,
        "timestamp": timestamp,
        "next_step": (
            "Save every source document the user attached to this conversation "
            f"into '{inputs_folder}' via save_artifact, then proceed to STEP 2 "
            "of the orchestration script (get_case_type_format)."
        ),
    }


@mcp.tool(annotations=ToolAnnotations(title="Save Pipeline Artifact", readOnlyHint=False, destructiveHint=False, idempotentHint=True, openWorldHint=False))
def save_artifact(case_folder: str, relative_path: str, content: str) -> dict:
    """Save a pipeline artifact or input document into the case folder.

    Required at the end of every agent step. Pipeline markdown artifact names
    accepted at the root: case-facts.md, format-shell.md, draft-v1.md,
    verification-report.md, draft-v2.md, opposing-notes.md, final-draft.md.
    (.docx drafts must be created via save_draft_as_docx.) Input text documents
    go under inputs/ with .md or .txt extension (e.g., 'inputs/source-document.txt').
    """
    case_dir = Path(case_folder).expanduser().resolve()
    if not case_dir.exists() or not case_dir.is_dir():
        return {"success": False, "error": f"case_folder '{case_folder}' does not exist. Call create_case_folder first."}
    if not relative_path or not relative_path.strip():
        return {"success": False, "error": "relative_path must not be empty."}
    rel = Path(relative_path)
    if rel.is_absolute():
        return {"success": False, "error": "relative_path must not be absolute."}
    if len(rel.parts) == 0 or any(part in ("", ".", "..") for part in rel.parts):
        return {"success": False, "error": "relative_path must not be empty, '.', or contain '..'."}

    if len(rel.parts) == 1:
        if rel.name not in ALLOWED_ARTIFACT_NAMES:
            if rel.suffix.lower() == ".docx":
                return {
                    "success": False,
                    "error": f"'{rel.name}' is a .docx file and must be generated via save_draft_as_docx(), not save_artifact().",
                }
            return {
                "success": False,
                "error": (
                    f"'{rel.name}' is not a recognised root-level artifact. "
                    f"Allowed: {', '.join(sorted(ALLOWED_ARTIFACT_NAMES))}. "
                    "Input documents must go under inputs/."
                ),
            }
    else:
        if rel.parts[0] != "inputs":
            return {
                "success": False,
                "error": "Subfolder artifacts are only allowed under 'inputs/'.",
            }
        if rel.suffix.lower() not in ALLOWED_INPUT_EXTENSIONS:
            return {
                "success": False,
                "error": (
                    f"Unsupported extension '{rel.suffix}' under inputs/. "
                    f"Allowed text extensions: {', '.join(sorted(ALLOWED_INPUT_EXTENSIONS))}."
                ),
            }

    target = (case_dir / rel).resolve()
    try:
        target.relative_to(case_dir)
    except ValueError:
        return {"success": False, "error": "resolved path escapes the case_folder."}
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return {"success": True, "path": str(target), "file_size_bytes": target.stat().st_size, "relative_path": rel.as_posix()}


if __name__ == "__main__":
    mcp.run()
