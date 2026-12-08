#!/usr/bin/env python3
"""Extract plain text / light Markdown from .txt, .md and .docx.

Standard library only. PDF is intentionally not handled here; convert it
with the documents tooling first, then feed the Markdown in.
"""
import argparse
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}


def from_docx(path):
    with zipfile.ZipFile(path) as zf:
        xml = zf.read("word/document.xml")
    root = ElementTree.fromstring(xml)
    paragraphs = []
    for para in root.iter(f"{{{NS['w']}}}p"):
        style = para.find(".//w:pStyle", NS)
        style_val = style.get(f"{{{NS['w']}}}val", "") if style is not None else ""
        text = "".join(node.text or "" for node in para.iter(f"{{{NS['w']}}}t"))
        if not text.strip():
            continue
        match = re.search(r"Heading(\d)|标题\s*(\d)", style_val)
        if match:
            level = int(match.group(1) or match.group(2))
            paragraphs.append("#" * min(level + 1, 6) + " " + text)
        else:
            paragraphs.append(text)
    return "\n\n".join(paragraphs)


def main(argv=None):
    p = argparse.ArgumentParser(description="从 txt/md/docx 提取文本为 Markdown")
    p.add_argument("input", help="输入文件（.txt / .md / .docx）")
    p.add_argument("-o", "--output", help="输出 Markdown 路径（默认打印到 stdout）")
    args = p.parse_args(argv)
    path = Path(args.input)
    suffix = path.suffix.lower()
    if suffix == ".docx":
        text = from_docx(path)
    elif suffix in (".txt", ".md", ".markdown"):
        text = path.read_text(encoding="utf-8")
    else:
        print(f"不支持 {suffix}；PDF 请先用文档工具转成 Markdown", file=sys.stderr)
        return 2
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
        print(f"已写入 {args.output}（{len(text)} 字符）")
    else:
        sys.stdout.write(text + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
