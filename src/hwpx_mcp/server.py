"""HWPX MCP Server — read, edit, and create HWPX documents."""

import argparse
import sys

from mcp.server.fastmcp import FastMCP

from .document_manager import DocumentManager

mcp = FastMCP(
    "hwpx-mcp",
    instructions="MCP server for reading, editing, and creating HWPX (한컴오피스) documents",
)

manager: DocumentManager = DocumentManager()


# ── Document lifecycle ────────────────────────────────────────────────

@mcp.tool()
def open_document(path: str) -> str:
    """Open a HWPX file. Returns a doc_id for subsequent operations."""
    doc_id = manager.open_document(path)
    return f"Opened document: doc_id={doc_id}"


@mcp.tool()
def create_document(doc_id: str | None = None) -> str:
    """Create a new empty HWPX document. Returns a doc_id."""
    doc_id = manager.create_document(doc_id)
    return f"Created new document: doc_id={doc_id}"


@mcp.tool()
def save_document(doc_id: str, path: str | None = None) -> str:
    """Save a document. If path is omitted, saves to the original location."""
    saved_path = manager.save_document(doc_id, path)
    return f"Saved document {doc_id} to {saved_path}"


@mcp.tool()
def close_document(doc_id: str) -> str:
    """Close a document and release it from memory."""
    manager.close_document(doc_id)
    return f"Closed document {doc_id}"


@mcp.tool()
def list_open_documents() -> dict[str, str | None]:
    """List all currently open documents with their doc_ids and file paths."""
    docs = manager.list_documents()
    if not docs:
        return {"message": "No open documents"}
    return docs


# ── Reading ───────────────────────────────────────────────────────────

@mcp.tool()
def get_document_text(doc_id: str, format: str = "text") -> str:
    """Get document content as text, html, or markdown.

    Args:
        doc_id: Document identifier.
        format: Output format — "text", "html", or "markdown".
    """
    doc = manager.get_document(doc_id)
    if format == "html":
        return doc.export_html(include_tables=True)
    elif format == "markdown":
        return doc.export_markdown(include_tables=True)
    else:
        return doc.export_text(include_tables=True)


@mcp.tool()
def get_document_info(doc_id: str) -> dict:
    """Get structural summary of a document (sections, paragraphs, etc.)."""
    doc = manager.get_document(doc_id)
    sections = doc.sections
    total_paragraphs = len(doc.paragraphs)

    section_info = []
    for i, sec in enumerate(sections):
        section_info.append({
            "section_index": i,
            "paragraph_count": len(sec.paragraphs),
        })

    return {
        "total_sections": len(sections),
        "total_paragraphs": total_paragraphs,
        "sections": section_info,
    }


@mcp.tool()
def list_paragraphs(doc_id: str) -> list[dict]:
    """List all paragraphs with their index and a text preview.

    Note: Paragraph indices may change after add/remove operations.
    Always call this to get current indices before using remove_paragraph.
    """
    doc = manager.get_document(doc_id)
    result = []
    for i, para in enumerate(doc.paragraphs):
        text = para.text or ""
        preview = text[:100] + ("..." if len(text) > 100 else "")
        result.append({"index": i, "preview": preview})
    return result


# ── Editing ───────────────────────────────────────────────────────────

@mcp.tool()
def add_paragraph(doc_id: str, text: str) -> str:
    """Add a paragraph with the given text to the end of the document."""
    doc = manager.get_document(doc_id)
    doc.add_paragraph(text)
    return f"Added paragraph: {text[:80]}{'...' if len(text) > 80 else ''}"


@mcp.tool()
def remove_paragraph(doc_id: str, paragraph_index: int) -> str:
    """Remove a paragraph by index. Use list_paragraphs first to get current indices."""
    doc = manager.get_document(doc_id)
    paragraphs = doc.paragraphs
    if paragraph_index < 0 or paragraph_index >= len(paragraphs):
        raise IndexError(
            f"Paragraph index {paragraph_index} out of range "
            f"(0-{len(paragraphs) - 1})"
        )
    doc.remove_paragraph(paragraph_index)
    return f"Removed paragraph at index {paragraph_index}"


@mcp.tool()
def add_table(
    doc_id: str,
    rows: int,
    cols: int,
    cell_data: list[list[str]] | None = None,
) -> str:
    """Add a table to the document.

    Args:
        doc_id: Document identifier.
        rows: Number of rows.
        cols: Number of columns.
        cell_data: Optional 2D list of cell text values (rows × cols).
    """
    doc = manager.get_document(doc_id)
    table = doc.add_table(rows=rows, cols=cols)

    if cell_data:
        for r, row_data in enumerate(cell_data):
            for c, text in enumerate(row_data):
                if r < rows and c < cols:
                    table.set_cell_text(r, c, text)

    return f"Added {rows}×{cols} table"


@mcp.tool()
def replace_text(doc_id: str, old_text: str, new_text: str) -> str:
    """Replace all occurrences of old_text with new_text across the document."""
    doc = manager.get_document(doc_id)
    count = doc.replace_text_in_runs(old_text, new_text)
    return f"Replaced {count} occurrence(s) of '{old_text}' with '{new_text}'"


@mcp.tool()
def set_header_footer(
    doc_id: str,
    header_text: str | None = None,
    footer_text: str | None = None,
) -> str:
    """Set header and/or footer text for the document."""
    doc = manager.get_document(doc_id)
    result = []
    if header_text is not None:
        doc.set_header_text(header_text, page_type="BOTH")
        result.append(f"header='{header_text}'")
    if footer_text is not None:
        doc.set_footer_text(footer_text, page_type="BOTH")
        result.append(f"footer='{footer_text}'")
    if not result:
        return "No header or footer text provided"
    return f"Set {', '.join(result)}"


# ── Search ────────────────────────────────────────────────────────────

@mcp.tool()
def find_by_tag(doc_id: str, tag: str) -> list[dict]:
    """Find XML elements in the document by tag name.

    Useful for inspecting low-level document structure.
    """
    import io
    import tempfile
    import zipfile

    from hwpx import ObjectFinder

    doc = manager.get_document(doc_id)
    raw = doc.to_bytes()
    zf = zipfile.ZipFile(io.BytesIO(raw))
    finder = ObjectFinder(zf)

    results = []
    for elem in finder.iter(tag=tag):
        results.append({
            "tag": elem.tag,
            "hierarchy": elem.hierarchy,
            "text": elem.text,
        })

    return results if results else [{"message": f"No elements found with tag '{tag}'"}]


# ── Entry point ───────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="HWPX MCP Server")
    parser.add_argument(
        "--allowed-dirs",
        nargs="*",
        help="Restrict file access to these directories",
    )
    args = parser.parse_args()

    global manager
    manager = DocumentManager(allowed_dirs=args.allowed_dirs)

    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
