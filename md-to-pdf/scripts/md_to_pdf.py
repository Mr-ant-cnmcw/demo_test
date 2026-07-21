#!/usr/bin/env python3
"""
Convert a Markdown file (with LaTeX math) to PDF via HTML + headless browser.
LaTeX math ($...$ and $$...$$) is converted to readable Unicode math symbols.

Usage:
    python md_to_pdf.py <input.md> [--output <output.pdf>]

Requirements:
    pip install markdown

Platform notes:
    Windows → Microsoft Edge (built-in)
    macOS/Linux → google-chrome / chromium (must be installed)
    Fallback → fpdf2 (pip install fpdf2) — plain text, no HTML rendering
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# ---------------------------------------------------------------------------
# LaTeX → Unicode math converter
# ---------------------------------------------------------------------------

# Greek letters
GREEK = {
    'alpha': 'α', 'beta': 'β', 'gamma': 'γ', 'Gamma': 'Γ', 'delta': 'δ',
    'Delta': 'Δ', 'epsilon': 'ε', 'varepsilon': 'ε', 'zeta': 'ζ', 'eta': 'η',
    'theta': 'θ', 'Theta': 'Θ', 'vartheta': 'ϑ', 'iota': 'ι', 'kappa': 'κ',
    'lambda': 'λ', 'Lambda': 'Λ', 'mu': 'μ', 'nu': 'ν', 'xi': 'ξ', 'Xi': 'Ξ',
    'pi': 'π', 'Pi': 'Π', 'rho': 'ρ', 'sigma': 'σ', 'Sigma': 'Σ', 'tau': 'τ',
    'upsilon': 'υ', 'phi': 'φ', 'Phi': 'Φ', 'varphi': 'ϕ', 'chi': 'χ',
    'psi': 'ψ', 'Psi': 'Ψ', 'omega': 'ω', 'Omega': 'Ω',
}

# Math symbols
SYMBOLS = {
    'infty': '∞', 'pm': '±', 'mp': '∓', 'times': '×', 'cdot': '·',
    'div': '÷', 'ast': '∗', 'star': '⋆', 'circ': '∘', 'bullet': '•',
    'approx': '≈', 'sim': '∼', 'simeq': '≃', 'cong': '≅', 'equiv': '≡',
    'neq': '≠', 'propto': '∝', 'leq': '≤', 'geq': '≥', 'll': '≪', 'gg': '≫',
    'partial': '∂', 'nabla': '∇', 'int': '∫', 'iint': '∬', 'iiint': '∭',
    'oint': '∮', 'sum': '∑', 'prod': '∏', 'coprod': '∐',
    'to': '→', 'rightarrow': '→', 'Rightarrow': '⇒', 'leftarrow': '←',
    'Leftarrow': '⇐', 'leftrightarrow': '↔', 'uparrow': '↑', 'downarrow': '↓',
    'mapsto': '↦', 'longrightarrow': '⟶', 'Longrightarrow': '⟹',
    'parallel': '∥', 'perp': '⊥', 'angle': '∠', 'triangle': '△',
    'therefore': '∴', 'because': '∵', 'forall': '∀', 'exists': '∃',
    'neg': '¬', 'wedge': '∧', 'vee': '∨', 'cap': '∩', 'cup': '∪',
    'subset': '⊂', 'supset': '⊃', 'subseteq': '⊆', 'supseteq': '⊇',
    'in': '∈', 'notin': '∉', 'ni': '∋', 'emptyset': '∅', 'varnothing': '∅',
    'Re': 'ℜ', 'Im': 'ℑ', 'aleph': 'ℵ', 'hbar': 'ℏ', 'ell': 'ℓ',
    'langle': '⟨', 'rangle': '⟩', 'lceil': '⌈', 'rceil': '⌉',
    'lfloor': '⌊', 'rfloor': '⌋',
}

# Unicode superscript and subscript translation tables
UNICODE_SUPER = str.maketrans({
    '0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴',
    '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹',
    '+': '⁺', '-': '⁻', '=': '⁼', '(': '⁽', ')': '⁾',
    'n': 'ⁿ', 'i': 'ⁱ', 'a': 'ᵃ', 'b': 'ᵇ', 'c': 'ᶜ',
    'd': 'ᵈ', 'e': 'ᵉ', 'f': 'ᶠ', 'g': 'ᵍ', 'h': 'ʰ',
    'k': 'ᵏ', 'l': 'ˡ', 'm': 'ᵐ', 'o': 'ᵒ', 'p': 'ᵖ',
    'r': 'ʳ', 's': 'ˢ', 't': 'ᵗ', 'u': 'ᵘ', 'v': 'ᵛ',
    'w': 'ʷ', 'x': 'ˣ', 'y': 'ʸ', 'z': 'ᶻ',
})

UNICODE_SUB = str.maketrans({
    '0': '₀', '1': '₁', '2': '₂', '3': '₃', '4': '₄',
    '5': '₅', '6': '₆', '7': '₇', '8': '₈', '9': '₉',
    '+': '₊', '-': '₋', '=': '₌', '(': '₍', ')': '₎',
    'a': 'ₐ', 'e': 'ₑ', 'h': 'ₕ', 'i': 'ᵢ', 'j': 'ⱼ',
    'k': 'ₖ', 'l': 'ₗ', 'm': 'ₘ', 'n': 'ₙ', 'o': 'ₒ',
    'p': 'ₚ', 'r': 'ᵣ', 's': 'ₛ', 't': 'ₜ', 'u': 'ᵤ',
    'v': 'ᵥ', 'x': 'ₓ',
})

COMMON_FRAC = {
    '1/2': '½', '1/3': '⅓', '2/3': '⅔', '1/4': '¼', '3/4': '¾',
    '1/5': '⅕', '2/5': '⅖', '3/5': '⅗', '4/5': '⅘',
}


def _is_translatable(content, trans_table):
    """Check if content can be reasonably converted to unicode super/sub."""
    if len(content) > 6:
        return False
    translatable = sum(1 for c in content if c in trans_table)
    return translatable >= len(content) * 0.7


def convert_latex_to_unicode(latex: str) -> str:
    """Convert simple LaTeX math expressions to Unicode math symbols."""
    s = latex.strip()

    # Remove \displaystyle, \left, \right
    s = s.replace('\\displaystyle', '')
    s = s.replace('\\left', '').replace('\\right', '')

    # Handle LaTeX spacing commands
    s = s.replace('\\qquad', '  ')   # 2em → double space
    s = s.replace('\\quad', ' ')     # 1em → single space
    s = s.replace('\\,', '')         # thin space → remove (cleaner in output)
    s = s.replace('\\;', ' ')        # thick space → single space
    s = s.replace('\\!', '')         # negative thin space → remove

    # Handle \text{...} → keep inner content
    s = re.sub(r'\\text\{([^}]*)\}', r'\1', s)

    # Handle \mathbf → <b> (do early to eliminate nested braces)
    s = re.sub(r'\\mathbf\{([^}]+)\}', r'<b>\1</b>', s)

    # Handle \frac{a}{b} (do BEFORE \boxed to eliminate nested braces)
    def replace_frac(m):
        num = m.group(1).strip()
        den = m.group(2).strip()
        key = num + '/' + den
        if key in COMMON_FRAC:
            return COMMON_FRAC[key]
        if den == '2':
            return num + '⁄₂'
        if den == '3':
            return num + '⁄₃'
        if den == '4':
            return num + '⁄₄'
        return '(' + num + ')/(' + den + ')'

    s = re.sub(r'\\frac\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}',
               replace_frac, s)

    # Handle \sqrt{a} → √(a) (do BEFORE \boxed)
    def replace_sqrt(m):
        return '√(' + m.group(1) + ')'
    s = re.sub(r'\\sqrt\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}', replace_sqrt, s)

    # Handle \sqrt[n]{a} → ⁿ√(a)
    def replace_nsqrt(m):
        n = m.group(1)
        inner = m.group(2)
        n_sup = str.maketrans('0123456789', '⁰¹²³⁴⁵⁶⁷⁸⁹')
        return n.translate(n_sup) + '√(' + inner + ')'
    s = re.sub(r'\\sqrt\[([^\]]+)\]\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}', replace_nsqrt, s)

    # Handle \boxed{...} → bordered span (AFTER \frac & \sqrt to avoid nesting issues)
    def replace_boxed(m):
        return '<span style="border:1.5px solid #2c3e50;padding:1px 6px;border-radius:2px;">' + m.group(1) + '</span>'
    s = re.sub(r'\\boxed\{([^{}]*(?:\{[^{}]*\}[^{}]*)*)\}', replace_boxed, s)

    # Handle superscripts: ^{...} and ^single_char
    def replace_sup(m):
        content = m.group(1)
        if _is_translatable(content, UNICODE_SUPER):
            return content.translate(UNICODE_SUPER)
        return '^(' + content + ')'

    s = re.sub(r'\^\{([^}]+)\}', replace_sup, s)
    s = re.sub(r'\^([a-zA-Z0-9])', lambda m: m.group(1).translate(UNICODE_SUPER), s)

    # Handle subscripts: _{...} and _single_char
    def replace_sub(m):
        content = m.group(1)
        if _is_translatable(content, UNICODE_SUB):
            return content.translate(UNICODE_SUB)
        return '_(' + content + ')'

    s = re.sub(r'_\{([^}]+)\}', replace_sub, s)
    s = re.sub(r'_([a-zA-Z0-9])', lambda m: m.group(1).translate(UNICODE_SUB), s)

    # Replace Greek letters
    for tex, uni in sorted(GREEK.items(), key=lambda x: -len(x[0])):
        s = s.replace('\\' + tex + ' ', uni + ' ')
        s = s.replace('\\' + tex, uni)
        if s.endswith('\\' + tex):
            s = s[:-len('\\' + tex)] + uni

    # Replace math symbols
    for tex, uni in sorted(SYMBOLS.items(), key=lambda x: -len(x[0])):
        s = s.replace('\\' + tex, uni)

    # Handle common math functions
    for func in ['sin', 'cos', 'tan', 'cot', 'sec', 'csc',
                 'arcsin', 'arccos', 'arctan',
                 'sinh', 'cosh', 'tanh',
                 'log', 'ln', 'lg', 'exp', 'lim', 'max', 'min',
                 'det', 'dim', 'gcd', 'hom', 'ker']:
        s = s.replace('\\' + func + ' ', func + ' ')
        s = s.replace('\\' + func, func)

    # Handle accents: \hat, \vec, \bar, \dot, \ddot
    s = re.sub(r'\\hat\{([^}]+)\}', r'\1̂', s)
    s = re.sub(r'\\vec\{([^}]+)\}', r'\1⃗', s)
    s = re.sub(r'\\bar\{([^}]+)\}', r'\1̄', s)
    s = re.sub(r'\\dot\{([^}]+)\}', r'\1̇', s)
    s = re.sub(r'\\ddot\{([^}]+)\}', r'\1̈', s)

    # Handle \over (alternative fraction)
    s = re.sub(r'\{([^}]+)\\over\s*([^}]+)\}', r'(\1)/(\2)', s)

    return s.strip()


def render_math_in_text(text: str) -> str:
    """Find and convert all LaTeX math ($...$ and $$...$$) to Unicode."""
    # Display math: $$ ... $$
    def render_display(match):
        latex = match.group(1)
        converted = convert_latex_to_unicode(latex)
        return f'<div style="text-align:center;margin:12px 0;font-size:1.1em;">{converted}</div>'

    text = re.sub(r'\$\$\s*(.+?)\s*\$\$', render_display, text, flags=re.DOTALL)

    # Inline math: $ ... $
    def render_inline(match):
        latex = match.group(1)
        converted = convert_latex_to_unicode(latex)
        return f'<span style="font-style:italic;">{converted}</span>'

    text = re.sub(r'\$(.+?)\$', render_inline, text)

    return text


# ---------------------------------------------------------------------------
# Styling – tweak to match your brand / preference
# ---------------------------------------------------------------------------

CSS_STYLE = r"""
body {
    font-family: "Microsoft YaHei", "PingFang SC", "Segoe UI", "Helvetica Neue", Arial, sans-serif;
    line-height: 1.9;
    max-width: 820px;
    margin: 32px auto;
    padding: 8px 16px;
    color: #333;
    font-size: 11pt;
}
h1 { font-size: 1.6em; border-bottom: 2px solid #2c3e50; padding-bottom: 6px; color: #2c3e50; }
h2 { font-size: 1.3em; margin-top: 28px; color: #34495e; }
h3 { font-size: 1.1em; color: #555; }
h4, h5, h6 { color: #555; }
hr { border: none; border-top: 1px solid #ddd; margin: 28px 0; }
blockquote {
    border-left: 3px solid #3498db;
    padding: 6px 14px;
    margin: 14px 0;
    background: #f0f7fb;
    color: #555;
}
code {
    background: #f4f4f4;
    padding: 2px 5px;
    border-radius: 3px;
    font-family: "Cascadia Code", "Fira Code", "Consolas", "Courier New", monospace;
    font-size: 0.9em;
}
pre {
    background: #f8f8f8;
    border: 1px solid #e0e0e0;
    border-radius: 4px;
    padding: 12px 16px;
    overflow-x: auto;
    font-size: 0.85em;
    line-height: 1.5;
}
pre code { background: none; padding: 0; }
strong { color: #2c3e50; }
table {
    border-collapse: collapse;
    width: 100%;
    margin: 16px 0;
}
th, td {
    border: 1px solid #ddd;
    padding: 6px 10px;
    text-align: left;
}
th { background: #f5f5f5; font-weight: 600; }
p { margin: 8px 0; }
ul, ol { padding-left: 24px; }
li { margin: 4px 0; }
a { color: #2980b9; }
"""

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def find_browser() -> str | None:
    """Return path to a headless-capable browser, or None."""
    # Windows: Edge is always present
    candidates: list[str] = []
    if sys.platform == "win32":
        candidates = [
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        ]
    # macOS / Linux
    for name in ("google-chrome", "chromium", "chromium-browser", "google-chrome-stable"):
        if (p := shutil.which(name)):
            candidates.append(p)

    for c in candidates:
        if os.path.isfile(c) or shutil.which(c):
            return c
    return None


def md_to_html(md_path: str) -> str:
    """Convert a markdown file (with LaTeX math) to a self-contained HTML string."""
    import markdown

    with open(md_path, "r", encoding="utf-8") as fh:
        md_text = fh.read()

    # Protect code blocks and inline code from math rendering
    code_blocks = []
    def save_code(match):
        code_blocks.append(match.group(0))
        return f'%%CODEBLOCK{len(code_blocks)-1}%%'
    md_text = re.sub(r'```.*?```', save_code, md_text, flags=re.DOTALL)
    md_text = re.sub(r'`[^`]+`', save_code, md_text)

    # Convert LaTeX math to Unicode before standard markdown processing
    md_text = render_math_in_text(md_text)

    # Restore code blocks
    for i, block in enumerate(code_blocks):
        md_text = md_text.replace(f'%%CODEBLOCK{i}%%', block)

    body = markdown.markdown(
        md_text,
        extensions=["extra", "codehilite", "toc"],
    )

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>{CSS_STYLE}</style>
</head>
<body>
{body}
</body>
</html>"""


def print_via_browser(html_path: str, pdf_path: str, browser: str) -> bool:
    """Print HTML to PDF using a headless browser. Returns True on success."""
    abs_html = os.path.abspath(html_path)
    abs_pdf = os.path.abspath(pdf_path)

    # Normalise path separators for the file:// URL
    file_url = "file:///" + abs_html.replace("\\", "/")

    cmd = [
        browser,
        "--headless",
        "--disable-gpu",
        f"--print-to-pdf={abs_pdf}",
        "--no-pdf-header-footer",
        file_url,
    ]

    # Chrome/Chromium need --disable-gpu on some platforms; Edge tolerates it.
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode != 0:
            print(f"[WARN] Browser exited with code {result.returncode}")
            if result.stderr.strip():
                print(result.stderr[:500])
    except subprocess.TimeoutExpired:
        print("[WARN] Browser timed out")
        return False
    except FileNotFoundError:
        print(f"[WARN] Browser not found at '{browser}'")
        return False

    return os.path.isfile(abs_pdf) and os.path.getsize(abs_pdf) > 0


def print_via_fpdf2(md_path: str, pdf_path: str):
    """Fallback: convert MD → plain-text PDF using fpdf2 (no HTML rendering)."""
    try:
        from fpdf import FPDF
    except ImportError:
        print("[WARN] fpdf2 is not installed. Install it with: pip install fpdf2")
        print("  Cannot generate PDF without either a browser or fpdf2.")
        sys.exit(1)

    with open(md_path, "r", encoding="utf-8") as fh:
        lines = fh.readlines()

    pdf = FPDF()
    pdf.add_page()
    font_path = (r"C:\Windows\Fonts\msyh.ttc" if sys.platform == "win32"
                 and os.path.exists(r"C:\Windows\Fonts\msyh.ttc")
                 else None)
    if font_path:
        pdf.add_font("YaHei", "", font_path, uni=True)
    else:
        pdf.add_font("YaHei", "", r"C:\Windows\Fonts\msyh.ttc", uni=True)
    pdf.set_font("YaHei", size=10)

    for line in lines:
        line = line.rstrip()
        if line == "":
            pdf.ln(6)
            continue
        pdf.multi_cell(0, 5.5, line)
        pdf.ln(1)

    pdf.output(pdf_path)
    return True


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Convert Markdown to PDF (supports LaTeX math)")
    parser.add_argument("input", help="Path to the input .md file")
    parser.add_argument("--output", "-o", help="Path to the output .pdf file (default: same as input)")
    args = parser.parse_args()

    md_path = os.path.abspath(args.input)
    if not os.path.isfile(md_path):
        print(f"[ERROR] File not found: {md_path}")
        sys.exit(1)

    # Determine output path
    if args.output:
        pdf_path = os.path.abspath(args.output)
    else:
        pdf_path = str(Path(md_path).with_suffix(".pdf"))

    print(f"[Input]  {md_path}")
    print(f"[Output] {pdf_path}")

    # Step 1: MD → HTML (with LaTeX → Unicode math rendering)
    print("... Converting Markdown -> HTML (LaTeX → Unicode math) ...")
    html_text = md_to_html(md_path)

    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".html", delete=False, encoding="utf-8"
    ) as tmp:
        tmp.write(html_text)
        html_path = tmp.name

    try:
        # Step 2: HTML → PDF
        browser = find_browser()
        if browser:
            print(f"[Browser] {browser}")
            ok = print_via_browser(html_path, pdf_path, browser)
            if ok:
                size_kb = os.path.getsize(pdf_path) / 1024
                print(f"[OK] PDF saved ({size_kb:.0f} KB): {pdf_path}")
            else:
                print("[WARN] Browser printing failed - falling back to fpdf2 ...")
                print_via_fpdf2(md_path, pdf_path)
                print(f"[OK] PDF saved (plain text): {pdf_path}")
        else:
            print("[INFO] No headless browser found - falling back to fpdf2 ...")
            print_via_fpdf2(md_path, pdf_path)
            print(f"[OK] PDF saved (plain text): {pdf_path}")
    finally:
        # Clean up temp HTML
        try:
            os.unlink(html_path)
        except OSError:
            pass


if __name__ == "__main__":
    main()
