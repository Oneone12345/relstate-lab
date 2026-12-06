"""把论文用的 Markdown 转成 DOCX（无 LaTeX 环境时的可读排版版本）。

支持：# / ## / ### 标题、段落、管道表格、![图](路径)、**粗体**、`代码`、
> 引用块、- 列表、1. 有序列表。够用即可，不做通用 Markdown 解析。

用法：python tools/md2docx.py paper/en/paper_en.md paper/en/paper_en.docx
"""
import os
import re
import sys

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt

BOLD = re.compile(r"\*\*(.+?)\*\*")
CODE = re.compile(r"`([^`]+)`")


def add_runs(p, text):
    """处理 **加粗** 与 `代码`。"""
    pos = 0
    for m in re.finditer(r"\*\*(.+?)\*\*|`([^`]+)`", text):
        if m.start() > pos:
            p.add_run(text[pos:m.start()])
        if m.group(1) is not None:
            r = p.add_run(m.group(1)); r.bold = True
        else:
            r = p.add_run(m.group(2)); r.font.name = "Consolas"
        pos = m.end()
    if pos < len(text):
        p.add_run(text[pos:])


def split_row(line):
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    return cells


def main():
    src, dst = sys.argv[1], sys.argv[2]
    base = os.path.dirname(os.path.abspath(src))
    lines = open(src, encoding="utf-8").read().splitlines()
    doc = Document()
    doc.styles["Normal"].font.name = "Times New Roman"
    doc.styles["Normal"].font.size = Pt(10.5)

    i = 0
    while i < len(lines):
        ln = lines[i].rstrip()

        if not ln.strip():
            i += 1; continue

        # 图片
        m = re.match(r"!\[(.*?)\]\((.+?)\)", ln)
        if m:
            path = os.path.join(base, m.group(2))
            if os.path.exists(path):
                doc.add_picture(path, width=Inches(5.6))
                doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                cap = doc.add_paragraph(m.group(1))
                cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                cap.runs[0].italic = True
                cap.runs[0].font.size = Pt(9)
            else:
                doc.add_paragraph(f"[缺图：{m.group(2)}]")
            i += 1; continue

        # 表格
        if ln.strip().startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:\-|]+\|$", lines[i + 1].strip()):
            header = split_row(ln)
            i += 2
            body = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                body.append(split_row(lines[i])); i += 1
            t = doc.add_table(rows=1, cols=len(header))
            t.style = "Light Grid Accent 1"
            for j, h in enumerate(header):
                cell = t.rows[0].cells[j]
                cell.text = ""
                add_runs(cell.paragraphs[0], h)
                for r in cell.paragraphs[0].runs:
                    r.bold = True
            for row in body:
                cells = t.add_row().cells
                for j, v in enumerate(row[:len(header)]):
                    cells[j].text = ""
                    add_runs(cells[j].paragraphs[0], v)
            doc.add_paragraph()
            continue

        # 标题
        if ln.startswith("### "):
            doc.add_heading(BOLD.sub(r"\1", ln[4:]), level=3)
        elif ln.startswith("## "):
            doc.add_heading(BOLD.sub(r"\1", ln[3:]), level=2)
        elif ln.startswith("# "):
            h = doc.add_heading(BOLD.sub(r"\1", ln[2:]), level=1)
            h.alignment = WD_ALIGN_PARAGRAPH.CENTER
        # 引用块
        elif ln.startswith("> "):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.3)
            add_runs(p, ln[2:])
            for r in p.runs:
                r.italic = True
        # 列表
        elif re.match(r"^\s*[-*]\s+", ln):
            p = doc.add_paragraph(style="List Bullet")
            add_runs(p, re.sub(r"^\s*[-*]\s+", "", ln))
        elif re.match(r"^\s*\d+\.\s+", ln):
            p = doc.add_paragraph(style="List Number")
            add_runs(p, re.sub(r"^\s*\d+\.\s+", "", ln))
        # 普通段落
        else:
            p = doc.add_paragraph()
            add_runs(p, ln)
        i += 1

    doc.save(dst)
    print(f"-> {dst}")


if __name__ == "__main__":
    sys.exit(main())
