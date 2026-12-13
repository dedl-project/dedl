# SPDX-FileCopyrightText: 2026 RWTH Aachen University, Institute for Man-Machine Interaction (MMI)
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Negative tests for the DEDL-O shapes.

Usage:
    python shapes/tests/test_shapes.py          # table of all mutations
    python shapes/tests/test_shapes.py -v       # also the results of each mutation

fixture.ttl is a minimal description that satisfies every shape. Each mutation
below breaks it in one place (a SPARQL update) and names the statement or rule
whose shape must then fire. A mutation passes if a shape with that label
reports a result of the expected severity; other shapes may fire as well, since
one defect often breaks several requirements. Returns 0 if the fixture is clean
and every mutation is detected, otherwise 1.

Requires rdflib and pyshacl.
"""
import argparse
import sys
from pathlib import Path

from rdflib import Graph

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from validate import ONTOLOGY, SHAPES, check, rule_key  # noqa: E402

PREFIXES = """
PREFIX ex:     <https://example.org/fixture/>
PREFIX dedl:   <https://w3id.org/dedl#>
PREFIX BBO:    <https://www.irit.fr/recherches/MELODI/ontologies/BBO#>
PREFIX schema: <https://schema.org/>
PREFIX hctl:   <https://www.w3.org/2019/wot/hypermedia#>
"""

# (rule, severity, what is broken, SPARQL update)
MUTATIONS = [
    ("S1", "Violation", "technical element without operator",
     "DELETE DATA { ex:store dedl:operatedBy ex:bob . ex:bob dedl:operates ex:store . }"),
    ("S1", "Violation", "technical element with two operators",
     "INSERT DATA { ex:store dedl:operatedBy ex:alice . }"),
    ("S1", "Violation", "operator is not a participant",
     "DELETE DATA { ex:store dedl:operatedBy ex:bob . ex:bob dedl:operates ex:store . } ;"
     "INSERT DATA { ex:store dedl:operatedBy ex:alice-policy . }"),
    ("S2", "Violation", "ecosystem without process",
     "DELETE DATA { ex:eco dedl:process ex:fetch . ex:fetch dedl:byDataEcosystem ex:eco . }"),
    ("S2", "Violation", "ecosystem without technical element",
     "DELETE WHERE { ex:eco dedl:technicalDataEcosystemElement ?t . ?t dedl:inDataEcosystem ex:eco . }"),
    ("S2", "Violation", "participant outside any ecosystem",
     "DELETE DATA { ex:eco dedl:participant ex:bob . ex:bob dedl:inDataEcosystem ex:eco . }"),
    ("S7", "Violation", "participant without name",
     "DELETE WHERE { ex:bob schema:name ?name . }"),
    ("S8", "Violation", "technical element without specific type",
     "DELETE DATA { ex:store a dedl:DataStorage . } ;"
     "INSERT DATA { ex:store a dedl:TechnicalDataEcosystemElement . }"),
    ("Entity", "Violation", "entity without identity",
     "DELETE DATA { ex:alice-signer dedl:identity ex:alice-signer-id . }"),
    ("Entity", "Violation", "entity without policy",
     "DELETE DATA { ex:alice-signer dedl:policy ex:alice-policy . }"),
    ("R1", "Violation", "no technical element depends on all called ones",
     "DELETE DATA { ex:app dedl:dependsOn ex:store . }"),
    ("R2", "Violation", "used input not declared",
     "DELETE DATA { ex:fetch-in BBO:has_resourceInputRef ex:item_id . }"),
    ("R2", "Violation", "declared input never used",
     "INSERT DATA { ex:unused a BBO:DataResource . ex:fetch-in BBO:has_resourceInputRef ex:unused . }"),
    ("R2", "Violation", "declared input produced by a task",
     "INSERT DATA { ex:fetch-in BBO:has_resourceInputRef ex:access_token . }"),
    ("R3", "Violation", "condition reads an identifier that is not listed",
     "DELETE DATA { ex:found BBO:body \"item_status = \\\"found\\\"\" . } ;"
     "INSERT DATA { ex:found BBO:body \"item_status = \\\"found\\\" and item_id != null\" . }"),
    ("R3", "Violation", "listed data resource missing from the condition",
     "INSERT DATA { ex:found dedl:evaluatesDataResource ex:item . }"),
    ("R4", "Violation", "path placeholder without path parameter",
     "DELETE DATA { ex:read dedl:path \"/items/{itemId}\" . } ;"
     "INSERT DATA { ex:read dedl:path \"/items/{itemId}/{version}\" . }"),
    ("R4", "Violation", "path parameter without placeholder",
     "DELETE DATA { ex:read dedl:path \"/items/{itemId}\" . } ;"
     "INSERT DATA { ex:read dedl:path \"/items\" . }"),
    ("R6", "Violation", "template without placeholder",
     "DELETE DATA { ex:map-authorization dedl:valueTemplate \"Bearer {access_token}\" . } ;"
     "INSERT DATA { ex:map-authorization dedl:valueTemplate \"Bearer token\" . }"),
    ("R6", "Violation", "template placeholder for no inserted data resource",
     "DELETE DATA { ex:map-authorization dedl:valueTemplate \"Bearer {access_token}\" . } ;"
     "INSERT DATA { ex:map-authorization dedl:valueTemplate \"Bearer {access_token} {item_id}\" . }"),
    ("R6", "Violation", "inserted data resource without placeholder",
     "INSERT DATA { ex:map-authorization dedl:insertsDataResource ex:item_id . }"),
    ("R6", "Violation", "inserted data resource not in the input set of the task",
     "DELETE DATA { ex:map-authorization dedl:valueTemplate \"Bearer {access_token}\" . } ;"
     "INSERT DATA { ex:map-authorization dedl:valueTemplate \"Bearer {access_token} {client_id}\" ;"
     " dedl:insertsDataResource ex:client_id . }"),
    ("R18", "Violation", "bearer without Authorization header",
     "DELETE DATA { ex:read-authorization dedl:httpLocation dedl:Header . } ;"
     "INSERT DATA { ex:read-authorization dedl:httpLocation dedl:Path . }"),
    ("R5", "Violation", "data resource in no set",
     "INSERT DATA { ex:orphan a BBO:DataResource . }"),
    ("R7", "Violation", "mapping with source and constant",
     "INSERT DATA { ex:map-client-id dedl:constantValue \"x\" . }"),
    ("R7", "Violation", "mapping without value",
     "DELETE DATA { ex:map-item-id dedl:source ex:item_id . }"),
    ("R7", "Violation", "mapping without target",
     "DELETE WHERE { ex:map-accept dedl:target ?target . }"),
    ("R7", "Violation", "mapping that belongs to no task",
     "DELETE DATA { ex:get-item dedl:mapsInput ex:map-accept . }"),
    ("R7", "Violation", "constant in an output mapping",
     "INSERT DATA { ex:map-extra a dedl:ParameterMapping ; dedl:constantValue \"x\" ; dedl:target ex:item ."
     " ex:get-item dedl:mapsOutput ex:map-extra . }"),
    ("R8", "Violation", "parameter not filled",
     "DELETE WHERE { ex:get-item dedl:mapsInput ex:map-accept . ex:map-accept ?p ?o . }"),
    ("R8", "Violation", "required body field not filled",
     "DELETE WHERE { ex:get-token dedl:mapsInput ex:map-client-secret . ex:map-client-secret ?p ?o . } ;"
     "DELETE DATA { ex:get-token-in BBO:has_resourceInputRef ex:client_secret ."
     " ex:fetch-in BBO:has_resourceInputRef ex:client_secret . ex:client_secret a BBO:DataResource . }"),
    ("R9", "Warning", "task output used by nothing",
     "DELETE DATA { ex:found dedl:evaluatesDataResource ex:item_status . }"),
    ("R10", "Violation", "request body without content type",
     "DELETE WHERE { ex:token hctl:forContentType ?type . }"),
    ("R11", "Violation", "task invokes two endpoints",
     "INSERT DATA { ex:get-token dedl:invokesEndpoint ex:read . }"),
    ("R11", "Violation", "task invokes no endpoint",
     "DELETE DATA { ex:get-token dedl:invokesEndpoint ex:token . }"),
    ("R11", "Violation", "endpoint exposed by no technical element",
     "DELETE DATA { ex:read dedl:exposedBy ex:store . ex:store dedl:endpoint ex:read . }"),
    ("R12", "Violation", "input mapping fills a field of another endpoint",
     "DELETE DATA { ex:map-item-id dedl:target ex:read-item-id . } ;"
     "INSERT DATA { ex:map-item-id dedl:target ex:token-request-client . }"),
    ("R12", "Violation", "output mapping reads a field of another endpoint",
     "DELETE DATA { ex:map-item dedl:source ex:read-response-value . } ;"
     "INSERT DATA { ex:map-item dedl:source ex:token-response-access . }"),
    ("R13", "Violation", "input set holds data no mapping reads",
     "INSERT DATA { ex:get-item-in BBO:has_resourceInputRef ex:client_id . }"),
    ("R13", "Violation", "output mapping writes data missing from the output set",
     "DELETE DATA { ex:get-item-out BBO:has_resourceOutputRef ex:item_status . }"),
    ("R14", "Violation", "task reads data before it is produced",
     "INSERT DATA { ex:get-token-in BBO:has_resourceInputRef ex:item_status . }"),
    ("R14", "Violation", "condition reads data before it is produced",
     "INSERT DATA { ex:flow-2 BBO:has_conditionExpression ex:found . }"),
    ("R15", "Violation", "declared output produced by no task",
     "INSERT DATA { ex:extra a BBO:DataResource . ex:fetch-out BBO:has_resourceOutputRef ex:extra . }"),
    ("R16", "Violation", "authentication not stated",
     "DELETE WHERE { ex:token dedl:authenticationRequired ?required . }"),
    ("R16", "Violation", "authentication stated as a string",
     "DELETE WHERE { ex:token dedl:authenticationRequired ?required . } ;"
     "INSERT DATA { ex:token dedl:authenticationRequired \"false\" . }"),
    ("R16", "Violation", "authentication required without scheme",
     "DELETE DATA { ex:read dedl:authenticationScheme dedl:Bearer . }"),
    ("R16", "Violation", "no authentication, but a protocol",
     "INSERT DATA { ex:token dedl:authenticationProtocol dedl:OIDC . }"),
    ("R17", "Violation", "process without start event",
     "DELETE DATA { ex:start a BBO:StartEvent . }"),
    ("R17", "Violation", "element not reachable from the start",
     "INSERT DATA { ex:fetch BBO:has_flowElements ex:island . ex:island a BBO:EndEvent . }"),
    ("R17", "Violation", "element without a path to an end",
     "INSERT DATA { ex:fetch BBO:has_flowElements ex:stuck , ex:flow-stuck . ex:stuck a BBO:ExclusiveGateway ."
     " ex:flow-stuck a BBO:SequenceFlow ; BBO:has_sourceRef ex:start ; BBO:has_targetRef ex:stuck . }"),
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("-v", "--verbose", action="store_true", help="print the results of each mutation")
    args = parser.parse_args()

    shapes = Graph().parse(SHAPES)
    ontology = Graph().parse(ONTOLOGY)
    fixture = Graph().parse(HERE / "fixture.ttl")

    clean = check(fixture, shapes, ontology)
    print(f"fixture.ttl: {len(clean)} result(s)")
    for result in clean:
        print(f"  {result['rule']} {result['focus']} {result['value']}: {result['message']}")

    print("\n| Rule | Mutation | Detected | Also fired |")
    print("|---|---|---|---|")
    missed = 0
    for rule, severity, what, update in MUTATIONS:
        graph = Graph()
        for triple in fixture:
            graph.add(triple)
        graph.update(PREFIXES + update)
        results = check(graph, shapes, ontology)
        detected = any(r["rule"] == rule and r["severity"] == severity for r in results)
        missed += not detected
        others = sorted({r["rule"] for r in results} - {rule}, key=rule_key)
        print(f"| {rule} | {what} | {'yes' if detected else 'NO'} | {', '.join(others)} |")
        if args.verbose:
            for result in results:
                print(f"|   | {result['rule']} {result['severity']} {result['focus']} {result['value']} | | |")

    print(f"\n{len(MUTATIONS) - missed} of {len(MUTATIONS)} mutations detected; "
          f"fixture {'clean' if not clean else 'NOT clean'}.")
    return 0 if not missed and not clean else 1


if __name__ == "__main__":
    sys.exit(main())
