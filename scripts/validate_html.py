#!/usr/bin/env python3
"""Validate a WeChat article HTML fragment. Standard library only."""
import argparse
import re
import sys
from pathlib import Path

CHECKS = [
    (r"<\s*(html|head|body)\b", "包含 html/head/body 标签，公众号正文只要片段"),
    (r"<\s*style\b", "包含 <style>，公众号会过滤掉"),
    (r"<\s*script\b", "包含 <script>，公众号不允许"),
    (r"\sclass\s*=", "包含 class 属性，样式必须内联"),
    (r"\son\w+\s*=", "包含事件处理属性"),
    (r"javascript\s*:", "包含 javascript: 链接"),
]


def validate(fragment):
    problems = [msg for pattern, msg in CHECKS if re.search(pattern, fragment, re.I)]
    if not fragment.strip():
        problems.append("内容为空")
    if len(fragment) > 20000:
        problems.append(f"HTML 长度 {len(fragment)} 字符，接近公众号正文上限，请精简")
    for src in re.findall(r'<img[^>]+src="([^"]+)"', fragment):
        if not src.startswith(("http://", "https://")):
            problems.append(f"正文图片还是本地路径，推草稿时需上传换链：{src}")
    return problems


def main(argv=None):
    p = argparse.ArgumentParser(description="校验公众号 HTML 片段")
    p.add_argument("input", help="HTML 片段文件路径")
    args = p.parse_args(argv)
    fragment = Path(args.input).read_text(encoding="utf-8")
    problems = validate(fragment)
    if problems:
        for problem in problems:
            print(f"问题：{problem}")
        return 1
    print(f"校验通过（{len(fragment)} 字符）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
