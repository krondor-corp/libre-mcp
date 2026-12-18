"""Calc (spreadsheet) tools."""

from mcp.server.fastmcp import FastMCP

from src.office.session import get_session


def register(mcp: FastMCP) -> None:
    @mcp.tool()
    async def set_cells(
        doc_id: str, cells: list[dict], sheet: str | int | None = None
    ) -> dict:
        """Write cells in a Calc document. Returns {written}.

        cells is a list of {cell, value?|formula?|date?|time?|clear?} entries, e.g.
          [{"cell": "A1", "value": 21},
           {"cell": "A2", "formula": "=A1*2"},
           {"cell": "A3", "date": "2026-12-18"},
           {"cell": "A4", "time": "14:30:00"},
           {"cell": "A5", "value": null}]
        A numeric "value" is written as a number; a string "value" as text;
        "value": null (or "clear": true) clears the cell while keeping its
        formatting. "date" accepts ISO dates ("YYYY-MM-DD") or datetimes
        ("YYYY-MM-DDTHH:MM:SS"), and "time" accepts ISO times ("HH:MM[:SS]");
        each writes a Calc serial value and applies a default ISO format if the
        cell is unformatted. A "formula" (starting with =) is evaluated by Calc
        — for hyperlinks, use a formula like
        '=HYPERLINK("https://example.com";"Example")'. sheet selects the target
        sheet by name or 0-based index (defaults to the first sheet).
        """
        return await get_session().call(
            "set_cells", doc_id=doc_id, cells=cells, sheet=sheet
        )

    @mcp.tool()
    async def read_cells(
        doc_id: str,
        range: str,
        sheet: str | int | None = None,
        formula: bool = False,
    ) -> dict:
        """Read a cell range (e.g. "A1:C10") as {values: [[...]]}.

        Each row is a list; numeric cells come back as numbers, text as strings.
        Set formula=true to read the underlying formula strings instead of
        evaluated values (e.g. "=A1*2") — useful for inspecting an existing model.
        sheet selects the sheet by name or 0-based index (defaults to first).
        """
        return await get_session().call(
            "read_cells", doc_id=doc_id, range=range, sheet=sheet, formula=formula
        )

    @mcp.tool()
    async def list_sheets(doc_id: str) -> dict:
        """List worksheet names in a Calc document as {sheets: [...], count}."""
        return await get_session().call("list_sheets", doc_id=doc_id)

    @mcp.tool()
    async def add_sheet(doc_id: str, name: str, index: int | None = None) -> dict:
        """Add a worksheet by name (appended, or at `index`). Returns {name, count}."""
        return await get_session().call(
            "add_sheet", doc_id=doc_id, name=name, index=index
        )

    @mcp.tool()
    async def rename_sheet(doc_id: str, sheet: str | int, name: str) -> dict:
        """Rename a worksheet (selected by current name or 0-based index).

        Returns {old_name, name}. Useful for renaming the default "Sheet1" on a
        new Calc document.
        """
        return await get_session().call(
            "rename_sheet", doc_id=doc_id, sheet=sheet, name=name
        )

    @mcp.tool()
    async def delete_sheet(doc_id: str, sheet: str | int) -> dict:
        """Delete a worksheet by name or 0-based index. Returns {deleted, count}.

        Refuses to delete the only remaining sheet.
        """
        return await get_session().call("delete_sheet", doc_id=doc_id, sheet=sheet)

    @mcp.tool()
    async def style_cells(
        doc_id: str,
        range: str,
        sheet: str | int | None = None,
        bold: bool | None = None,
        italic: bool | None = None,
        color: str | None = None,
        fill: str | None = None,
        size: float | None = None,
        font: str | None = None,
        align: str | None = None,
        number_format: str | None = None,
        wrap: bool | None = None,
    ) -> dict:
        """Format a cell range (e.g. "A1:E1"). bold/italic, text `color`
        (hex "#RRGGBB" or "auto" to reset to automatic font colour), cell
        `fill` (hex or "auto" to clear), `size` (pt), `font`, `align`
        (left|center|right), `number_format` (a Calc format code, e.g.
        "$#,##0", "0.0%", "$#,##0;[RED]($#,##0)"), and `wrap` (text wrapping).
        Only the args you pass are applied.
        """
        return await get_session().call(
            "style_cells",
            doc_id=doc_id,
            range=range,
            sheet=sheet,
            bold=bold,
            italic=italic,
            color=color,
            fill=fill,
            size=size,
            font=font,
            align=align,
            number_format=number_format,
            wrap=wrap,
        )

    @mcp.tool()
    async def set_column_width(
        doc_id: str, columns: str, width_cm: float, sheet: str | int | None = None
    ) -> dict:
        """Set the width (cm) of a column or column span, e.g. "A" or "A:E"."""
        return await get_session().call(
            "set_column_width",
            doc_id=doc_id,
            columns=columns,
            width_cm=width_cm,
            sheet=sheet,
        )

    @mcp.tool()
    async def set_validation(
        doc_id: str,
        range: str,
        values: list[str] | None = None,
        sheet: str | int | None = None,
        allow_blank: bool = True,
        show_dropdown: bool = True,
        alert: str = "stop",
        error_title: str | None = None,
        error_message: str | None = None,
    ) -> dict:
        """Set or clear a dropdown list validation rule on a cell range.

        Pass `values` (e.g. ["Open", "In Progress", "Done"]) to restrict the
        range to those entries; omit `values` (or pass null/[]) to clear
        validation. `allow_blank` permits empty cells (default true);
        `show_dropdown` shows the in-cell list arrow (default true); `alert`
        controls invalid input handling: "stop" (or "reject", default) rejects
        other values, "warning" (or "warn") warns, "info" notifies, "none"
        disables the error dialog.
        """
        return await get_session().call(
            "set_validation",
            doc_id=doc_id,
            range=range,
            values=values,
            sheet=sheet,
            allow_blank=allow_blank,
            show_dropdown=show_dropdown,
            alert=alert,
            error_title=error_title,
            error_message=error_message,
        )

    @mcp.tool()
    async def insert_rows(
        doc_id: str, row: int, count: int = 1, sheet: str | int | None = None
    ) -> dict:
        """Insert `count` blank rows before 1-based `row` (shifting existing
        rows down and preserving formats/validation).
        """
        return await get_session().call(
            "insert_rows", doc_id=doc_id, row=row, count=count, sheet=sheet
        )

    @mcp.tool()
    async def delete_rows(
        doc_id: str, row: int, count: int = 1, sheet: str | int | None = None
    ) -> dict:
        """Delete `count` rows starting at 1-based `row`."""
        return await get_session().call(
            "delete_rows", doc_id=doc_id, row=row, count=count, sheet=sheet
        )

    @mcp.tool()
    async def insert_columns(
        doc_id: str, column: str, count: int = 1, sheet: str | int | None = None
    ) -> dict:
        """Insert `count` blank columns before `column` (e.g. "B", "AA"),
        shifting existing columns right and preserving formats/validation.
        """
        return await get_session().call(
            "insert_columns",
            doc_id=doc_id,
            column=column,
            count=count,
            sheet=sheet,
        )

    @mcp.tool()
    async def delete_columns(
        doc_id: str, column: str, count: int = 1, sheet: str | int | None = None
    ) -> dict:
        """Delete `count` columns starting at `column` (e.g. "B", "AA")."""
        return await get_session().call(
            "delete_columns",
            doc_id=doc_id,
            column=column,
            count=count,
            sheet=sheet,
        )

    @mcp.tool()
    async def freeze_panes(
        doc_id: str,
        rows: int = 0,
        columns: int = 0,
        sheet: str | int | None = None,
    ) -> dict:
        """Freeze the top `rows` rows and/or left `columns` columns on a sheet.

        Pass rows=0, columns=0 to unfreeze.
        """
        return await get_session().call(
            "freeze_panes",
            doc_id=doc_id,
            rows=rows,
            columns=columns,
            sheet=sheet,
        )
