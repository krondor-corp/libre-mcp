"""Fast unit tests for Calc worker ops and open_document lock handling.

No LibreOffice needed — UNO modules are stubbed in sys.modules.
"""

import datetime
import sys
import types

import pytest


def _load_worker():
    for name in (
        "uno",
        "unohelper",
        "com",
        "com.sun",
        "com.sun.star",
        "com.sun.star.beans",
        "com.sun.star.util",
        "com.sun.star.lang",
        "com.sun.star.awt",
        "com.sun.star.awt.FontWeight",
        "com.sun.star.awt.FontSlant",
        "com.sun.star.table",
        "com.sun.star.table.CellHoriJustify",
        "com.sun.star.sheet",
        "com.sun.star.sheet.CellFlags",
        "com.sun.star.sheet.TableValidationVisibility",
        "com.sun.star.sheet.ValidationAlertStyle",
        "com.sun.star.sheet.ValidationType",
    ):
        if name not in sys.modules:
            sys.modules[name] = types.ModuleType(name)

    sys.modules["uno"].systemPathToFileUrl = lambda p: f"file://{p}"
    sys.modules["unohelper"].Base = type("Base", (), {})
    if not hasattr(sys.modules["com.sun.star.beans"], "PropertyValue"):
        sys.modules["com.sun.star.beans"].PropertyValue = type("PropertyValue", (), {})
    if not hasattr(sys.modules["com.sun.star.util"], "XModifyListener"):
        sys.modules["com.sun.star.util"].XModifyListener = type(
            "XModifyListener", (), {}
        )
    sys.modules["com.sun.star.lang"].Locale = type("Locale", (), {})

    fw = sys.modules["com.sun.star.awt.FontWeight"]
    fw.BOLD = 150.0
    fw.NORMAL = 100.0
    fs = sys.modules["com.sun.star.awt.FontSlant"]
    fs.ITALIC = "ITALIC"
    fs.NONE = "NONE"

    hj = sys.modules["com.sun.star.table.CellHoriJustify"]
    hj.LEFT = "LEFT"
    hj.CENTER = "CENTER"
    hj.RIGHT = "RIGHT"

    cf = sys.modules["com.sun.star.sheet.CellFlags"]
    cf.VALUE = 1
    cf.DATETIME = 2
    cf.STRING = 4
    cf.FORMULA = 16

    tvv = sys.modules["com.sun.star.sheet.TableValidationVisibility"]
    tvv.INVISIBLE = 0
    tvv.UNSORTED = 1
    tvv.SORTEDASCENDING = 2

    vas = sys.modules["com.sun.star.sheet.ValidationAlertStyle"]
    vas.STOP = "STOP"
    vas.WARNING = "WARNING"
    vas.INFO = "INFO"

    vt = sys.modules["com.sun.star.sheet.ValidationType"]
    vt.ANY = "ANY"
    vt.LIST = "LIST"

    import src.office.uno_worker as worker

    return worker


class _FakeValidation:
    def __init__(self):
        self.Type = "ANY"
        self.formula1 = ""
        self.ShowList = 0
        self.IgnoreBlankCells = True
        self.ShowErrorMessage = False
        self.ErrorAlertStyle = None
        self.ErrorTitle = ""
        self.ErrorMessage = ""

    def setFormula1(self, formula):
        self.formula1 = formula


class _FakeCell:
    def __init__(self):
        self.value = None
        self.string = None
        self.formula = None
        self.cleared_flags = None
        self.NumberFormat = 0

    def setValue(self, v):
        self.value = v

    def setString(self, s):
        self.string = s

    def setFormula(self, f):
        self.formula = f

    def clearContents(self, flags):
        self.cleared_flags = flags


class _FakeRange:
    def __init__(self):
        self.cell = _FakeCell()
        self._validation = _FakeValidation()
        self.validation_assignments = 0

    def getCellByPosition(self, col, row):
        return self.cell

    @property
    def Validation(self):
        # Return a copy like real UNO does, so forgetting `rng.Validation = val`
        # is caught by tests.
        copy = _FakeValidation()
        copy.__dict__.update(self._validation.__dict__)
        return copy

    @Validation.setter
    def Validation(self, val):
        self._validation = val
        self.validation_assignments += 1


class _FakeAxis:
    def __init__(self):
        self.inserted = []
        self.removed = []
        self.items = {}

    def insertByIndex(self, idx, count):
        self.inserted.append((idx, count))

    def removeByIndex(self, idx, count):
        self.removed.append((idx, count))

    def getByIndex(self, idx):
        if idx not in self.items:
            self.items[idx] = types.SimpleNamespace(Width=0)
        return self.items[idx]


class _FakeSheet:
    def __init__(self, name="Sheet1"):
        self._name = name
        self.ranges = {}
        self.rows = _FakeAxis()
        self.cols = _FakeAxis()

    def getName(self):
        return self._name

    def setName(self, name):
        self._name = name

    def getCellRangeByName(self, name):
        if name not in self.ranges:
            self.ranges[name] = _FakeRange()
        return self.ranges[name]

    def getRows(self):
        return self.rows

    def getColumns(self):
        return self.cols


class _FakeSheets:
    def __init__(self, names=("Sheet1",)):
        self._sheets = [_FakeSheet(n) for n in names]

    def getCount(self):
        return len(self._sheets)

    def getElementNames(self):
        return tuple(s.getName() for s in self._sheets)

    def getByIndex(self, idx):
        return self._sheets[idx]

    def getByName(self, name):
        for s in self._sheets:
            if s.getName() == name:
                return s
        raise KeyError(name)

    def insertNewByName(self, name, idx):
        self._sheets.insert(idx, _FakeSheet(name))

    def removeByName(self, name):
        self._sheets = [s for s in self._sheets if s.getName() != name]


class _FakeNumberFormats:
    def __init__(self):
        self._map = {}
        self._next = 100

    def queryKey(self, fmt, loc, create):
        return self._map.get(fmt, -1)

    def addNew(self, fmt, loc):
        key = self._next
        self._next += 1
        self._map[fmt] = key
        return key


class _FakeController:
    def __init__(self, active):
        self.active = active
        self.freeze_calls = []

    def getActiveSheet(self):
        return self.active

    def setActiveSheet(self, sheet):
        self.active = sheet

    def freezeAtPosition(self, cols, rows):
        self.freeze_calls.append((self.active.getName(), cols, rows))


class _FakeCalcDoc:
    def __init__(self, sheet_names=("Sheet1",)):
        self._sheets = _FakeSheets(sheet_names)
        self._formats = _FakeNumberFormats()
        self._controller = _FakeController(self._sheets.getByIndex(0))
        self.NullDate = types.SimpleNamespace(Year=1899, Month=12, Day=30)

    def getSheets(self):
        return self._sheets

    def getNumberFormats(self):
        return self._formats

    def getCurrentController(self):
        return self._controller


def _make_worker(sheet_names=("Sheet1",)):
    w = _load_worker()
    worker = w.Worker("dummy-url")
    doc = _FakeCalcDoc(sheet_names)
    worker.docs["doc-1"] = doc
    return w, worker, doc


def test_style_cells_does_not_recolor_by_default():
    _, worker, doc = _make_worker()
    worker.op_style_cells(
        {"doc_id": "doc-1", "range": "A1:A5", "number_format": "$#,##0"}
    )
    rng = doc.getSheets().getByIndex(0).ranges["A1:A5"]
    assert not hasattr(rng, "CharColor")
    assert not hasattr(rng, "CharPosture")
    assert not hasattr(rng, "IsTextWrapped")
    assert rng.NumberFormat >= 100


def test_style_cells_auto_color_italic_and_wrap():
    _, worker, doc = _make_worker()
    worker.op_style_cells(
        {
            "doc_id": "doc-1",
            "range": "B2",
            "color": "auto",
            "italic": False,
            "wrap": True,
        }
    )
    rng = doc.getSheets().getByIndex(0).ranges["B2"]
    assert rng.CharColor == -1
    assert rng.CharPosture == "NONE"
    assert rng.IsTextWrapped is True


def test_set_validation_list_and_clear():
    _, worker, doc = _make_worker()
    res = worker.op_set_validation(
        {
            "doc_id": "doc-1",
            "range": "C2:C20",
            "values": ["Open", 'In "Progress"', "Done"],
            "alert": "warn",
            "allow_blank": False,
            "error_title": "Invalid status",
            "error_message": "Pick from list",
        }
    )
    assert res == {"ok": True, "count": 3}
    rng = doc.getSheets().getByIndex(0).ranges["C2:C20"]
    assert rng.validation_assignments == 1
    assert rng._validation.Type == "LIST"
    assert rng._validation.formula1 == '"Open";"In ""Progress""";"Done"'
    assert rng._validation.ShowList == 1
    assert rng._validation.IgnoreBlankCells is False
    assert rng._validation.ShowErrorMessage is True
    assert rng._validation.ErrorAlertStyle == "WARNING"
    assert rng._validation.ErrorTitle == "Invalid status"
    assert rng._validation.ErrorMessage == "Pick from list"

    # Clear validation
    cleared = worker.op_set_validation(
        {"doc_id": "doc-1", "range": "C2:C20", "values": None}
    )
    assert cleared == {"ok": True, "cleared": True}
    assert rng.validation_assignments == 2
    assert rng._validation.Type == "ANY"
    assert rng._validation.ShowErrorMessage is False
    assert rng._validation.formula1 == ""


def test_set_validation_invalid_alert():
    _, worker, _ = _make_worker()
    with pytest.raises(ValueError, match="unknown alert style"):
        worker.op_set_validation(
            {"doc_id": "doc-1", "range": "A1", "values": ["A"], "alert": "bogus"}
        )


def test_sheet_management():
    w, worker, _ = _make_worker(("Sheet1",))
    assert "list_sheets" in w._SAFE_OPS
    assert worker.op_list_sheets({"doc_id": "doc-1"}) == {
        "sheets": ["Sheet1"],
        "count": 1,
    }
    with pytest.raises(ValueError, match="only remaining sheet"):
        worker.op_delete_sheet({"doc_id": "doc-1", "sheet": "Sheet1"})

    worker.op_add_sheet({"doc_id": "doc-1", "name": "Summary"})
    renamed = worker.op_rename_sheet({"doc_id": "doc-1", "sheet": 0, "name": "Tasks"})
    assert renamed == {"old_name": "Sheet1", "name": "Tasks"}
    assert worker.op_list_sheets({"doc_id": "doc-1"}) == {
        "sheets": ["Tasks", "Summary"],
        "count": 2,
    }

    deleted = worker.op_delete_sheet({"doc_id": "doc-1", "sheet": "Summary"})
    assert deleted == {"deleted": "Summary", "count": 1}


def test_rows_columns_and_col_index():
    w, worker, doc = _make_worker()
    assert w._col_index("A") == 0
    assert w._col_index("Z") == 25
    assert w._col_index("AA") == 26
    assert w._col_index("BA") == 52

    sheet = doc.getSheets().getByIndex(0)
    worker.op_insert_rows({"doc_id": "doc-1", "row": 2, "count": 3})
    worker.op_delete_rows({"doc_id": "doc-1", "row": 5, "count": 1})
    assert sheet.rows.inserted == [(1, 3)]
    assert sheet.rows.removed == [(4, 1)]

    worker.op_insert_columns({"doc_id": "doc-1", "column": "C", "count": 2})
    worker.op_delete_columns({"doc_id": "doc-1", "column": "AA", "count": 1})
    assert sheet.cols.inserted == [(2, 2)]
    assert sheet.cols.removed == [(26, 1)]

    worker.op_set_column_width({"doc_id": "doc-1", "columns": "AA:AB", "width_cm": 3.5})
    assert sheet.cols.items[26].Width == 3500
    assert sheet.cols.items[27].Width == 3500

    with pytest.raises(ValueError):
        worker.op_insert_rows({"doc_id": "doc-1", "row": 0})
    with pytest.raises(ValueError):
        worker.op_insert_columns({"doc_id": "doc-1", "column": "A", "count": 0})


def test_freeze_panes_switches_and_restores_active_sheet():
    _, worker, doc = _make_worker(("First", "Second"))
    res = worker.op_freeze_panes(
        {"doc_id": "doc-1", "sheet": "Second", "rows": 1, "columns": 2}
    )
    assert res == {"ok": True, "rows": 1, "columns": 2}
    ctrl = doc.getCurrentController()
    assert ctrl.freeze_calls == [("Second", 2, 1)]
    assert ctrl.getActiveSheet().getName() == "First"


def test_set_cells_date_time_and_clear():
    _, worker, doc = _make_worker()
    sheet = doc.getSheets().getByIndex(0)
    # Pre-formatted cell keeps its existing number format
    sheet.getCellRangeByName("A2").cell.NumberFormat = 42

    res = worker.op_set_cells(
        {
            "doc_id": "doc-1",
            "cells": [
                {"cell": "A1", "date": "2026-12-18"},
                {"cell": "A2", "date": "2026-12-18T12:00:00"},
                {"cell": "A3", "time": "06:00:00"},
                {"cell": "A4", "value": None},
                {"cell": "A5", "clear": True},
                {"cell": "A6", "value": ""},
            ],
        }
    )
    assert res == {"written": 6}
    expected_days = (datetime.date(2026, 12, 18) - datetime.date(1899, 12, 30)).days
    assert sheet.ranges["A1"].cell.value == float(expected_days)
    assert sheet.ranges["A1"].cell.NumberFormat >= 100
    assert sheet.ranges["A2"].cell.value == expected_days + 0.5
    assert sheet.ranges["A2"].cell.NumberFormat == 42
    assert sheet.ranges["A3"].cell.value == 0.25
    assert sheet.ranges["A3"].cell.NumberFormat >= 100
    assert sheet.ranges["A4"].cell.cleared_flags == (1 | 2 | 4 | 16)
    assert sheet.ranges["A5"].cell.cleared_flags == (1 | 2 | 4 | 16)
    assert sheet.ranges["A6"].cell.string == ""
    assert sheet.ranges["A6"].cell.cleared_flags is None


def test_open_document_lock_file_and_none_doc(tmp_path):
    w = _load_worker()
    worker = w.Worker("dummy-url")
    worker.desktop = types.SimpleNamespace(loadComponentFromURL=lambda *a: None)

    missing = str(tmp_path / "nope.ods")
    with pytest.raises(FileNotFoundError):
        worker.op_open_document({"path": missing})

    f = tmp_path / "tracker.ods"
    f.write_bytes(b"")
    lock = tmp_path / ".~lock.tracker.ods#"
    lock.write_text("user,host")

    with pytest.raises(RuntimeError, match="locked by another LibreOffice"):
        worker.op_open_document({"path": str(f)})
    assert worker.docs == {}

    lock.unlink()
    with pytest.raises(RuntimeError, match="failed to open document"):
        worker.op_open_document({"path": str(f)})
    assert worker.docs == {}
