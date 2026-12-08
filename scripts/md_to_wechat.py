#!/usr/bin/env python3
"""Convert a Markdown subset to WeChat Official Account inline-style HTML.

Standard library only. Output is a body fragment (no html/head/body, no
<style>, no class attributes) suitable for the WeChat editor and draft API.
"""
import argparse
import html
import re
import sys
from pathlib import Path

THEMES = {
    "minimal": {"name": "极简黑白", "accent": "#222222", "soft": "#f5f5f5", "text": "#333333", "muted": "#888888"},
    "green": {"name": "青绿", "accent": "#0e7c66", "soft": "#eef7f4", "text": "#2f3a37", "muted": "#7a8a85"},
    "blue": {"name": "深蓝", "accent": "#1d4e89", "soft": "#eef3fa", "text": "#2b3440", "muted": "#7c8798"},
    "warm": {"name": "暖纸", "accent": "#b25b2e", "soft": "#faf3ec", "text": "#40362e", "muted": "#9a8a7d"},
}


def inline(text, theme, links):
    """Render inline Markdown: code, images, links, bold, italic."""
    stash = []

    def keep(rendered):
        stash.append(rendered)
        return f"\x00{len(stash) - 1}\x00"

    text = re.sub(r"`([^`]+)`", lambda m: keep(
        f'<code style="background:{theme["soft"]};padding:2px 6px;border-radius:4px;'
        f'font-size:14px;color:{theme["accent"]};">{html.escape(m.group(1))}</code>'), text)
    text = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", lambda m: keep(
        f'<img src="{html.escape(m.group(2), quote=True)}" alt="{html.escape(m.group(1), quote=True)}" '
        f'style="max-width:100%;height:auto;display:block;margin:16px auto;border-radius:8px;" />'), text)

    def link(m):
        label, url = m.group(1), m.group(2)
        if url.startswith(("http://", "https://")):
            links.append((label, url))
            return keep(f'<span style="color:{theme["accent"]};">{html.escape(label)}'
                        f'<sup style="font-size:11px;">[{len(links)}]</sup></span>')
        return keep(html.escape(label))

    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, text)
    text = html.escape(text)
    text = re.sub(r"\*\*([^*]+)\*\*", r'<strong style="color:#111111;">\1</strong>', text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", text)
    text = re.sub(r"\x00(\d+)\x00", lambda m: stash[int(m.group(1))], text)
    return text


def convert(md, theme_key="minimal"):
    theme = THEMES[theme_key]
    links = []
    out = []
    lines = md.replace("\r\n", "\n").split("\n")
    i = 0
    para = []

    def flush_para():
        if para:
            body = inline("".join(para), theme, links)
            out.append(f'<p style="margin:0 0 16px;line-height:1.85;font-size:16px;'
                       f'color:{theme["text"]};letter-spacing:0.3px;">{body}</p>')
            para.clear()

    while i < len(lines):
        line = lines[i].rstrip()
        stripped = line.strip()
        if stripped.startswith("```"):
            flush_para()
            code = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            out.append(f'<pre style="background:{theme["soft"]};padding:14px 16px;border-radius:8px;'
                       f'overflow-x:auto;margin:0 0 16px;"><code style="font-size:13px;line-height:1.6;'
                       f'color:{theme["text"]};">{html.escape(chr(10).join(code))}</code></pre>')
        elif re.match(r"^#{1,6}\s", stripped):
            flush_para()
            level = len(stripped) - len(stripped.lstrip("#"))
            text = inline(stripped[level:].strip(), theme, links)
            if level == 1:
                out.append(f'<h1 style="font-size:22px;line-height:1.4;color:#111111;margin:8px 0 20px;">{text}</h1>')
            elif level == 2:
                out.append(f'<h2 style="font-size:19px;line-height:1.45;color:#111111;margin:28px 0 14px;'
                           f'padding-left:10px;border-left:4px solid {theme["accent"]};">{text}</h2>')
            else:
                out.append(f'<h3 style="font-size:17px;line-height:1.5;color:{theme["accent"]};margin:22px 0 10px;">{text}</h3>')
        elif stripped in ("---", "***", "___"):
            flush_para()
            out.append(f'<hr style="border:none;border-top:1px solid {theme["soft"]};margin:28px 0;" />')
        elif stripped.startswith(">"):
            flush_para()
            quote = [stripped.lstrip("> ")]
            while i + 1 < len(lines) and lines[i + 1].strip().startswith(">"):
                i += 1
                quote.append(lines[i].strip().lstrip("> "))
            body = inline("".join(quote), theme, links)
            out.append(f'<blockquote style="margin:0 0 16px;padding:12px 16px;background:{theme["soft"]};'
                       f'border-left:3px solid {theme["accent"]};color:{theme["text"]};'
                       f'line-height:1.8;font-size:15px;">{body}</blockquote>')
        elif re.match(r"^([-*+]|\d+[.)])\s", stripped):
            flush_para()
            ordered = bool(re.match(r"^\d+[.)]\s", stripped))
            items = []
            while i < len(lines) and re.match(r"^\s*([-*+]|\d+[.)])\s", lines[i]):
                items.append(re.sub(r"^\s*([-*+]|\d+[.)])\s", "", lines[i]).strip())
                i += 1
            i -= 1
            tag = "ol" if ordered else "ul"
            lis = "".join(f'<li style="margin:0 0 8px;line-height:1.8;">{inline(x, theme, links)}</li>' for x in items)
            out.append(f'<{tag} style="margin:0 0 16px;padding-left:22px;font-size:16px;color:{theme["text"]};">{lis}</{tag}>')
        elif stripped == "":
            flush_para()
        else:
            para.append(stripped)
        i += 1
    flush_para()

    if links:
        refs = "".join(
            f'<p style="margin:0 0 6px;font-size:13px;color:{theme["muted"]};line-height:1.6;word-break:break-all;">'
            f'[{n}] {html.escape(label)}：{html.escape(url)}</p>'
            for n, (label, url) in enumerate(links, 1))
        out.append(f'<section style="margin-top:32px;padding-top:16px;border-top:1px solid {theme["soft"]};">{refs}</section>')

    return (f'<section style="max-width:677px;margin:0 auto;padding:8px 4px;'
            f'font-family:-apple-system,BlinkMacSystemFont,\'PingFang SC\',\'Microsoft YaHei\',sans-serif;">'
            + "".join(out) + "</section>")


def wrap_preview(fragment, title="公众号排版预览"):
    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title></head>
<body style="margin:0;background:#ececec;font-family:-apple-system,'PingFang SC',sans-serif;">
<div style="max-width:720px;margin:0 auto;padding:16px;">
<button id="copy" style="display:block;margin:0 auto 16px;padding:10px 22px;border:none;border-radius:8px;background:#07c160;color:#fff;font-size:15px;cursor:pointer;">复制排版内容</button>
<div id="article" style="background:#fff;padding:24px 20px;border-radius:8px;">{fragment}</div>
</div>
<script>
document.getElementById('copy').onclick = async () => {{
  const node = document.getElementById('article').firstElementChild;
  const blob = new Blob([node.outerHTML], {{type: 'text/html'}});
  await navigator.clipboard.write([new ClipboardItem({{'text/html': blob}})]);
  document.getElementById('copy').textContent = '已复制，去公众号编辑器粘贴';
}};
</script></body></html>
"""


def main(argv=None):
    p = argparse.ArgumentParser(description="Markdown 转公众号内联样式 HTML")
    p.add_argument("input", nargs="?", help="Markdown 文件路径")
    p.add_argument("-o", "--output", help="输出 HTML 片段路径（默认打印到 stdout）")
    p.add_argument("--theme", choices=sorted(THEMES), default="minimal",
                   help="主题：minimal 极简黑白 / green 青绿 / blue 深蓝 / warm 暖纸")
    p.add_argument("--preview", help="同时生成带复制按钮的预览页路径")
    p.add_argument("--list-themes", action="store_true", help="列出主题后退出")
    args = p.parse_args(argv)
    if args.list_themes:
        for key, t in THEMES.items():
            print(f"{key}\t{t['name']}")
        return 0
    if not args.input:
        p.error("缺少 Markdown 文件路径")
    md = Path(args.input).read_text(encoding="utf-8")
    fragment = convert(md, args.theme)
    if args.output:
        Path(args.output).write_text(fragment, encoding="utf-8")
        print(f"已写入 {args.output}（{len(fragment)} 字符）")
    else:
        sys.stdout.write(fragment + "\n")
    if args.preview:
        Path(args.preview).write_text(wrap_preview(fragment), encoding="utf-8")
        print(f"预览页已写入 {args.preview}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
