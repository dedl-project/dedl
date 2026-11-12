"""Quality checks for DEDL-O with OOPS! and FOOPS!.

Usage:
    python quality/check_quality.py            # both checks
    python quality/check_quality.py --oops     # only OOPS!
    python quality/check_quality.py --foops    # only FOOPS!
    python quality/check_quality.py --release  # keep results for a release
    python quality/check_quality.py --ontology other.ttl

OOPS! (OntOlogy Pitfall Scanner, https://oops.linkeddata.es) scans the local
dedl.ttl. Its REST service no longer accepts an ontology URI, so the script
converts dedl.ttl to RDF/XML and sends the content.

FOOPS! (FAIR assessment, https://foops.linkeddata.es) needs the published
ontology, so it assesses https://w3id.org/dedl, i.e. the version that is
online, not the local file.

Normal runs write raw answers and a Markdown summary to quality/results/
(git-ignored), named by date and ontology version. With --release they go to
quality/releases/v<version>/ instead; that folder is committed once per
release, so the numbers reported for a version stay on record even when the
services change. Run --release right after publishing, so that FOOPS! sees
the same version as the local file.

Requires rdflib.
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

from rdflib import Graph, OWL, URIRef

ROOT = Path(__file__).resolve().parents[1]
ONTOLOGY_FILE = ROOT / "dedl.ttl"
ONTOLOGY_URI = "https://w3id.org/dedl"
RESULTS = Path(__file__).resolve().parent / "results"
RELEASES = Path(__file__).resolve().parent / "releases"
OOPS_URL = "https://oops.linkeddata.es/rest"
FOOPS_URL = "https://foops.linkeddata.es/assessOntology"
OOPS_NS = {"o": "http://www.oeg-upm.net/oops"}
TIMEOUT = 300
ATTEMPTS = 3  # both services are occasionally slow or return 503


def post(url: str, body: bytes, content_type: str) -> bytes:
    request = urllib.request.Request(url, data=body, method="POST", headers={"Content-Type": content_type})
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code < 500 or attempt == ATTEMPTS:
                raise SystemExit(f"{url} answered HTTP {error.code}, try again later")
            problem = f"HTTP {error.code}"
        except (urllib.error.URLError, TimeoutError) as error:
            if attempt == ATTEMPTS:
                raise SystemExit(f"{url} not reachable ({error}), try again later")
            problem = str(error)
        print(f"{url}: {problem}, retrying in {30 * attempt} s", file=sys.stderr)
        time.sleep(30 * attempt)


def short(iri: str) -> str:
    return iri.rstrip("/").split("#")[-1].split("/")[-1]


def local_version(ontology: Path) -> str:
    graph = Graph().parse(ontology)
    info = graph.value(URIRef(ONTOLOGY_URI), OWL.versionInfo)
    return str(info) if info else "unknown"


def run_oops(ontology: Path, out) -> list[str]:
    # plain "xml", not "pretty-xml": pretty-xml drops triples on RDF list nodes
    rdfxml = Graph().parse(ontology).serialize(format="xml")
    if "]]>" in rdfxml:
        raise SystemExit("RDF/XML contains ']]>' and cannot be wrapped in CDATA")
    request = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<OOPSRequest>'
        "<OntologyUrl></OntologyUrl>"
        f"<OntologyContent><![CDATA[{rdfxml}]]></OntologyContent>"
        "<Pitfalls></Pitfalls><OutputFormat>XML</OutputFormat></OOPSRequest>"
    )
    raw = post(OOPS_URL, request.encode("utf-8"), "application/xml; charset=utf-8")
    out("oops.xml").write_bytes(raw)

    root = ET.fromstring(raw)
    lines = ["## OOPS!", "", f"Scanned: local `{ontology.name}`, sent as RDF/XML to {OOPS_URL}", ""]
    pitfalls = root.findall("o:Pitfall", OOPS_NS)
    if not pitfalls:
        message = " ".join(t.strip() for t in root.itertext() if t.strip())
        lines.append(f"No pitfalls reported. Raw answer: {message[:300]}")
        return lines
    lines += ["| Code | Importance | Pitfall | Affected | Examples |", "|---|---|---|---|---|"]
    counts: dict[str, int] = {}
    for pitfall in pitfalls:
        def text(tag: str) -> str:
            element = pitfall.find(f"o:{tag}", OOPS_NS)
            return element.text.strip() if element is not None and element.text else ""
        affected = [short(e.text) for e in pitfall.iter(f"{{{OOPS_NS['o']}}}AffectedElement") if e.text]
        importance = text("Importance")
        counts[importance] = counts.get(importance, 0) + 1
        lines.append(f"| {text('Code')} | {importance} | {text('Name')} | {text('NumberAffectedElements') or len(affected)} | {', '.join(affected[:8])} |")
    for tag in ("Warning", "Suggestion"):
        for element in root.findall(f"o:{tag}", OOPS_NS):
            name = element.find("o:Name", OOPS_NS)
            affected = [short(e.text) for e in element.iter() if e.tag.endswith("AffectedElement") and e.text]
            lines.append(f"\n{tag}: {name.text.strip() if name is not None and name.text else ''} ({', '.join(affected[:8])})")
    summary = ", ".join(f"{n} {k}" for k, n in sorted(counts.items()))
    lines.insert(4, f"Pitfalls by importance: {summary}\n")
    return lines


def run_foops(out) -> list[str]:
    body = json.dumps({"ontologyUri": ONTOLOGY_URI}).encode("utf-8")
    raw = post(FOOPS_URL, body, "application/json;charset=UTF-8")
    out("foops.json").write_bytes(raw)

    result = json.loads(raw)
    lines = ["## FOOPS!", "", f"Assessed: {ONTOLOGY_URI} (published version)", "",
             f"Overall score: **{result.get('overall_score', 0):.2f}**", "",
             "| Category | Passed | Run |", "|---|---|---|"]
    totals: dict[str, list[int]] = {}
    failed = []
    for check in result.get("checks", []):
        entry = totals.setdefault(check["category_id"], [0, 0])
        entry[0] += check.get("total_passed_tests", 0)
        entry[1] += check.get("total_tests_run", 0)
        if check.get("status") != "ok":
            failed.append(f"- {check['principle_id']} {check['title']}: {check.get('explanation', '')}")
    lines += [f"| {category} | {passed} | {run} |" for category, (passed, run) in totals.items()]
    lines += ["", "Failed checks:" if failed else "All checks passed."] + failed
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--oops", action="store_true", help="only run OOPS!")
    parser.add_argument("--foops", action="store_true", help="only run FOOPS!")
    parser.add_argument("--release", action="store_true", help="write to quality/releases/v<version>/")
    parser.add_argument("--ontology", type=Path, default=ONTOLOGY_FILE, help="ontology file for OOPS! (default: dedl.ttl)")
    args = parser.parse_args()
    both = not args.oops and not args.foops

    version = local_version(args.ontology)
    today = date.today().isoformat()
    if args.release:
        folder, prefix = RELEASES / f"v{version}", ""
    else:
        folder, prefix = RESULTS, f"{today}_v{version}_"
    folder.mkdir(parents=True, exist_ok=True)

    def out(name: str) -> Path:
        return folder / f"{prefix}{name}"

    report = ["# Quality checks for DEDL-O", "", f"Date: {today} · version of the checked file: {version}", ""]
    if args.oops or both:
        report += run_oops(args.ontology, out) + [""]
    if args.foops or both:
        report += run_foops(out) + [""]
    summary = out("summary.md")
    summary.write_text("\n".join(report), encoding="utf-8")
    print("\n".join(report))
    print(f"\nWritten to {summary.parent}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
