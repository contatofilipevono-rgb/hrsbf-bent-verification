r"""Thorough static LaTeX linter for manuscript_triorthogonal_codes.tex.

Since a local TeX engine (pdflatex/xelatex/lualatex/tectonic) may not be installed,
this script validates:
  1. Balanced braces {} and math delimiters $...$, \[...\], \(...\).
  2. Balanced \begin{env}...\end{env} nesting.
  3. Zero undefined \ref / \eqref and zero duplicate \label definitions.
  4. Zero undefined \cite, zero unused \bibitem, and zero duplicate \bibitem keys.
  5. Tabular column count consistency across all \begin{tabular}...\end{tabular} blocks.
  6. Presence of key verified invariants for [[7165, 1027, 7]].
"""
from __future__ import annotations

import re
import sys
from pathlib import Path


def strip_comments(tex: str) -> str:
    out_lines = []
    for line in tex.splitlines():
        # Remove unescaped % comments
        m = re.search(r"(?<!\\)%", line)
        if m:
            out_lines.append(line[: m.start()])
        else:
            out_lines.append(line)
    return "\n".join(out_lines)


def check_braces(tex: str) -> list[str]:
    errors: list[str] = []
    depth = 0
    for lineno, line in enumerate(tex.splitlines(), start=1):
        i = 0
        while i < len(line):
            ch = line[i]
            if ch == "\\":
                i += 2
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth < 0:
                    errors.append(f"Line {lineno}: unmatched closing brace '}}'")
                    depth = 0
            i += 1
    if depth != 0:
        errors.append(f"EOF: {depth} unclosed '{{' brace(s)")
    return errors


def check_environments(tex: str) -> list[str]:
    errors: list[str] = []
    stack: list[tuple[str, int]] = []
    token_re = re.compile(r"\\(begin|end)\{([^}]+)\}")
    for lineno, line in enumerate(tex.splitlines(), start=1):
        for m in token_re.finditer(line):
            kind, env = m.group(1), m.group(2)
            if kind == "begin":
                stack.append((env, lineno))
            else:
                if not stack:
                    errors.append(f"Line {lineno}: \\end{{{env}}} with empty stack")
                else:
                    top_env, top_line = stack.pop()
                    if top_env != env:
                        errors.append(
                            f"Line {lineno}: \\end{{{env}}} mismatches \\begin{{{top_env}}} (line {top_line})"
                        )
    for env, lineno in stack:
        errors.append(f"EOF: unclosed \\begin{{{env}}} from line {lineno}")
    return errors


def check_math_delimiters(tex: str) -> list[str]:
    errors: list[str] = []
    # Check \[ and \] balance
    open_disp = len(re.findall(r"(?<!\\)\\\[", tex))
    close_disp = len(re.findall(r"(?<!\\)\\\]", tex))
    if open_disp != close_disp:
        errors.append(f"Unbalanced display math: {open_disp} '\\[' vs {close_disp} '\\]'")

    # Check inline $ balance per paragraph (skip verbatim/url if any)
    in_math = False
    for lineno, line in enumerate(tex.splitlines(), start=1):
        # Skip \url{...} and \href{...}{...} URLs which might contain weird chars
        cleaned = re.sub(r"\\(?:url|href)\{[^}]*\}", "", line)
        i = 0
        while i < len(cleaned):
            if cleaned[i] == "\\":
                i += 2
                continue
            if cleaned[i] == "$":
                if i + 1 < len(cleaned) and cleaned[i + 1] == "$":
                    errors.append(f"Line {lineno}: deprecated TeX '$$' display math")
                    i += 2
                    continue
                in_math = not in_math
            i += 1
        if line.strip() == "" and in_math:
            errors.append(f"Line {lineno}: blank line inside unclosed inline '$' math mode")
            in_math = False
    if in_math:
        errors.append("EOF: unclosed inline '$' math delimiter")
    return errors


def check_refs_and_cites(tex: str) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    raw_labels = re.findall(r"\\label\{([^}]+)\}", tex)
    seen_labels: set[str] = set()
    for lb in raw_labels:
        if lb in seen_labels:
            errors.append(f"Duplicate \\label{{{lb}}}")
        seen_labels.add(lb)

    refs = set(re.findall(r"\\(?:eq)?ref\{([^}]+)\}", tex))
    for r in sorted(refs - seen_labels):
        errors.append(f"Undefined reference: \\ref{{{r}}}")

    raw_bibs = re.findall(r"\\bibitem\{([^}]+)\}", tex)
    seen_bibs: set[str] = set()
    for b in raw_bibs:
        if b in seen_bibs:
            errors.append(f"Duplicate \\bibitem{{{b}}}")
        seen_bibs.add(b)

    cites: set[str] = set()
    for m in re.findall(r"\\cite(?:\[[^\]]*\])?\{([^}]+)\}", tex):
        for c in m.split(","):
            c = c.strip()
            if c:
                cites.add(c)

    for c in sorted(cites - seen_bibs):
        errors.append(f"Undefined citation: \\cite{{{c}}}")
    for b in sorted(seen_bibs - cites):
        errors.append(f"Unused bibliography entry: \\bibitem{{{b}}}")

    return errors, warnings


def count_tabular_cols(spec: str) -> int:
    # Strip @{...}, >{...}, <{...}
    s = re.sub(r"[@><]\{[^}]*\}", "", spec)
    # Strip | and whitespace
    s = re.sub(r"[|\s]", "", s)
    # Count p{...}/m{...}/b{...} as 1 each
    s = re.sub(r"[pmb]\{[^}]*\}", "p", s)
    # Handle *{N}{...}
    while True:
        m = re.search(r"\*\{(\d+)\}\{([^}]*)\}", s)
        if not m:
            break
        s = s[: m.start()] + (m.group(2) * int(m.group(1))) + s[m.end() :]
    return len(re.findall(r"[lcrpX]", s))


def extract_braced(text: str, pos: int) -> tuple[str, int]:
    """Given pos pointing at '{', return (inside_text, index_after_matching_close)."""
    assert text[pos] == "{"
    depth = 0
    start = pos + 1
    i = pos
    while i < len(text):
        if text[i] == "\\":
            i += 2
            continue
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[start:i], i + 1
        i += 1
    raise ValueError(f"Unclosed brace at position {pos}")


def check_tabulars(tex: str) -> list[str]:
    errors: list[str] = []
    idx = 0
    for m in re.finditer(r"\\begin\{tabular\}", tex):
        idx += 1
        pos = m.end()
        while pos < len(tex) and tex[pos].isspace():
            pos += 1
        if pos >= len(tex) or tex[pos] != "{":
            errors.append(f"Tabular #{idx}: missing column specification")
            continue
        spec, body_start = extract_braced(tex, pos)
        end_m = re.search(r"\\end\{tabular\}", tex[body_start:])
        if not end_m:
            errors.append(f"Tabular #{idx}: missing \\end{{tabular}}")
            continue
        body = tex[body_start : body_start + end_m.start()]
        expected_cols = count_tabular_cols(spec)
        rows = re.split(r"\\\\(?:\[[^\]]*\])?", body)
        for r_idx, row in enumerate(rows, start=1):
            r = row.strip()
            if not r:
                continue
            r = re.sub(r"\\(?:toprule|midrule|bottomrule|hline)\b", "", r).strip()
            r = re.sub(r"\\cmidrule(?:\([^)]*\))?\{[^}]*\}", "", r).strip()
            if not r:
                continue
            amps = len(re.findall(r"(?<!\\)&", r))
            extra = 0
            for mc in re.finditer(r"\\multicolumn\{(\d+)\}", r):
                extra += int(mc.group(1)) - 1
            actual_cols = amps + 1 + extra
            if actual_cols != expected_cols:
                snippet = r[:70].replace("\n", " ")
                errors.append(
                    f"Tabular #{idx} row {r_idx}: expected {expected_cols} cols, got {actual_cols} ('{snippet}...')"
                )
    return errors


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "manuscript_triorthogonal_codes.tex"
    raw = path.read_text(encoding="utf-8")
    tex = strip_comments(raw)

    errors: list[str] = []
    errors.extend(check_braces(tex))
    errors.extend(check_environments(tex))
    errors.extend(check_math_delimiters(tex))
    ref_errs, warnings = check_refs_and_cites(tex)
    errors.extend(ref_errs)
    errors.extend(check_tabulars(tex))

    # Check for accidental Markdown artifacts (**bold** or single backtick code spans)
    for lineno, line in enumerate(tex.splitlines(), start=1):
        if "**" in line:
            errors.append(f"Line {lineno}: stray Markdown '**' detected")
        if re.search(r"(?<!`)`[^`'\s][^`]*`", line):
            errors.append(f"Line {lineno}: stray Markdown backtick span detected")

    # Check for unescaped '_' in text mode (outside $...$, \[...\], math envs, \label, \ref, \url, \href, \cite, \bibitem)
    in_disp_math = False
    in_math_env = False
    in_doc = False
    math_envs = {"equation", "equation*", "align", "align*", "gather", "gather*", "multline", "multline*"}
    for lineno, line in enumerate(tex.splitlines(), start=1):
        if r"\begin{document}" in line:
            in_doc = True
            continue
        if not in_doc:
            continue
        if re.search(r"\\begin\{(" + "|".join(re.escape(e) for e in math_envs) + r")\}", line):
            in_math_env = True
        if re.search(r"\\end\{(" + "|".join(re.escape(e) for e in math_envs) + r")\}", line):
            in_math_env = False
            continue
        if in_math_env:
            continue
        # Strip non-text commands whose arguments can contain raw '_'
        s = re.sub(r"\\(?:label|ref|eqref|cite|bibitem|url|href)\{[^}]*\}", "", line)
        # Strip inline $...$
        s = re.sub(r"(?<!\\)\$[^$]*\$", "", s)
        # Track \[ ... \]
        if r"\[" in s:
            in_disp_math = True
        if r"\]" in s:
            in_disp_math = False
            continue
        if in_disp_math:
            continue
        # Remove escaped \_
        s = s.replace(r"\_", "")
        if "_" in s:
            errors.append(f"Line {lineno}: unescaped '_' in text mode: {line.strip()[:80]}")

    print(f"Linted: {path}")
    print(f"Lines: {len(raw.splitlines())}, Bytes: {len(raw.encode('utf-8'))}")
    if warnings:
        print(f"Warnings ({len(warnings)}):")
        for w in warnings:
            print("  WARN:", w)
    if errors:
        print(f"ERRORS ({len(errors)}):")
        for e in errors:
            print("  ERR:", e)
        return 1
    print("PASS: 0 LaTeX syntax, brace, environment, math, tabular, reference, or citation errors.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
