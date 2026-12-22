"""PDF du rapport, en une colonne, sans coupure de mot."""

from __future__ import annotations

import re
from pathlib import Path

from fpdf import FPDF
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "Rapport_Projet5_ALPHANET.md"
OUTPUT = ROOT / "Rapport_Projet5_ALPHANET.pdf"
FONT = Path(r"C:\Windows\Fonts\arial.ttf")
FONT_BOLD = Path(r"C:\Windows\Fonts\arialbd.ttf")
FONT_ITALIC = Path(r"C:\Windows\Fonts\ariali.ttf")


class Report(FPDF):
    def footer(self):
        self.set_y(-12)
        self.set_font("Body", "", 9)
        self.set_text_color(80, 80, 80)
        self.cell(0, 6, f"{self.page_no()}", align="C")
        self.set_text_color(0, 0, 0)


def _rows(block: list[str]) -> list[list[str]]:
    parsed = []
    for line in block:
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells and set("".join(cells)) <= set("-: "):
            continue
        parsed.append(cells)
    return parsed


def _ensure(pdf: Report, height: float) -> None:
    if pdf.get_y() + height > pdf.h - 16:
        pdf.add_page()


def _write_rich(pdf: Report, text: str, size: float, height: float) -> None:
    pdf.set_font("Body", "", size)
    pdf.multi_cell(pdf.epw, height, text, markdown=True, new_x="LMARGIN", new_y="NEXT")


def _table(pdf: Report, rows: list[list[str]]) -> None:
    if not rows:
        return
    columns = max(len(row) for row in rows)
    rows = [row + [""] * (columns - len(row)) for row in rows]
    size = 9 if columns <= 6 else 8
    line_h = 4.6
    pdf.set_font("Body", "", size)
    pad = 1.6
    minima = []
    for index in range(columns):
        widest = 8
        for row in rows:
            for word in row[index].replace("/", " / ").split():
                widest = max(widest, pdf.get_string_width(word) + pad * 2)
        minima.append(widest)
    if sum(minima) > pdf.epw and size > 8:
        size = 8
        pdf.set_font("Body", "", size)
        minima = []
        for index in range(columns):
            widest = 8
            for row in rows:
                for word in row[index].replace("/", " / ").split():
                    widest = max(widest, pdf.get_string_width(word) + pad * 2)
            minima.append(widest)
    extra = max(0, pdf.epw - sum(minima))
    weights = []
    for index in range(columns):
        weights.append(sum(len(row[index]) for row in rows) + 1)
    total_weight = sum(weights)
    widths = [minima[i] + extra * weights[i] / total_weight for i in range(columns)]

    def row_height(row: list[str], bold: bool) -> float:
        pdf.set_font("Body", "B" if bold else "", size)
        needed = line_h
        for index, cell in enumerate(row):
            lines = pdf.multi_cell(widths[index] - pad, line_h, cell or " ", dry_run=True, output="LINES")
            needed = max(needed, line_h * max(1, len(lines)) + 1.2)
        return needed

    def paint(row: list[str], bold: bool, fill: bool) -> None:
        height = row_height(row, bold)
        x0, y0 = pdf.get_x(), pdf.get_y()
        pdf.set_fill_color(232, 236, 240)
        for index, cell in enumerate(row):
            x = x0 + sum(widths[:index])
            pdf.rect(x, y0, widths[index], height, style="FD" if fill else "D")
            pdf.set_xy(x + pad / 2, y0 + 0.4)
            pdf.set_font("Body", "B" if bold else "", size)
            pdf.multi_cell(widths[index] - pad, line_h, cell or " ")
        pdf.set_xy(x0, y0 + height)

    header = rows[0]
    body = rows[1:]
    _ensure(pdf, row_height(header, True) + (row_height(body[0], False) if body else 0) + 2)
    paint(header, True, True)
    for row in body:
        height = row_height(row, False)
        if pdf.get_y() + height > pdf.h - 16:
            pdf.add_page()
            paint(header, True, True)
        paint(row, False, False)
    pdf.ln(2)


def build() -> Path:
    pdf = Report(format="A4")
    pdf.set_auto_page_break(True, margin=16)
    pdf.set_margins(16, 16, 16)
    pdf.add_font("Body", "", str(FONT))
    pdf.add_font("Body", "B", str(FONT_BOLD))
    pdf.add_font("Body", "I", str(FONT_ITALIC))
    pdf.add_page()
    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        if line.startswith("|"):
            block = []
            while index < len(lines) and lines[index].startswith("|"):
                block.append(lines[index])
                index += 1
            _table(pdf, _rows(block))
            continue
        if line.startswith("```"):
            index += 1
            code = []
            while index < len(lines) and not lines[index].startswith("```"):
                code.append(lines[index])
                index += 1
            index += 1
            pdf.set_font("Body", "", 9)
            for command in code:
                _ensure(pdf, 6)
                pdf.cell(pdf.epw, 5, command)
                pdf.ln(5)
            pdf.ln(1)
            continue
        image = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", line.strip())
        if image:
            caption, relative = image.groups()
            picture = ROOT / relative
            with Image.open(picture) as picture_file:
                aspect = picture_file.height / picture_file.width
            caption_h = 8
            image_h = pdf.epw * aspect
            available = pdf.h - pdf.get_y() - 18 - caption_h
            if image_h > available:
                pdf.add_page()
                available = pdf.h - pdf.get_y() - 18 - caption_h
            if image_h > available:
                image_h = available
            pdf.image(str(picture), w=image_h / aspect, h=image_h)
            pdf.ln(1)
            pdf.set_font("Body", "I", 9)
            pdf.multi_cell(pdf.epw, 4.5, caption)
            pdf.ln(2)
            index += 1
            continue
        if line.startswith("#"):
            level = len(line) - len(line.lstrip("#"))
            title = line[level:].strip()
            size = {1: 16, 2: 13, 3: 11}.get(level, 11)
            _ensure(pdf, 18)
            pdf.ln(1 if level > 1 else 0)
            pdf.set_font("Body", "B", size)
            pdf.multi_cell(pdf.epw, size * 0.45, title)
            pdf.ln(1)
            index += 1
            continue
        if line.startswith("- "):
            _ensure(pdf, 8)
            _write_rich(pdf, "• " + line[2:].strip(), 10.5, 5)
            index += 1
            continue
        numbered = re.match(r"(\d+)\. (.*)", line)
        if numbered:
            _ensure(pdf, 8)
            _write_rich(pdf, f"{numbered.group(1)}. {numbered.group(2)}", 10.5, 5)
            index += 1
            continue
        if not line.strip():
            pdf.ln(1.5)
            index += 1
            continue
        paragraph = [line.strip()]
        index += 1
        while index < len(lines) and lines[index].strip() and not lines[index].startswith(("#", "|", "-", "```", "!")) and not re.match(r"\d+\. ", lines[index]):
            paragraph.append(lines[index].strip())
            index += 1
        _write_rich(pdf, " ".join(paragraph), 10.5, 5)
    pdf.output(str(OUTPUT))
    return OUTPUT


if __name__ == "__main__":
    print(build())
