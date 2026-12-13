# SPDX-FileCopyrightText: 2026 RWTH Aachen University, Institute for Man-Machine Interaction (MMI)
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Quality checks for DEDL-O with OOPS!, FOOPS! and ROBOT (HermiT).

Usage:
    python quality/check_quality.py            # all checks
    python quality/check_quality.py --oops     # only OOPS!
    python quality/check_quality.py --foops    # only FOOPS!
    python quality/check_quality.py --robot    # only ROBOT: OWL 2 DL profile and HermiT
    python quality/check_quality.py --robot --with description.jsonld
    python quality/check_quality.py --release  # keep results for a release
    python quality/check_quality.py --ontology other.ttl

OOPS! (OntOlogy Pitfall Scanner, https://oops.linkeddata.es) scans the local
dedl.ttl. Its REST service no longer accepts an ontology URI, so the script
converts dedl.ttl to RDF/XML and sends the content.

FOOPS! (FAIR assessment, https://foops.linkeddata.es) needs the published
ontology, so it assesses https://w3id.org/dedl, i.e. the version that is
online, not the local file.

ROBOT (http://robot.obolibrary.org) checks the local file offline: whether it
lies in the OWL 2 DL profile, and whether HermiT finds it consistent and every
class satisfiable. With --with, each description given is checked together
with the ontology. ROBOT is not part of the repository: download robot.jar
of version ROBOT_VERSION into quality/tools/robot-<version>/ (git-ignored)
or point the variable ROBOT_JAR to it. It needs Java 11 or later; the script
uses JAVA_HOME if it is set, otherwise java from the PATH.

Normal runs write raw answers and a Markdown summary to quality/results/
(git-ignored), named by date and ontology version. With --release they go to
quality/releases/v<version>/ instead; that folder is committed once per
release, so the numbers reported for a version stay on record even when the
services change. Run --release right after publishing, so that FOOPS! sees
the same version as the local file.

Requires rdflib; ROBOT additionally Java.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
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
ROBOT_VERSION = "1.9.11"
ROBOT_URL = f"https://github.com/ontodev/robot/releases/download/v{ROBOT_VERSION}/robot.jar"
ROBOT_JAR = Path(os.environ.get("ROBOT_JAR") or Path(__file__).resolve().parent / "tools" / f"robot-{ROBOT_VERSION}" / "robot.jar")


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


def robot(*arguments: str) -> subprocess.CompletedProcess:
    if not ROBOT_JAR.is_file():
        raise SystemExit(f"ROBOT not found at {ROBOT_JAR}; download {ROBOT_URL} there or set ROBOT_JAR")
    java_home = os.environ.get("JAVA_HOME")
    java = str(Path(java_home) / "bin" / "java") if java_home else "java"
    return subprocess.run([java, "-jar", str(ROBOT_JAR), *arguments], capture_output=True, text=True)


def hermit_version() -> str:
    with zipfile.ZipFile(ROBOT_JAR) as jar:
        pom = jar.read("META-INF/maven/net.sourceforge.owlapi/org.semanticweb.hermit/pom.properties").decode()
    return next(line.split("=", 1)[1] for line in pom.splitlines() if line.startswith("version="))


def first_error(result: subprocess.CompletedProcess) -> str:
    lines = [line for line in (result.stdout + result.stderr).splitlines() if line.strip()]
    errors = [line.split(" - ", 1)[-1] for line in lines if "ERROR" in line]
    return (errors or lines or [f"exit code {result.returncode}"])[0]


def run_robot(ontology: Path, descriptions: list[Path], out) -> list[str]:
    version = robot("--version").stdout.strip()
    lines = ["## ROBOT", "", f"Checked: local `{ontology.name}` with {version} and HermiT {hermit_version()}", ""]

    profile = out("robot_profile.txt")
    robot("validate-profile", "--profile", "DL", "--input", str(ontology), "--output", str(profile))
    report = profile.read_text(encoding="utf-8").splitlines() if profile.exists() else ["no report written"]
    violations = [line for line in report[1:] if line.strip()]
    lines.append("OWL 2 DL profile: " + ("**in profile**" if not violations else f"**not in profile**, {len(violations)} violation(s):"))
    lines += [f"- {line}" for line in violations[:10]]

    lines += ["", "| Checked with HermiT | Result |", "|---|---|"]
    with tempfile.TemporaryDirectory() as tmp:
        targets = [(ontology.name, [ontology])]
        for description in descriptions:
            # ROBOT reads Turtle more reliably than JSON-LD, so descriptions are converted first
            converted = Path(tmp) / f"{description.stem}.ttl"
            Graph().parse(description).serialize(converted, format="turtle")
            targets.append((f"{ontology.name} + {description.name}", [ontology, converted]))
        for label, files in targets:
            inputs = [argument for f in files for argument in ("--input", str(f))]
            result = robot("merge", *inputs, "reason", "--reasoner", "HermiT", "--output", str(Path(tmp) / "reasoned.ttl"))
            # reason fails on an inconsistent ontology and on unsatisfiable classes
            verdict = "consistent, no unsatisfiable classes" if result.returncode == 0 else first_error(result)
            lines.append(f"| {label} | {verdict} |")
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--oops", action="store_true", help="only run OOPS!")
    parser.add_argument("--foops", action="store_true", help="only run FOOPS!")
    parser.add_argument("--robot", action="store_true", help="only run ROBOT (OWL 2 DL profile, HermiT)")
    parser.add_argument("--with", dest="descriptions", type=Path, nargs="+", default=[],
                        help="descriptions to check with HermiT together with the ontology")
    parser.add_argument("--release", action="store_true", help="write to quality/releases/v<version>/")
    parser.add_argument("--ontology", type=Path, default=ONTOLOGY_FILE, help="ontology file for OOPS! and ROBOT (default: dedl.ttl)")
    args = parser.parse_args()
    every = not args.oops and not args.foops and not args.robot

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
    if args.oops or every:
        report += run_oops(args.ontology, out) + [""]
    if args.foops or every:
        report += run_foops(out) + [""]
    if args.robot or every:
        report += run_robot(args.ontology, args.descriptions, out) + [""]
    summary = out("summary.md")
    summary.write_text("\n".join(report), encoding="utf-8")
    print("\n".join(report))
    print(f"\nWritten to {summary.parent}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
