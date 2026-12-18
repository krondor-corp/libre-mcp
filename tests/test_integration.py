"""End-to-end test against a real LibreOffice install.

Skipped automatically when soffice or its bundled python cannot be found.
"""

import os

import pytest

from src.config import Config
from src.office import discovery
from src.office.session import OfficeSession

pytestmark = pytest.mark.asyncio


def _have_libreoffice() -> bool:
    try:
        soffice = discovery.find_soffice(None)
        discovery.find_bundled_python(None, soffice)
        return True
    except discovery.DiscoveryError:
        return False


requires_lo = pytest.mark.skipif(
    not _have_libreoffice(), reason="LibreOffice not installed"
)


@pytest.fixture
async def session(tmp_path):
    config = Config()
    config.profile_dir = str(tmp_path / "profiles")
    config.keep_profile = False
    s = OfficeSession(config)
    try:
        yield s
    finally:
        await s.shutdown()


@requires_lo
async def test_writer_roundtrip(session, tmp_path):
    doc = await session.call("create_document", kind="writer")
    doc_id = doc["doc_id"]
    await session.call("insert_text", doc_id=doc_id, text="Hello libre-mcp")
    out = await session.call("get_text", doc_id=doc_id)
    assert "Hello libre-mcp" in out["text"]

    pdf = str(tmp_path / "out.pdf")
    res = await session.call("export_document", doc_id=doc_id, path=pdf, format="pdf")
    assert os.path.exists(res["path"])
    with open(res["path"], "rb") as fh:
        assert fh.read(5) == b"%PDF-"


@requires_lo
async def test_calc_formula(session):
    doc = await session.call("create_document", kind="calc")
    doc_id = doc["doc_id"]
    await session.call(
        "set_cells",
        doc_id=doc_id,
        cells=[
            {"cell": "A1", "value": 21},
            {"cell": "A2", "value": 2},
            {"cell": "A3", "formula": "=A1*A2"},
        ],
    )
    out = await session.call("read_cells", doc_id=doc_id, range="A3:A3")
    assert out["values"][0][0] == 42.0


@requires_lo
async def test_calc_sheets_validation_structure_and_dates(session, tmp_path):
    doc = await session.call("create_document", kind="calc")
    doc_id = doc["doc_id"]

    # Sheet management
    assert (await session.call("list_sheets", doc_id=doc_id))["count"] == 1
    await session.call("rename_sheet", doc_id=doc_id, sheet=0, name="Tasks")
    await session.call("add_sheet", doc_id=doc_id, name="Archive")
    sheets = await session.call("list_sheets", doc_id=doc_id)
    assert sheets["sheets"] == ["Tasks", "Archive"]
    await session.call("delete_sheet", doc_id=doc_id, sheet="Archive")
    assert (await session.call("list_sheets", doc_id=doc_id))["sheets"] == ["Tasks"]

    # Dates, times, clear, wrap, auto color, validation, rows/cols, freeze
    await session.call(
        "set_cells",
        doc_id=doc_id,
        sheet="Tasks",
        cells=[
            {"cell": "A1", "value": "Task"},
            {"cell": "B1", "value": "Due"},
            {"cell": "A2", "value": "Ship"},
            {"cell": "B2", "date": "2026-12-18"},
            {"cell": "C2", "time": "12:00:00"},
            {"cell": "D2", "value": "temp"},
        ],
    )
    await session.call(
        "set_cells",
        doc_id=doc_id,
        sheet="Tasks",
        cells=[{"cell": "D2", "value": None}],
    )
    assert (
        await session.call("read_cells", doc_id=doc_id, sheet="Tasks", range="D2:D2")
    )["values"][0][0] == ""

    await session.call(
        "style_cells",
        doc_id=doc_id,
        sheet="Tasks",
        range="A1:C1",
        bold=True,
        wrap=True,
        color="auto",
    )
    await session.call(
        "set_validation",
        doc_id=doc_id,
        sheet="Tasks",
        range="C2:C10",
        values=["Open", "Done"],
        alert="warn",
    )
    await session.call(
        "set_validation", doc_id=doc_id, sheet="Tasks", range="C2:C10", values=None
    )
    await session.call("insert_rows", doc_id=doc_id, sheet="Tasks", row=2, count=1)
    await session.call("delete_rows", doc_id=doc_id, sheet="Tasks", row=2, count=1)
    await session.call(
        "insert_columns", doc_id=doc_id, sheet="Tasks", column="B", count=1
    )
    await session.call(
        "delete_columns", doc_id=doc_id, sheet="Tasks", column="B", count=1
    )
    await session.call("freeze_panes", doc_id=doc_id, sheet="Tasks", rows=1)

    # Save and verify locked-file error on open_document
    ods = tmp_path / "tracker.ods"
    await session.call("save_document", doc_id=doc_id, path=str(ods))
    await session.call("close_document", doc_id=doc_id, force=True)

    lock = tmp_path / ".~lock.tracker.ods#"
    lock.write_text("user,host")
    with pytest.raises(Exception, match="locked"):
        await session.call("open_document", path=str(ods))


@requires_lo
async def test_ping_reports_desktop_components(session):
    doc = await session.call("create_document", kind="writer")
    out = await session.call("ping")
    assert out["pong"] is True
    assert out["components"] >= 1
    await session.call("close_document", doc_id=doc["doc_id"], force=True)
