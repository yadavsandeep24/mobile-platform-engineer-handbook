#!/usr/bin/env python3
"""Keep inline Mermaid in chapter READMEs identical to the standalone diagrams/*.mmd files.

In a README, put a marker comment directly above a mermaid block:

    <!-- diagram: diagrams/06-cpu-read-memory.mmd -->
    ```mermaid
    (anything — replaced on sync)
    ```

The block body is replaced with the .mmd file's contents (minus its `%%` header lines).
GitHub hides the comment, so readers only see the diagram.

Usage:
    python3 scripts/sync_diagrams.py docs/01-computer-science-foundations/01-memory-fundamentals/README.md
    python3 scripts/sync_diagrams.py --check <README.md> ...   # exit 1 if anything is out of sync

Also reports .mmd files in the chapter's diagrams/ folder that the README never embeds.
"""
import re
import sys
from pathlib import Path

MARKER = re.compile(
    # body may be empty and may never contain a fence, so a placeholder block can't swallow the next one
    r"(<!-- diagram: (?P<path>\S+\.mmd) -->\n```mermaid\n)(?P<body>(?:(?!```).)*?)(\n?```)",
    re.S,
)


def diagram_body(mmd: Path) -> str:
    lines = mmd.read_text().splitlines()
    while lines and (lines[0].startswith("%%") or not lines[0].strip()):
        lines.pop(0)
    return "\n".join(lines).rstrip()


def sync(readme: Path, check: bool) -> bool:
    text = readme.read_text()
    ok = True
    used = set()

    def repl(m: re.Match) -> str:
        nonlocal ok
        mmd = (readme.parent / m["path"]).resolve()
        if not mmd.exists():
            print(f"{readme}: missing diagram file {m['path']}")
            ok = False
            return m.group(0)
        used.add(mmd)
        body = diagram_body(mmd)
        if body != m["body"].rstrip():
            if check:
                print(f"{readme}: out of sync with {m['path']}")
                ok = False
            return m.group(1) + body + "\n```"
        return m.group(0)

    new = MARKER.sub(repl, text)
    if not check and new != text:
        readme.write_text(new)
        print(f"{readme}: synced")

    for mmd in sorted((readme.parent / "diagrams").glob("*.mmd")):
        if mmd.resolve() not in used:
            print(f"{readme}: diagrams/{mmd.name} is not embedded")
    return ok


if __name__ == "__main__":
    args = sys.argv[1:]
    check = "--check" in args
    files = [Path(a) for a in args if a != "--check"]
    if not files:
        sys.exit(__doc__)
    results = [sync(f, check) for f in files]
    sys.exit(0 if all(results) else 1)
