
"""Build Team-20-A2-text.pdf without tables and figures.

Run from the A2/Report folder:
    python make_text_pdf.py

Preserves:
- Written content and section structure
- Original figure and table reference numbers
- Bibliography entries cited in removed blocks
"""

import re
import subprocess
from pathlib import Path

SRC = Path("Team-20-A2.qmd")
OUT = Path("Team-20-text.qmd")
PDF = Path("Team-20-text.pdf")

EXPECTED_FIGURES = 4
EXPECTED_TABLES = 5

text = SRC.read_text(encoding="utf-8")

# 1. Identify figure and table blocks
fig_pattern = r"<!-- FIGURE:start -->(.*?)<!-- FIGURE:end -->"
tab_pattern = r"<!-- TABLE:start -->(.*?)<!-- TABLE:end -->"

fig_blocks = re.findall(fig_pattern, text, flags=re.S)
tab_blocks = re.findall(tab_pattern, text, flags=re.S)

if len(fig_blocks) != EXPECTED_FIGURES:
    raise SystemExit(
        f"Expected {EXPECTED_FIGURES} figures, "
        f"found {len(fig_blocks)}."
    )

if len(tab_blocks) != EXPECTED_TABLES:
    raise SystemExit(
        f"Expected {EXPECTED_TABLES} tables, "
        f"found {len(tab_blocks)}."
    )

# 2. Preserve original cross-reference numbers
references = {}

for number, block in enumerate(fig_blocks, start=1):
    match = re.search(r"#(fig-[\w-]+)", block)

    if not match:
        raise SystemExit(
            f"No identifier found for Figure {number}."
        )

    references[match.group(1)] = f"Figure {number}"

for number, block in enumerate(tab_blocks, start=1):
    match = re.search(r"#(tbl-[\w-]+)", block)

    if not match:
        raise SystemExit(
            f"No identifier found for Table {number}."
        )

    references[match.group(1)] = f"Table {number}"

# 3. Collect citations from removed blocks
removed_blocks = "\n".join(fig_blocks + tab_blocks)

citation_keys = set(
    re.findall(
        r"(?<![\w@])@([\w][\w:./-]*)",
        removed_blocks
    )
)

citation_keys = sorted(
    key.rstrip(".")
    for key in citation_keys
    if not key.startswith(("fig-", "tbl-", "sec-", "eq-"))
)

# 4. Remove figures and tables
text, n_fig = re.subn(
    fig_pattern, "", text, flags=re.S
)

text, n_tab = re.subn(
    tab_pattern, "", text, flags=re.S
)

# 5. Replace cross-references with numbered plain text
text = re.sub(
    r"@(fig-[\w-]+|tbl-[\w-]+)",
    lambda match: references.get(
        match.group(1), match.group(0)
    ),
    text
)

# 6. Disable table of contents and list of figures
text = text.replace(
    "    toc: true\n", "    toc: false\n"
).replace(
    "    lof: true\n", "    lof: false\n"
)

# 7. Preserve bibliography entries from removed blocks
if citation_keys:
    nocite = (
        'nocite: |\n'
        '  ' + " ".join(
            f"@{key}" for key in citation_keys
        ) + "\n"
    )

    yaml_match = re.match(
        r"\A---\s*\n(.*?)\n---",
        text,
        flags=re.S
    )

    if not yaml_match:
        raise SystemExit("YAML header not found.")

    yaml_content = yaml_match.group(1)

    if re.search(r"^nocite:", yaml_content, flags=re.M):
        raise SystemExit(
            "Existing nocite setting found. "
            "Merge citation keys manually."
        )

    text = (
        text[:yaml_match.end(1)]
        + "\n"
        + nocite.rstrip("\n")
        + text[yaml_match.end(1):]
    )

# 8. Validate remaining content
leftover = [
    marker
    for marker in ("FIGURE:", "TABLE:")
    if marker in text
]

if leftover:
    raise SystemExit(
        f"Unbalanced markers: {leftover}"
    )

unresolved = re.findall(
    r"@(fig-[\w-]+|tbl-[\w-]+)",
    text
)

if unresolved:
    raise SystemExit(
        f"Unresolved cross-references: {unresolved}"
    )

# 9. Write text-only Quarto source
OUT.write_text(
    re.sub(r"\n{3,}", "\n\n", text),
    encoding="utf-8"
)

print(f"Removed {n_fig} figures and {n_tab} tables.")

print("\nPreserved cross-references:")
for identifier, label in references.items():
    print(f"  {identifier} -> {label}")

print("\nPreserved citation keys:")
for key in citation_keys:
    print(f"  {key}")

# 10. Render PDF
subprocess.run(
    ["quarto", "render", str(OUT), "--to", "pdf"],
    check=True
)

if not PDF.exists():
    raise SystemExit("Expected PDF was not generated.")

# 11. Remove temporary Quarto source
OUT.unlink()

print(f"\nDone: {PDF}")
