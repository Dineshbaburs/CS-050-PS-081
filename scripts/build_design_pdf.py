"""Build submission-ready PDF (docs/design-document.pdf) from docs/design-document.md.

Uses Python standard library Markdown -> print-styled HTML conversion and headless
Microsoft Edge or Google Chrome (--print-to-pdf) so no third-party pip packages
are required.
"""

from __future__ import annotations

import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
_DOC_MD = _REPO_ROOT / "docs" / "design-document.md"
_DOC_PDF = _REPO_ROOT / "docs" / "design-document.pdf"


def _find_browser_binary() -> str:
    candidates = [
        shutil.which("msedge"),
        shutil.which("chrome"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    for path in candidates:
        if path and Path(path).is_file():
            return str(path)
    raise RuntimeError(
        "Neither Microsoft Edge nor Google Chrome binary was found to export PDF."
    )


def _format_inline(text: str) -> str:
    escaped = html.escape(text, quote=False)
    # Handle LaTeX inline $...$ BEFORE emphasis so * and _ inside formulas stay intact
    math_tokens: list[str] = []

    def _clean_math(m: re.Match[str]) -> str:
        expr = m.group(1)
        expr = re.sub(r"\\text\{([^}]*)\}", r"\1", expr)
        expr = expr.replace(r"\{", "__LBRACE__").replace(r"\}", "__RBRACE__")
        expr = (
            expr.replace(r"\max", "max")
            .replace(r"\le", "≤")
            .replace(r"\ge", "≥")
            .replace(r"\times", "×")
            .replace(r"\in", "∈")
            .replace("_{\\text{effective}}", "_effective")
            .replace("_{effective}", "_effective")
            .replace("{", "")
            .replace("}", "")
            .replace("__LBRACE__", "{")
            .replace("__RBRACE__", "}")
        )
        token = f"__MATH_{len(math_tokens)}__"
        math_tokens.append(f"<span class='math'>{expr}</span>")
        return token

    escaped = re.sub(r"\$([^$]+?)\$", _clean_math, escaped)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    # Match Markdown italics *text* only when * is not surrounded by spaces (preserves a * b math)
    escaped = re.sub(r"(?<!\w)\*(?!\s)([^*\n]+?)(?<!\s)\*(?!\w)", r"<em>\1</em>", escaped)
    escaped = re.sub(r"`([^`]+?)`", r"<code>\1</code>", escaped)
    for idx, rendered in enumerate(math_tokens):
        escaped = escaped.replace(f"__MATH_{idx}__", rendered)
    return escaped


def _markdown_to_html(md_text: str, base_dir: Path) -> str:
    lines = md_text.splitlines()
    out: list[str] = []
    i = 0
    in_code = False

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("```"):
            if not in_code:
                in_code = True
                out.append("<pre><code>")
            else:
                in_code = False
                out.append("</code></pre>")
            i += 1
            continue

        if in_code:
            out.append(html.escape(line))
            i += 1
            continue

        if not stripped:
            i += 1
            continue

        if stripped == "---":
            out.append("<hr />")
            i += 1
            continue

        # Image: ![alt](path)
        img_match = re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", stripped)
        if img_match:
            alt, rel = img_match.group(1), img_match.group(2)
            img_uri = (base_dir / rel).resolve().as_uri()
            out.append(
                f"<figure><img src='{html.escape(img_uri)}' alt='{html.escape(alt)}' />"
                f"<figcaption>{html.escape(alt)}</figcaption></figure>"
            )
            i += 1
            continue

        # Headings
        h_match = re.match(r"^(#{1,3})\s+(.*)$", line)
        if h_match:
            lvl = len(h_match.group(1))
            out.append(f"<h{lvl}>{_format_inline(h_match.group(2))}</h{lvl}>")
            i += 1
            continue

        # Markdown Table
        if stripped.startswith("|") and i + 1 < len(lines) and lines[i + 1].strip().startswith("|---"):
            headers = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            out.append("<table><thead><tr>")
            for h in headers:
                out.append(f"<th>{_format_inline(h)}</th>")
            out.append("</tr></thead><tbody>")
            for r in rows:
                out.append("<tr>")
                for c in r:
                    out.append(f"<td>{_format_inline(c)}</td>")
                out.append("</tr>")
            out.append("</tbody></table>")
            continue

        # Ordered / Unordered lists (preserve nested sub-bullets inside numbered steps cleanly)
        if re.match(r"^\s*[-*]\s+", line) or re.match(r"^\s*\d+\.\s+", line):
            ordered = bool(re.match(r"^\s*\d+\.\s+", line))
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>")
            while i < len(lines):
                cur_line = lines[i]
                if not cur_line.strip():
                    break
                if ordered and re.match(r"^\d+\.\s+", cur_line):
                    item_text = re.sub(r"^\d+\.\s+", "", cur_line.strip())
                    out.append(f"<li>{_format_inline(item_text)}")
                    i += 1
                    sub_items: list[str] = []
                    while i < len(lines) and re.match(r"^\s{2,}[-*]\s+", lines[i]):
                        sub_items.append(re.sub(r"^\s*[-*]\s+", "", lines[i].strip()))
                        i += 1
                    if sub_items:
                        out.append("<ul>")
                        for sub in sub_items:
                            out.append(f"<li>{_format_inline(sub)}</li>")
                        out.append("</ul>")
                    out.append("</li>")
                elif not ordered and re.match(r"^\s*[-*]\s+", cur_line):
                    item_text = re.sub(r"^\s*[-*]\s+", "", cur_line.strip())
                    out.append(f"<li>{_format_inline(item_text)}</li>")
                    i += 1
                else:
                    break
            out.append(f"</{tag}>")
            continue

        # Paragraph (collect consecutive text lines)
        para: list[str] = [line]
        i += 1
        while (
            i < len(lines)
            and lines[i].strip()
            and not lines[i].strip().startswith(("#", "|", "---", "```", "![", "- ", "* "))
            and not re.match(r"^\s*\d+\.\s+", lines[i])
        ):
            para.append(lines[i])
            i += 1
        joined = "<br />\n".join(_format_inline(p.rstrip()) for p in para)
        out.append(f"<p>{joined}</p>")

    return "\n".join(out)


def build_pdf(md_path: Path = _DOC_MD, pdf_path: Path = _DOC_PDF) -> Path:
    browser = _find_browser_binary()
    body_html = _markdown_to_html(md_path.read_text(encoding="utf-8"), md_path.parent)
    full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>CS-050 PS-081 Consolidated Design Document</title>
<style>
  @page {{ size: A4; margin: 16mm 14mm; }}
  body {{
    font-family: 'Segoe UI', Arial, sans-serif;
    color: #1e293b;
    font-size: 10.2pt;
    line-height: 1.48;
    max-width: 100%;
  }}
  h1 {{ font-size: 18pt; color: #0f172a; border-bottom: 2px solid #0284c7; padding-bottom: 6px; margin-top: 0; }}
  h2 {{ font-size: 13pt; color: #0369a1; margin-top: 18px; border-bottom: 1px solid #cbd5e1; padding-bottom: 3px; page-break-after: avoid; }}
  h3 {{ font-size: 11pt; color: #0f172a; margin-top: 12px; page-break-after: avoid; }}
  p, li {{ margin: 5px 0; }}
  code {{ font-family: Consolas, monospace; font-size: 9pt; background: #f1f5f9; padding: 1px 4px; border-radius: 3px; }}
  .math {{ font-family: Cambria, 'Times New Roman', serif; font-style: italic; }}
  pre {{ background: #f8fafc; border: 1px solid #cbd5e1; padding: 8px; border-radius: 4px; font-size: 8.5pt; white-space: pre-wrap; }}
  table {{ width: 100%; border-collapse: collapse; margin: 10px 0; font-size: 9pt; page-break-inside: auto; }}
  th, td {{ border: 1px solid #cbd5e1; padding: 5px 7px; text-align: left; vertical-align: top; }}
  th {{ background: #e0f2fe; color: #0f172a; font-weight: 600; }}
  tr:nth-child(even) td {{ background: #f8fafc; }}
  figure {{ text-align: center; margin: 12px 0; page-break-inside: avoid; }}
  img {{ max-width: 96%; max-height: 360px; object-fit: contain; border: 1px solid #e2e8f0; border-radius: 4px; }}
  figcaption {{ font-size: 8.5pt; color: #475569; margin-top: 4px; }}
  hr {{ border: none; border-top: 1px solid #cbd5e1; margin: 12px 0; }}
</style>
</head>
<body>
{body_html}
</body>
</html>
"""
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tmp:
        tmp.write(full_html)
        tmp_html = Path(tmp.name)

    try:
        cmd = [
            browser,
            "--headless",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path.resolve()}",
            tmp_html.resolve().as_uri(),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.returncode != 0 or not pdf_path.is_file() or pdf_path.stat().st_size == 0:
            raise RuntimeError(f"PDF export failed (rc={proc.returncode}): {proc.stderr}")
    finally:
        if tmp_html.exists():
            os.unlink(tmp_html)

    return pdf_path


if __name__ == "__main__":
    out = build_pdf()
    print(f"PDF_BUILT: {out} ({out.stat().st_size} bytes)")
    sys.exit(0)
