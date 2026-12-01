from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest
from docx import Document
from docx.oxml.ns import qn

SRC_ROOT = Path(__file__).resolve().parent.parent
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from server import main as srv  # noqa: E402


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_list_case_types_and_acronym_consistency():
    res = srv.list_case_types()
    case_types = res["case_types"]
    assert len(case_types) == 10
    assert set(res["descriptions"].keys()) == set(case_types)
    assert set(res["acronym_to_case_type"].values()).issubset(set(case_types))
    assert res["acronym_to_case_type"]["CC"] == "criminal-complaint"

    for ct in case_types:
        fmt = srv.get_case_type_format(ct)
        assert not fmt.startswith("Error:"), f"Missing skill for {ct}: {fmt}"


def test_get_case_type_format_valid_and_invalid():
    ok = srv.get_case_type_format("specific-relief-suit")
    assert "# Case-type skill: specific-relief-suit" in ok
    assert "Format expected from user" in ok

    err = srv.get_case_type_format("criminal-appeal")
    assert err.startswith("Error: unknown case_type")


def test_get_agent_instructions_and_orchestration_script():
    full = srv.get_agent_instructions()
    assert full == srv.FULL_ORCHESTRATION_SCRIPT
    assert srv.get_agent_instructions("full") == srv.FULL_ORCHESTRATION_SCRIPT
    assert "criminal-appeal" not in full
    assert "sessions-trial" not in full
    assert "APPLIES PRIVACY FIREWALL" not in full

    for agent in srv.AGENT_NAMES:
        content = srv.get_agent_instructions(agent)
        assert not content.startswith("Error:"), f"Missing agent {agent}"
        assert "${CLAUDE_PLUGIN_ROOT}" not in content

    unknown = srv.get_agent_instructions("nonexistent")
    assert unknown.startswith("Error: unknown agent_name")


def test_get_pleading_base():
    base = srv.get_pleading_base()
    assert "District Court Pleading" in base
    assert "# Common Drafting Discipline" in base


def test_list_states_and_get_state_exemplar():
    res = srv.list_states()
    assert res["count"] == 16
    assert len(res["states"]) == 16
    assert "maharashtra" in res["states"]

    mh = srv.get_state_exemplar("maharashtra")
    assert "Bombay Court-Fees Act" in mh

    err = srv.get_state_exemplar("atlantis")
    assert err.startswith("Error: no exemplar found")


def test_create_case_folder_and_save_artifact_allowlist(tmp_path: Path):
    bad = srv.create_case_folder("criminal-appeal", base_dir=str(tmp_path))
    assert "error" in bad

    created = srv.create_case_folder("bail", base_dir=str(tmp_path))
    cf = created["case_folder"]
    assert Path(cf).is_dir()
    assert (Path(cf) / "inputs").is_dir()

    # Valid root markdown artifact and inputs text file
    assert srv.save_artifact(cf, "case-facts.md", "# Facts")["success"] is True
    assert srv.save_artifact(cf, "inputs/source.txt", "Facts text")["success"] is True

    # Reject .docx via save_artifact (must use save_draft_as_docx)
    docx_res = srv.save_artifact(cf, "draft-v1.docx", "not a docx")
    assert docx_res["success"] is False
    assert "save_draft_as_docx" in docx_res["error"]

    # Reject empty / dot relative paths
    assert srv.save_artifact(cf, "", "x")["success"] is False
    assert srv.save_artifact(cf, ".", "x")["success"] is False

    # Reject scripts / non-text extensions under inputs/ and arbitrary subfolders
    assert srv.save_artifact(cf, "inputs/script.py", "print(1)")["success"] is False
    assert srv.save_artifact(cf, "sub/gen.js", "console.log(1)")["success"] is False
    assert srv.save_artifact(cf, "sub/notes.txt", "hello")["success"] is False

    # Reject traversal and absolute paths
    assert srv.save_artifact(cf, "../escape.md", "x")["success"] is False
    assert srv.save_artifact(cf, str(tmp_path / "abs.md"), "x")["success"] is False


def test_read_case_folder_symlink_and_caps(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    case_dir = tmp_path / "case"
    case_dir.mkdir()
    (case_dir / "facts.txt").write_text("Fact one", encoding="utf-8")
    (case_dir / "notes.md").write_text("# Notes", encoding="utf-8")
    (case_dir / ".hidden.txt").write_text("secret", encoding="utf-8")

    outside = tmp_path / "outside.txt"
    outside.write_text("TOP SECRET", encoding="utf-8")
    (case_dir / "escape.txt").symlink_to(outside)

    res = srv.read_case_folder(str(case_dir))
    assert "facts.txt" in res["files"]
    assert "notes.md" in res["files"]
    assert ".hidden.txt" not in res["files"]
    assert "escape.txt" not in res["files"]
    assert any("symlink" in w.lower() for w in res["warnings"])

    # File-count cap
    cap_dir = tmp_path / "many"
    cap_dir.mkdir()
    for i in range(4):
        (cap_dir / f"doc_{i}.txt").write_text(f"doc {i}", encoding="utf-8")
    monkeypatch.setattr(srv, "MAX_READ_FILES", 2)
    cap_res = srv.read_case_folder(str(cap_dir))
    assert cap_res["file_count"] == 2
    assert any("maximum file limit" in w.lower() for w in cap_res["warnings"])

    # Total-byte cap
    monkeypatch.setattr(srv, "MAX_READ_FILES", 100)
    monkeypatch.setattr(srv, "MAX_READ_TOTAL_BYTES", 10)
    byte_res = srv.read_case_folder(str(cap_dir))
    assert byte_res["total_bytes"] <= 10
    assert byte_res["file_count"] < 4

    # Mocked PDF and DOCX extraction
    doc_dir = tmp_path / "bins"
    doc_dir.mkdir()
    (doc_dir / "order.pdf").write_bytes(b"%PDF-1.4")
    (doc_dir / "deed.docx").write_bytes(b"PK")

    def fake_run(cmd, capture_output, text, timeout):
        if cmd[0] == "pdftotext":
            return subprocess.CompletedProcess(cmd, 0, stdout="PDF text", stderr="")
        if cmd[0] == "pandoc":
            return subprocess.CompletedProcess(cmd, 0, stdout="DOCX text", stderr="")
        raise AssertionError(f"Unexpected command: {cmd}")

    monkeypatch.setattr(srv, "MAX_READ_TOTAL_BYTES", 1024 * 1024)
    monkeypatch.setattr(subprocess, "run", fake_run)
    bin_res = srv.read_case_folder(str(doc_dir))
    assert bin_res["files"]["order.pdf"] == "PDF text"
    assert bin_res["files"]["deed.docx"] == "DOCX text"


def test_save_draft_as_docx_restrictions_and_pandoc_pipeline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    # Reject arbitrary path outside active case folder and DEFAULT_DRAFTS_ROOT
    blocked = srv.save_draft_as_docx("# Draft", str(tmp_path / "arbitrary" / "out.docx"))
    assert blocked["success"] is False

    created = srv.create_case_folder("specific-relief-suit", base_dir=str(tmp_path))
    cf = Path(created["case_folder"])

    # Reject non-.docx extension inside active case folder
    bad_ext = srv.save_draft_as_docx("# Draft", str(cf / "draft-v1.txt"))
    assert bad_ext["success"] is False

    # Reject symlink escaping active case folder
    outside_dir = tmp_path / "outside"
    outside_dir.mkdir()
    (cf / "link").symlink_to(outside_dir)
    sym_res = srv.save_draft_as_docx("# Draft", str(cf / "link" / "draft-v1.docx"))
    assert sym_res["success"] is False

    captured_cmds: list[list[str]] = []

    def fake_pandoc(cmd, capture_output, text, timeout):
        captured_cmds.append(cmd)
        out_idx = cmd.index("-o") + 1
        out_path = Path(cmd[out_idx])
        doc = Document()
        tbl = doc.add_table(rows=2, cols=5)
        for c in range(5):
            tbl.rows[0].cells[c].text = f"H{c}"
            tbl.rows[1].cells[c].text = f"V{c}"
        doc.save(str(out_path))
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_pandoc)
    ok = srv.save_draft_as_docx("# Court Header\n\nBody", str(cf / "draft-v1.docx"))
    assert ok["success"] is True
    assert ok["tables_fixed"] == 1
    assert len(captured_cmds) == 1
    assert "--from=markdown+pipe_tables+raw_tex" in captured_cmds[0]


def test_fix_docx_tables_and_build_reference_docx(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    fix_mod = _load_module(
        "fix_docx_tables",
        SRC_ROOT / "skills" / "_district_pleading_base" / "fix_docx_tables.py",
    )
    sample = tmp_path / "tables.docx"
    doc = Document()
    t5 = doc.add_table(rows=2, cols=5)
    for idx, hdr in enumerate(["Sr", "Exh", "Particulars", "Date", "Pgs"]):
        t5.rows[0].cells[idx].text = hdr
        t5.rows[1].cells[idx].text = f"val{idx}"
    t2 = doc.add_table(rows=2, cols=2)
    t2.rows[0].cells[0].text = "Dates"
    t2.rows[0].cells[1].text = "Events"
    doc.save(str(sample))

    fixed_count = fix_mod.fix_docx_tables(sample)
    assert fixed_count == 2

    reloaded = Document(str(sample))
    for tbl in reloaded.tables:
        layouts = tbl._tbl.tblPr.findall(qn("w:tblLayout"))
        assert layouts and layouts[0].get(qn("w:type")) == "fixed"
        for cell in tbl.rows[0].cells:
            for p in cell.paragraphs:
                for run in p.runs:
                    assert run.bold is True

    build_mod = _load_module(
        "build_reference_docx",
        SRC_ROOT / "skills" / "_district_pleading_base" / "build_reference_docx.py",
    )
    ref_out = tmp_path / "reference.docx"
    monkeypatch.setattr(build_mod, "OUT_PATH", ref_out)
    build_mod.main()
    assert ref_out.exists()

    ref_doc = Document(str(ref_out))
    all_text = "\n".join(p.text for p in ref_doc.paragraphs)
    assert "HIGH COURT" not in all_text
    assert "WRIT PETITION" not in all_text
    assert "CIVIL JUDGE" in all_text

    # Page numbers must be in footer (bottom-centered), not header
    sec = ref_doc.sections[0]
    footer_xml = sec.footer._element.xml
    header_xml = sec.header._element.xml
    assert "PAGE" in footer_xml
    assert "PAGE" not in header_xml
