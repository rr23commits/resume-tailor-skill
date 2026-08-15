#!/usr/bin/env python3
"""Export an approved Markdown resume without changing its source."""

import argparse
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

from draft_resume import DRAFT_NAME, STATE_RE, draft_path, draft_state


URL_RE = re.compile(r"https?://[^\s)]+|[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}")
MD_LINK_RE = re.compile(r"\[([^\]]+)\]\((https?://[^)]+)\)")
HASH_RE = re.compile(r"^- approved-sha256: ([0-9a-f]{64})$", re.MULTILINE)


def source_hash(path):
    import hashlib

    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def approved_source(draft_dir):
    draft = draft_path(draft_dir)
    if draft_state(draft_dir) not in {"USER APPROVED", "EXPORTED"}:
        raise PermissionError("USER APPROVED is required before export.")
    record = (Path(draft_dir) / "application.md").read_text(encoding="utf-8")
    expected = HASH_RE.search(record)
    if not expected or source_hash(draft) != expected.group(1):
        raise ValueError("Approved Markdown source has changed or is missing its approval hash.")
    return draft


def display_text(text):
    return MD_LINK_RE.sub(r"\1", text)


def markdown_lines(text):
    lines = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("<!--"):
            continue
        clean = re.sub(r"^(#{1,3}|-)\s+", "", line).replace("**", "")
        lines.append(display_text(clean))
    return lines


def add_hyperlink(paragraph, text, target):
    relationship = paragraph.part.relate_to(target, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), relationship)
    run = OxmlElement("w:r")
    properties = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "0563C1")
    properties.append(color)
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    properties.append(underline)
    run.append(properties)
    value = OxmlElement("w:t")
    value.text = text
    run.append(value)
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


def add_linked_text(paragraph, text):
    cursor = 0
    for match in MD_LINK_RE.finditer(text):
        if match.start() > cursor:
            add_linked_text(paragraph, text[cursor:match.start()])
        add_hyperlink(paragraph, match.group(1), match.group(2))
        cursor = match.end()
    for match in URL_RE.finditer(text, cursor):
        start = match.start()
        end = match.end()
        if start > cursor:
            paragraph.add_run(text[cursor:start])
        visible = match.group(0)
        add_hyperlink(paragraph, visible, visible if visible.startswith("http") else f"mailto:{visible}")
        cursor = end
    if cursor < len(text):
        paragraph.add_run(text[cursor:])


def link_targets(text):
    targets = [target for _, target in MD_LINK_RE.findall(text)]
    scrubbed = MD_LINK_RE.sub("", text)
    targets.extend(URL_RE.findall(scrubbed))
    return targets


def link_spans(text):
    visible = display_text(text)
    spans = [(len(display_text(text[:match.start()])), len(display_text(text[:match.start()])) + len(match.group(1)), match.group(2)) for match in MD_LINK_RE.finditer(text)]
    spans.extend((match.start(), match.end(), match.group(0)) for match in URL_RE.finditer(visible))
    return spans


def normalize_for_parity(text):
    translation = str.maketrans({
        "\u2013": "-",
        "\u2014": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u00a0": " ",
        "\f": " ",
        "?": "-",
    })
    return " ".join(text.translate(translation).lower().split())


def pdf_text_normalize(text):
    translation = str.maketrans({
        "\u2013": "-",
        "\u2014": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u00a0": " ",
    })
    return text.translate(translation)


def export_docx(markdown, output):
    document = Document()
    section = document.sections[0]
    section.top_margin = section.bottom_margin = Inches(0.55)
    section.left_margin = section.right_margin = Inches(0.6)
    style = document.styles["Normal"]
    style.font.name = "Aptos"
    style.font.size = Pt(9.2)
    style.paragraph_format.space_after = Pt(1)
    style.paragraph_format.line_spacing = 1.05
    heading = document.styles["Heading 1"]
    heading.font.name, heading.font.size, heading.font.bold = "Aptos", Pt(10.5), True
    heading.paragraph_format.space_before, heading.paragraph_format.space_after = Pt(6), Pt(1)
    subheading = document.styles["Heading 2"]
    subheading.font.name, subheading.font.size, subheading.font.bold = "Aptos", Pt(9.7), True
    subheading.paragraph_format.space_before, subheading.paragraph_format.space_after = Pt(3), Pt(0.5)
    for raw in markdown.splitlines():
        line = raw.strip()
        if not line or line.startswith("<!--"):
            continue
        if line.startswith("# "):
            paragraph = document.add_paragraph()
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = paragraph.add_run(line[2:])
            run.bold, run.font.size = True, Pt(17)
            paragraph.paragraph_format.space_after = Pt(1)
        elif line.startswith("## "):
            paragraph = document.add_paragraph(style="Heading 1")
            run = paragraph.add_run(line[3:])
        elif line.startswith("- "):
            paragraph = document.add_paragraph(style="List Bullet")
            paragraph.paragraph_format.left_indent = Inches(0.18)
            paragraph.paragraph_format.first_line_indent = Inches(-0.12)
            paragraph.paragraph_format.space_after = Pt(0.5)
            add_linked_text(paragraph, line[2:])
        else:
            paragraph = document.add_paragraph()
            is_subheading = line.startswith("### ")
            if is_subheading:
                paragraph.style = "Heading 2"
            else:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER if "@" in line and "|" in line else WD_ALIGN_PARAGRAPH.LEFT
                paragraph.paragraph_format.space_after = Pt(2)
            add_linked_text(paragraph, re.sub(r"^###\s+", "", line))
    output.parent.mkdir(parents=True, exist_ok=True)
    document.save(output)


def pdf_escape(text):
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def wrap(line, width=102):
    words, rows, current = line.split(), [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if current and len(candidate) > width:
            rows.append(current)
            current = word
        else:
            current = candidate
    return rows + ([current] if current else [])


def export_pdf(markdown, output):
    rendered_lines = []
    for raw in markdown.splitlines():
        line = raw.strip()
        if not line or line.startswith("<!--"):
            continue
        kind = "body"
        if line.startswith("# "):
            kind = "name"
        elif line.startswith("## "):
            kind = "section"
        elif line.startswith("### "):
            kind = "subheading"
        elif line.startswith("- "):
            kind = "bullet"
        elif "@" in line and "|" in line:
            kind = "contact"
        clean = re.sub(r"^(#{1,3}|-)\s+", "", line).replace("**", "")
        visible = pdf_text_normalize(display_text(clean))
        rows = wrap(visible) or [visible]
        rendered_lines.append((kind, rows, link_spans(clean)))
    objects = {
        3: "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        4: "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>",
    }
    page_data, next_id = [], 5
    def block_height(kind, rows):
        line_height = {"name": 20, "contact": 12, "section": 18, "subheading": 14, "bullet": 11.5, "body": 12}.get(kind, 12)
        before = {"name": 0, "contact": 0, "section": 6, "subheading": 3, "bullet": 0, "body": 0}.get(kind, 0)
        return before + line_height * len(rows) + (3 if kind in {"name", "contact", "section", "subheading"} else 1)

    def grouped_height(index):
        kind, rows, _ = rendered_lines[index]
        total = block_height(kind, rows)
        if kind == "section" and index + 1 < len(rendered_lines) and rendered_lines[index + 1][0] == "subheading":
            return total + grouped_height(index + 1)
        if kind == "subheading":
            index += 1
            while index < len(rendered_lines) and rendered_lines[index][0] == "bullet":
                total += block_height(*rendered_lines[index][:2])
                index += 1
        return total

    page, y = [], 742
    for index, (kind, rows, spans) in enumerate(rendered_lines):
        line_height = {"name": 20, "contact": 12, "section": 18, "subheading": 14, "bullet": 11.5, "body": 12}.get(kind, 12)
        before = {"name": 0, "contact": 0, "section": 6, "subheading": 3, "bullet": 0, "body": 0}.get(kind, 0)
        height = block_height(kind, rows)
        required = grouped_height(index) if kind in {"section", "subheading"} else height
        if y - required < 48 and page:
            page_data.append(page)
            page, y = [], 754
        y -= before
        page.append((kind, rows, spans, y, line_height))
        y -= line_height * len(rows) + (3 if kind in {"name", "contact", "section", "subheading"} else 1)
    if page or not page_data:
        page_data.append(page)
    next_id = 4
    next_id = 5
    assembled_pages = []
    for page_lines in page_data:
        page_id, content_id = next_id, next_id + 1
        next_id += 2
        commands, annotations = [], []
        for kind, rows, spans, y, line_height in page_lines:
            font, size, x = ("F1", 9.2, 50)
            if kind == "name":
                font, size = "F2", 17
            elif kind == "contact":
                font, size = "F1", 9.2
            elif kind == "section":
                font, size = "F2", 10.5
            elif kind == "subheading":
                font, size = "F2", 9.7
            for index, line in enumerate(rows):
                row_y = y - index * line_height
                if kind in {"name", "contact"}:
                    # Center the compact identity block without changing its reading order.
                    x = max(50, 306 - (len(line) * size * 0.24))
                elif kind == "bullet":
                    x = 64
                    if index == 0:
                        commands.append(f"BT /F1 9.2 Tf 50 {row_y:.1f} Td (-) Tj ET")
                else:
                    x = 50
                value = pdf_escape(line.encode("latin-1", "replace").decode("latin-1"))
                commands.append(f"BT /{font} {size} Tf {x:.1f} {row_y:.1f} Td ({value}) Tj ET")
            if kind == "section":
                commands.append(f"0.35 w 50 {y - 3:.1f} m 562 {y - 3:.1f} l S")
            cursor = 0
            for row_index, row in enumerate(rows):
                row_end = cursor + len(row)
                row_y = y - row_index * line_height
                row_x = max(50, 306 - (len(row) * size * 0.24)) if kind in {"name", "contact"} else 64 if kind == "bullet" else 50
                for start, end, target in spans:
                    if start < row_end and end > cursor:
                        left = row_x + (max(start, cursor) - cursor) * size * 0.48
                        right = row_x + (min(end, row_end) - cursor) * size * 0.48 + 2
                        annotation_id = next_id
                        next_id += 1
                        target = target if target.startswith("http") else f"mailto:{target}"
                        objects[annotation_id] = f"<< /Type /Annot /Subtype /Link /Rect [{left:.1f} {row_y - 2:.1f} {right:.1f} {row_y + 11:.1f}] /Border [0 0 0] /A << /S /URI /URI ({pdf_escape(target)}) >> >>"
                        annotations.append(annotation_id)
                cursor = row_end + 1
        stream = "\n".join(commands)
        objects[content_id] = f"<< /Length {len(stream.encode('latin-1'))} >>\nstream\n{stream}\nendstream"
        assembled_pages.append((page_id, content_id, annotations))
    objects[2] = "<< /Type /Pages /Kids [" + " ".join(f"{page_id} 0 R" for page_id, _, _ in assembled_pages) + f"] /Count {len(assembled_pages)} >>"
    objects[1] = "<< /Type /Catalog /Pages 2 0 R >>"
    for page_id, content_id, annotations in assembled_pages:
        annots = " /Annots [" + " ".join(f"{item} 0 R" for item in annotations) + "]" if annotations else ""
        objects[page_id] = f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {content_id} 0 R{annots} >>"
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("wb") as file:
        file.write(b"%PDF-1.4\n")
        offsets = [0]
        for number in range(1, max(objects) + 1):
            offsets.append(file.tell())
            file.write(f"{number} 0 obj\n{objects[number]}\nendobj\n".encode("latin-1"))
        start = file.tell()
        file.write(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
        file.writelines(f"{offset:010d} 00000 n \n".encode() for offset in offsets[1:])
        file.write(f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode())


def extract_docx_text(path):
    return "\n".join(paragraph.text for paragraph in Document(path).paragraphs)


def extract_pdf_text(path):
    return subprocess.run(["pdftotext", str(path), "-"], check=True, capture_output=True, text=True).stdout


def parity_errors(markdown, exported):
    available = normalize_for_parity(exported)
    errors = []
    for line in markdown_lines(markdown):
        for row in wrap(line):
            if normalize_for_parity(row) not in available:
                errors.append(line)
                break
    return errors


def required_link_errors(docx_path, pdf_path, markdown):
    links = link_targets(markdown)
    if not links:
        return []
    with zipfile.ZipFile(docx_path) as archive:
        rels = archive.read("word/_rels/document.xml.rels").decode("utf-8")
    pdf = pdf_path.read_bytes().decode("latin-1")
    return [link for link in links if link not in rels or link not in pdf]


def visible_link_errors(markdown, docx_text, pdf_text):
    labels = [label for label, _ in MD_LINK_RE.findall(markdown)]
    errors = []
    for label in labels:
        normalized = normalize_for_parity(label)
        if normalized not in normalize_for_parity(docx_text):
            errors.append(f"DOCX missing visible link label: {label}")
        if normalized not in normalize_for_parity(pdf_text):
            errors.append(f"PDF missing visible link label: {label}")
    return errors


def visual_qa(pdf_path, qa_dir):
    qa_dir.mkdir(exist_ok=True)
    if not shutil.which("pdftoppm"):
        raise RuntimeError("pdftoppm is required for PDF visual QA.")
    subprocess.run(["pdftoppm", "-png", str(pdf_path), str(qa_dir / "page")], check=True, capture_output=True)
    images = sorted(qa_dir.glob("page-*.png"))
    if not images:
        raise RuntimeError("PDF visual QA did not render any pages.")
    return images


def export(draft_dir):
    draft = approved_source(draft_dir)
    markdown = draft.read_text(encoding="utf-8")
    source_before = draft.read_bytes()
    output_dir = Path(draft_dir)
    docx_path, pdf_path = output_dir / "resume.docx", output_dir / "resume.pdf"
    try:
        export_docx(markdown, docx_path)
        export_pdf(markdown, pdf_path)
        docx_text, pdf_text = extract_docx_text(docx_path), extract_pdf_text(pdf_path)
        errors = parity_errors(markdown, docx_text) + parity_errors(markdown, pdf_text)
        errors += visible_link_errors(markdown, docx_text, pdf_text)
        errors += required_link_errors(docx_path, pdf_path, markdown)
        if errors:
            raise ValueError("Export parity/check failure: " + "; ".join(errors))
        images = visual_qa(pdf_path, output_dir / ".export-qa")
        if draft.read_bytes() != source_before:
            raise RuntimeError("Export modified the approved Markdown source.")
        record_path = output_dir / "application.md"
        record_path.write_text(STATE_RE.sub("- state: EXPORTED", record_path.read_text(encoding="utf-8"), count=1), encoding="utf-8")
    except Exception:
        for path in (docx_path, pdf_path):
            path.unlink(missing_ok=True)
        raise
    return {"docx": docx_path, "pdf": pdf_path, "pdf_pages": images, "docx_visual_qa": "unavailable: LibreOffice is not installed"}


def main():
    parser = argparse.ArgumentParser(description="Export an approved resume draft to DOCX and PDF.")
    parser.add_argument("draft_dir", type=Path)
    args = parser.parse_args()
    result = export(args.draft_dir)
    print(result["docx"])
    print(result["pdf"])


if __name__ == "__main__":
    main()
