"""Build the Word version of the spec from its Markdown source.

Usage (run inside docs/spec):
    python build_spec.py spec_v1.1.md "I2C_轉換板_產品規格_v1.1_中文.docx"

Steps:
  1. pandoc converts the Markdown, using the v1.0 Word file as the style
     reference (fonts, heading colours, page size, header and footer).
  2. pandoc also copies unused parts from the reference file (old images and a
     bare 'word/media/' folder entry), which makes Word report the file as
     corrupt. This script rebuilds the ZIP without those parts and repairs
     [Content_Types].xml.
  3. The reference file lacks the "Table" and "Compact" styles pandoc uses,
     and its headings have no keep-with-next. These are added to styles.xml
     (grid borders, blue header row, headings kept with the following block).
"""
import re
import subprocess
import sys
import zipfile
from pathlib import Path

REFERENCE_DOCX = "I2C_轉換板_產品規格_v1.0_中文.docx"


def run_pandoc(src: Path, dst: Path) -> None:
    """Convert Markdown to docx with the v1.0 document as the style template."""
    subprocess.run(
        ["pandoc", str(src), "-f", "markdown", "-t", "docx",
         f"--reference-doc={REFERENCE_DOCX}", "--resource-path=.", "-o", str(dst)],
        check=True,
    )


def referenced_targets(zin: zipfile.ZipFile) -> set:
    """Collect every part path that a .rels file points to (internal targets only)."""
    refs = set()
    for name in zin.namelist():
        if not name.endswith(".rels"):
            continue
        base = Path(name).parent.parent  # 'word/_rels/x.rels' -> 'word'
        xml = zin.read(name).decode("utf-8")
        for tag in re.findall(r"<Relationship\b[^>]*>", xml):
            if 'TargetMode="External"' in tag:
                continue
            target = re.search(r'Target="([^"]+)"', tag).group(1)
            path = target.lstrip("/") if target.startswith("/") else (base / target).as_posix()
            refs.add(path)
    return refs


# v1.0 brand colour (heading / table header) and a light grid colour.
HEADER_FILL = "2E75B6"
GRID = "BFBFBF"

# Table style pandoc refers to ("Table"); missing in the v1.0 reference file.
TABLE_STYLE = (
    '<w:style w:type="table" w:customStyle="1" w:styleId="Table">'
    '<w:name w:val="Table"/><w:qFormat/>'
    '<w:pPr><w:spacing w:before="30" w:after="30"/></w:pPr>'
    '<w:rPr><w:sz w:val="19"/><w:szCs w:val="19"/></w:rPr>'
    '<w:tblPr><w:tblBorders>'
    + "".join(f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="{GRID}"/>'
              for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
    + '</w:tblBorders><w:tblCellMar>'
    '<w:top w:w="40" w:type="dxa"/><w:left w:w="90" w:type="dxa"/>'
    '<w:bottom w:w="40" w:type="dxa"/><w:right w:w="90" w:type="dxa"/>'
    '</w:tblCellMar></w:tblPr>'
    '<w:tblStylePr w:type="firstRow"><w:rPr><w:b/><w:color w:val="FFFFFF"/></w:rPr>'
    f'<w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="{HEADER_FILL}"/></w:tcPr></w:tblStylePr>'
    '</w:style>'
)

# Paragraph style pandoc uses inside table cells and tight lists ("Compact").
COMPACT_STYLE = (
    '<w:style w:type="paragraph" w:customStyle="1" w:styleId="Compact">'
    '<w:name w:val="Compact"/><w:basedOn w:val="Normal"/><w:qFormat/>'
    '<w:pPr><w:spacing w:before="20" w:after="20"/></w:pPr>'
    '</w:style>'
)

# Keep headings on the same page as what follows them.
HEADING_PPR = '<w:pPr><w:keepNext/><w:keepLines/><w:spacing w:before="{b}" w:after="120"/></w:pPr>'


def patch_styles(xml: str) -> str:
    """Add missing table/compact styles and keep-with-next on headings."""
    if 'w:styleId="Table"' not in xml:
        xml = xml.replace("</w:styles>", TABLE_STYLE + "</w:styles>")
    if 'w:styleId="Compact"' not in xml:
        xml = xml.replace("</w:styles>", COMPACT_STYLE + "</w:styles>")
    # pandoc writes its own heading styles AND keeps the reference file's ones,
    # so each heading style can appear twice; Word uses the last. Patch them all.
    for sid, before in (("Heading1", 360), ("Heading2", 240), ("Heading3", 200)):
        ppr = HEADING_PPR.format(b=before)

        def add_keep(m, ppr=ppr):
            body = m.group(2)
            if "<w:keepNext" in body:
                return m.group(0)
            if "<w:pPr>" in body:  # existing pPr: add the keep flags at its start
                body = body.replace("<w:pPr>", "<w:pPr><w:keepNext/><w:keepLines/>", 1)
            elif "<w:rPr>" in body:  # pPr goes right before rPr (schema order)
                body = body.replace("<w:rPr>", ppr + "<w:rPr>", 1)
            else:
                body += ppr
            return m.group(1) + body + m.group(3)

        xml = re.sub(r'(<w:style [^>]*w:styleId="%s"[^>]*>)(.*?)(</w:style>)' % sid, add_keep, xml, flags=re.S)
    return xml


def clean_docx(path: Path) -> list:
    """Drop folder entries and unreferenced media, then fix content types."""
    tmp = path.with_suffix(".tmp")
    removed = []
    with zipfile.ZipFile(path) as zin:
        refs = referenced_targets(zin)
        keep = []
        for name in zin.namelist():
            is_folder = name.endswith("/")
            is_orphan_media = name.startswith("word/media/") and name not in refs
            if is_folder or is_orphan_media:
                removed.append(name)
            else:
                keep.append(name)

        ct = zin.read("[Content_Types].xml").decode("utf-8")
        # Remove Override entries for parts that no longer exist (incl. the folder entry).
        for name in removed:
            ct = re.sub(r'<Override PartName="/%s"[^>]*/>' % re.escape(name), "", ct)
        # Make sure common image extensions have a default content type.
        for ext, mime in (("png", "image/png"), ("jpg", "image/jpeg"), ("jpeg", "image/jpeg")):
            if f'Extension="{ext}"' not in ct:
                ct = ct.replace("<Default ", f'<Default Extension="{ext}" ContentType="{mime}" /><Default ', 1)

        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
            for name in keep:
                if name == "[Content_Types].xml":
                    data = ct.encode("utf-8")
                elif name == "word/styles.xml":
                    data = patch_styles(zin.read(name).decode("utf-8")).encode("utf-8")
                else:
                    data = zin.read(name)
                zout.writestr(name, data)
    tmp.replace(path)
    return removed


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    # Word keeps an owner file "~$<name minus first 2 chars>" while the document is open,
    # and the .docx itself cannot be overwritten then.
    lock = dst.with_name("~$" + dst.name[2:])
    if lock.exists():
        try:
            with open(dst, "r+b"):
                pass  # writable: the lock file is just stale
        except OSError:
            sys.exit(f"{dst} is open in Word; close it and run again.")
    run_pandoc(src, dst)
    removed = clean_docx(dst)
    print(f"built {dst}; removed {len(removed)} unused part(s): {removed}")


if __name__ == "__main__":
    main()
