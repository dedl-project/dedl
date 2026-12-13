# SPDX-FileCopyrightText: 2026 RWTH Aachen University, Institute for Man-Machine Interaction (MMI)
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Validates descriptions written with DEDL-O against the DEDL-O shapes.

Usage:
    python shapes/validate.py description.jsonld [more.jsonld ...]
    python shapes/validate.py --summary a.jsonld b.jsonld   # one table, no details

Each description is validated with pySHACL; dedl.ttl is passed as ontology
graph, so that rdfs:subClassOf in DEDL-O resolves targets and sh:class. Rule R3
reads the identifiers in FEEL conditions, which needs a tokenizer rather than a
shape, and is checked here in Python. Results are grouped by the statement or
rule they check (the rdfs:label of a shape, e.g., S1 or R14, or R3). Returns 0 if
no description has a violation (warnings are allowed), otherwise 1.

Requires rdflib and pyshacl.
"""
import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

from pyshacl import validate
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, RDFS, SH

HERE = Path(__file__).resolve().parent
SHAPES = HERE / "dedl-shapes.ttl"
ONTOLOGY = HERE.parent / "dedl.ttl"

DEDL = Namespace("https://w3id.org/dedl#")
BBO = Namespace("https://www.irit.fr/recherches/MELODI/ontologies/BBO#")

# Rules checked in Python instead of a shape.
SCRIPT_RULES = {"R3"}
# FEEL keywords and literals that are not names of data resources.
FEEL_KEYWORDS = {"true", "false", "null", "and", "or", "not", "if", "then", "else", "for", "in", "return",
                 "some", "every", "satisfies", "between", "instance", "of", "function"}


def load(path: Path) -> Graph:
    suffix = path.suffix.lower()
    fmt = {".jsonld": "json-ld", ".json": "json-ld", ".ttl": "turtle", ".nt": "nt", ".rdf": "xml", ".owl": "xml"}.get(suffix)
    return Graph().parse(path, format=fmt)


def short(node) -> str:
    text = str(node)
    if "#" in text:
        return text.rsplit("#", 1)[-1]
    return text.rstrip("/").rsplit("/", 1)[-1]


def rule_of(shapes: Graph, shape) -> str:
    """The label of the node shape a result comes from (property shapes are nested in node shapes)."""
    for _ in range(4):
        label = shapes.value(shape, RDFS.label)
        if label is not None:
            return str(label)
        parent = shapes.value(predicate=SH.property, object=shape)
        if parent is None:
            break
        shape = parent
    return short(shape)


def check_r3(data: Graph) -> list[dict]:
    """R3: the identifiers in the body of a condition are exactly the data resources it lists
    through dedl:evaluatesDataResource. Identifiers are compared with the last segment of the
    IRIs; string literals and FEEL keywords are ignored."""
    results = []
    expressions = set(data.subjects(BBO.body)) | set(data.subjects(DEDL.evaluatesDataResource))
    for expression in sorted(expressions):
        body = " ".join(str(b) for b in data.objects(expression, BBO.body))
        names = set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", re.sub(r'"[^"]*"', "", body))) - FEEL_KEYWORDS
        listed = {short(r): r for r in data.objects(expression, DEDL.evaluatesDataResource)}

        def result(value: str, message: str) -> dict:
            return {"rule": "R3", "severity": "Violation", "focus": short(expression), "value": value,
                    "message": f"R3: {message}"}

        for name in sorted(names - listed.keys()):
            results.append(result(name, f"identifier {name} in the condition is not a listed data resource"))
        for name in sorted(listed.keys() - names):
            results.append(result(name, f"listed data resource {name} does not occur in the condition"))
        for name, resource in sorted(listed.items()):
            if (resource, RDF.type, BBO.DataResource) not in data:
                results.append(result(name, f"{name} is listed for the condition but is not a data resource"))
    return results


def check(data: Graph, shapes: Graph, ontology: Graph) -> list[dict]:
    """All validation results as dicts: rule, severity, focus, value, message."""
    _, report, _ = validate(data, shacl_graph=shapes, ont_graph=ontology, inference="none",
                            advanced=False, allow_warnings=True)
    results = check_r3(data)
    for result in report.subjects(RDF.type, SH.ValidationResult):
        value = report.value(result, SH.value)
        results.append({
            "rule": rule_of(shapes, report.value(result, SH.sourceShape)),
            "severity": short(report.value(result, SH.resultSeverity)),
            "focus": short(report.value(result, SH.focusNode)),
            "value": "" if value is None or not isinstance(value, (URIRef, Literal)) else short(value),
            "message": str(report.value(result, SH.resultMessage) or ""),
        })
    return sorted(results, key=lambda r: (rule_key(r["rule"]), r["focus"], r["value"]))


def rule_key(rule: str):
    kind, number = rule[:1], "".join(c for c in rule[1:] if c.isdigit())
    return (kind != "S", int(number) if number else 99, rule)


def shape_rules(shapes: Graph) -> list[str]:
    rules = {str(label) for shape in shapes.subjects(RDF.type, SH.NodeShape)
             if (label := shapes.value(shape, RDFS.label)) is not None}
    return sorted(rules | SCRIPT_RULES, key=rule_key)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("descriptions", nargs="+", type=Path)
    parser.add_argument("--summary", action="store_true", help="print only the table of results per rule")
    args = parser.parse_args()

    shapes = Graph().parse(SHAPES)
    ontology = Graph().parse(ONTOLOGY)
    table: dict[str, dict[str, list[dict]]] = {}
    failed = False
    for path in args.descriptions:
        results = check(load(path), shapes, ontology)
        table[path.stem] = defaultdict(list)
        for result in results:
            table[path.stem][result["rule"]].append(result)
        violations = sum(r["severity"] == "Violation" for r in results)
        warnings = sum(r["severity"] == "Warning" for r in results)
        failed |= violations > 0
        if not args.summary:
            print(f"\n{path.name}: {violations} violation(s), {warnings} warning(s)")
            for result in results:
                value = f" [{result['value']}]" if result["value"] else ""
                print(f"  {result['rule']:4} {result['severity']:9} {result['focus']}{value}: {result['message']}")

    print("\n| Rule | " + " | ".join(table) + " |")
    print("|---|" + "---|" * len(table))
    for rule in shape_rules(shapes):
        cells = []
        for case in table.values():
            found = case.get(rule, [])
            if not found:
                cells.append("ok")
            else:
                kinds = {r["severity"] for r in found}
                cells.append(f"{len(found)} {'violation' if 'Violation' in kinds else 'warning'}(s)")
        print(f"| {rule} | " + " | ".join(cells) + " |")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
