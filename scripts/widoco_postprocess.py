# SPDX-FileCopyrightText: 2026 RWTH Aachen University, Institute for Man-Machine Interaction (MMI)
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Post-processes the WIDOCO output for DEDL-O.

Steps:
  1. Generate WIDOCO into myDocumentation/ (ignored by git), e.g.
       java -jar widoco-1.4.25-jar-with-dependencies_JDK-17.jar -ontFile dedl.ttl
            -outFolder myDocumentation -getOntologyMetadata -lang en -webVowl
            -includeAnnotationProperties -rewriteAll
  2. Run this script:  python scripts/widoco_postprocess.py
  3. Do not overwrite the hand-written sections (introduction, references, ns),
     take them from docs/sections instead.
  4. When final, copy to docs/ and docs/<version>/.

What the script corrects:
  - Order of authors: WIDOCO sorts dcterms:creator by IRI and puts
    Jiahang Chen before Lennart Klöpper. The script swaps the list of authors
    and the schema.org metadata. "Cite as" comes from
    dcterms:bibliographicCitation and needs no correction.
  - Release date: WIDOCO shows dcterms:created as "Release". The script
    uses dcterms:issued of the current version and removes the then
    duplicate line "Issued on".

Usage: python scripts/widoco_postprocess.py [index-en.html ...]
Without arguments: myDocumentation/index-en.html and myDocumentation/index.html,
if present.
"""
import re
import sys
from pathlib import Path

LK = "https://orcid.org/0009-0002-5632-5464"
JC = "https://orcid.org/0000-0001-5970-6954"
DEFAULT_DIR = Path(__file__).resolve().parents[1] / "myDocumentation"


def fix(text: str) -> str:
    # authors in the list
    jc = re.search(rf'<dd><a href="{JC}">.*?</dd>', text)
    lk = re.search(rf'<dd><a href="{LK}">.*?</dd>', text)
    if jc and lk and jc.group(0) + lk.group(0) in text:
        text = text.replace(jc.group(0) + lk.group(0), lk.group(0) + jc.group(0))
    # authors in the schema.org metadata
    ja = '{"@type":"Person","name":"Jiahang Chen","url":"%s"}' % JC
    la = '{"@type":"Person","name":"Lennart Klöpper","url":"%s"}' % LK
    text = text.replace(ja + "," + la, la + "," + ja)

    # release date from "Issued on"
    issued = re.search(r"<dt>Issued on:</dt>\s*<dd>([0-9-]+)</dd>\s*", text)
    if issued:
        date = issued.group(1)
        version = re.search(r"<dt>Revision:</dt>\s*<dd>([^<]+)</dd>", text).group(1)
        text = text.replace(issued.group(0), "")
        text = re.sub(r"<h2>Release: [0-9-]+</h2>", f"<h2>Version {version}, released {date}</h2>", text)
        text = re.sub(r'"dateReleased":"[0-9-]+"', f'"dateReleased":"{date}"', text)
    return text


def main() -> int:
    paths = [Path(p) for p in sys.argv[1:]]
    if not paths:
        paths = [p for p in (DEFAULT_DIR / "index-en.html", DEFAULT_DIR / "index.html") if p.exists()]
    if not paths:
        print(f"No file found in {DEFAULT_DIR}")
        return 1
    for path in paths:
        original = path.read_text(encoding="utf-8")
        fixed = fix(original)
        path.write_text(fixed, encoding="utf-8", newline="")
        print(f"{path}: {'changed' if fixed != original else 'unchanged'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
