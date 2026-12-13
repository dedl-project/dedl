# SPDX-FileCopyrightText: 2026 RWTH Aachen University, Institute for Man-Machine Interaction (MMI)
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Projects the processes of a DEDL-O description onto an Arazzo 1.1 document.

Usage:
    python arazzo/dedl2arazzo.py description.jsonld -o description.arazzo.yaml
    python arazzo/dedl2arazzo.py description.jsonld --openapi aas-config-api=https://example.org/openapi.json

Every process with at least one service task becomes a workflow, every service task
a step. The projection follows fixed rules:

    process input sets          -> workflow inputs (required unless dedl:optionalInputRef)
    process output sets         -> workflow outputs (union if there are alternatives)
    service task                -> step, ordered along the sequence flows
    dedl:invokesEndpoint        -> operationPath into the OpenAPI description of the
                                   element that exposes the endpoint
    mapping to dedl:HttpParameter       -> parameter (name, in, value)
    mapping to a request body property  -> requestBody payload, nested along the schema
    mapping with dedl:mapsOutput        -> step output ($response.body#/pointer)
    dedl:source / constantValue / valueTemplate
                                -> runtime expression / literal / embedded expressions
    2xx dedl:HttpResponse       -> successCriteria
    exclusive gateway           -> onSuccess actions of the preceding step, conditional
                                   flows first, default flow last

What DEDL states but Arazzo cannot carry, and what Arazzo needs but DEDL does not
state, is not dropped silently: each workflow and step lists it under
x-dedl-warnings, and the warnings are printed to stderr. Each workflow and step names
the DEDL node it comes from under x-dedl-source.

Requires rdflib and PyYAML.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import yaml
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.collection import Collection
from rdflib.namespace import RDF

DEDL = Namespace("https://w3id.org/dedl#")
BBO = Namespace("https://www.irit.fr/recherches/MELODI/ontologies/BBO#")
SCHEMA = Namespace("https://schema.org/")
DCAT = Namespace("http://www.w3.org/ns/dcat#")
HCTL = Namespace("https://www.w3.org/2019/wot/hypermedia#")
JS = Namespace("https://www.w3.org/2019/wot/json-schema#")

XSD_TO_JSON = {
    "string": {"type": "string"}, "anyURI": {"type": "string", "format": "uri"},
    "boolean": {"type": "boolean"}, "integer": {"type": "integer"}, "int": {"type": "integer"},
    "long": {"type": "integer"}, "decimal": {"type": "number"}, "double": {"type": "number"},
    "float": {"type": "number"}, "dateTime": {"type": "string", "format": "date-time"},
    "date": {"type": "string", "format": "date"},
}
LOCATION = {"Header": "header", "Path": "path", "Query": "query", "Cookie": "cookie"}


# ----------------------------------------------------------------------------- helpers
def load(path: Path) -> Graph:
    fmt = {".jsonld": "json-ld", ".json": "json-ld", ".ttl": "turtle", ".nt": "nt",
           ".rdf": "xml", ".owl": "xml"}.get(path.suffix.lower())
    return Graph().parse(path, format=fmt)


def local(node) -> str:
    text = str(node)
    if "#" in text:
        return text.rsplit("#", 1)[-1]
    return text.rstrip("/").rsplit("/", 1)[-1]


def camel(name: str) -> str:
    """register_station -> registerStation; Arazzo ids must match [A-Za-z0-9_\\-]+."""
    parts = [p for p in re.split(r"[^A-Za-z0-9]+", name) if p]
    if not parts:
        return "unnamed"
    return parts[0][0].lower() + parts[0][1:] + "".join(p[0].upper() + p[1:] for p in parts[1:])


def pointer_escape(segment: str) -> str:
    """JSON Pointer segment inside a URI fragment (RFC 6901, sections 3 and 6)."""
    return segment.replace("~", "~0").replace("/", "~1").replace("{", "%7B").replace("}", "%7D")


def py(value):
    """Python value of a literal: rdf:JSON is parsed, other unknown datatypes stay text."""
    if not isinstance(value, Literal):
        return str(value)
    if value.datatype == RDF.JSON:
        return json.loads(str(value))
    v = value.toPython()
    return v if isinstance(v, (str, int, float, bool)) else str(value)


def build_payload(fields):
    """Nests (segments, value) pairs into a payload; string segments are object keys,
    integers array positions. A field below a value that is already set (an expression
    for a whole object) becomes a payload replacement with a JSON Pointer target."""
    payload, replacements = None, []
    for seg, value in sorted(fields, key=lambda f: len(f[0])):
        if not seg:
            payload = value
            continue
        if payload is None:
            payload = [] if isinstance(seg[0], int) else {}
        node, blocked = payload, False
        for s, nxt in zip(seg, seg[1:]):
            container = [] if isinstance(nxt, int) else {}
            if isinstance(node, list):
                while len(node) <= s:
                    node.append(None)
                if node[s] is None:
                    node[s] = container
                node = node[s]
            elif isinstance(node, dict):
                node = node.setdefault(s, container)
            else:
                blocked = True
                break
            if not isinstance(node, (dict, list)):
                blocked = True
                break
        if blocked or not isinstance(node, (dict, list)):
            replacements.append({"target": "/" + "/".join(str(x).replace("~", "~0").replace("/", "~1")
                                                          for x in seg), "value": value})
            continue
        last = seg[-1]
        if isinstance(node, list):
            while len(node) <= last:
                node.append(None)
        node[last] = value
    return payload, replacements


class Projector:
    def __init__(self, graph: Graph, openapi: dict[str, str]):
        self.g = graph
        self.openapi = openapi
        self.sources: dict[URIRef, dict] = {}

    # ------------------------------------------------------------------ graph access
    def one(self, s, p):
        return self.g.value(s, p)

    def all(self, s, p):
        return list(self.g.objects(s, p))

    def is_a(self, node, cls) -> bool:
        return (node, RDF.type, cls) in self.g

    def name(self, node) -> str:
        return local(node)

    # ------------------------------------------------------------------ processes
    def processes(self):
        result = []
        procs = (set(self.g.subjects(BBO.has_flowElements, None)) | set(self.g.objects(None, DEDL.process))
                 | set(self.g.subjects(DEDL.byDataEcosystem, None)))
        for proc in sorted(procs, key=str):
            tasks = [e for e in self.all(proc, BBO.has_flowElements) if self.is_a(e, BBO.ServiceTask)]
            result.append((proc, tasks))
        return result

    def flows_from(self, node):
        return sorted(self.g.subjects(BBO.has_sourceRef, node), key=str)

    def target(self, flow):
        return self.one(flow, BBO.has_targetRef)

    def order(self, proc, tasks):
        """Service tasks in depth-first order along the sequence flows, conditional
        branches before the default flow; tasks not reachable from a start event last."""
        elements = self.all(proc, BBO.has_flowElements)
        starts = [e for e in elements if self.is_a(e, BBO.StartEvent)]
        seen, ordered = set(), []

        def visit(node):
            if node is None or node in seen:
                return
            seen.add(node)
            if node in tasks:
                ordered.append(node)
            flows = self.flows_from(node)
            default = self.one(node, BBO.has_default)
            flows.sort(key=lambda f: f == default)
            for flow in flows:
                visit(self.target(flow))

        for start in sorted(starts, key=str):
            visit(start)
        return ordered + [t for t in tasks if t not in ordered]

    # ------------------------------------------------------------------ data resources
    def io_sets(self, node, set_prop):
        sets = []
        for spec in self.all(node, BBO.has_ioSpecification):
            sets += self.all(spec, set_prop)
        return sets

    def process_inputs(self, proc):
        required, optional = [], set()
        for s in self.io_sets(proc, BBO.has_inputSet):
            for r in self.all(s, BBO.has_resourceInputRef):
                if r not in required:
                    required.append(r)
            optional |= set(self.all(s, DEDL.optionalInputRef))
        return required, optional

    def input_schema(self, resources, optional):
        props, req = {}, []
        for r in resources:
            t = self.one(r, BBO.type)
            schema = {}
            if t is not None:
                schema = dict(XSD_TO_JSON.get(local(str(t)).split(":")[-1], {}))
            props[self.name(r)] = schema
            if r not in optional:
                req.append(self.name(r))
        out = {"type": "object", "properties": props}
        if req:
            out["required"] = req
        return out

    # ------------------------------------------------------------------ schemas
    def items(self, node):
        """Item schemas of an array schema and whether their order is stated: an rdf:List
        keeps its order, plain values are sorted by IRI."""
        values = self.all(node, JS.items)
        if len(values) == 1 and (values[0], RDF.first, None) in self.g:
            return list(Collection(self.g, values[0])), True
        return sorted(values, key=str), len(values) <= 1

    def schema_paths(self, root, target, path=()):
        """All segment lists from root down to target: property names, and the position
        of an item schema inside its array. Each path ends with a flag whether every
        array position on it is stated by the description."""
        if root == target:
            return [(list(path), True)]
        found = []
        for child in self.all(root, JS.properties):
            seg = self.one(child, JS.propertyName)
            found += self.schema_paths(child, target, path + ((str(seg),) if seg is not None else ()))
        items, ordered = self.items(root)
        for i, child in enumerate(items):
            found += [(p, ok and ordered) for p, ok in self.schema_paths(child, target, path + (i,))]
        return found

    def schema_path(self, root, target, warnings=None, label=""):
        paths = self.schema_paths(root, target)
        if not paths:
            return None
        path, ordered = paths[0]
        if warnings is not None:
            where = "/" + "/".join(map(str, path))
            if len(paths) > 1:
                warnings.append(f"{label}{local(target)} occurs at {len(paths)} positions of the "
                                f"schema; the first, {where}, is used")
            if not ordered:
                warnings.append(f"{label}{local(target)} is an item of an array whose item order the "
                                f"description does not state; {where} follows the IRI order")
        return path

    # ------------------------------------------------------------------ values
    def expression(self, resource, inputs, produced, warnings):
        if resource in produced:
            step, out = produced[resource]
            return f"$steps.{step}.outputs.{out}"
        if resource not in inputs:
            warnings.append(f"{self.name(resource)} is neither a process input nor produced by an "
                            f"earlier step; written as a workflow input")
        return f"$inputs.{self.name(resource)}"

    def value(self, mapping, inputs, produced, warnings):
        const = self.one(mapping, DEDL.constantValue)
        if const is not None:
            return py(const), False
        template = self.one(mapping, DEDL.valueTemplate)
        if template is not None:
            text = str(template)
            for r in self.all(mapping, DEDL.insertsDataResource):
                expr = self.expression(r, inputs, produced, warnings)
                text = text.replace("{" + self.name(r) + "}", "{" + expr + "}")
            for rest in re.findall(r"\{([^$}][^}]*)\}", text):
                warnings.append(f"placeholder {{{rest}}} of {self.name(mapping)} names no "
                                f"dedl:insertsDataResource; left as is")
            return text, False
        source = self.one(mapping, DEDL.source)
        if source is not None:
            return self.expression(source, inputs, produced, warnings), True
        warnings.append(f"{self.name(mapping)} has no source, constantValue or valueTemplate")
        return None, False

    # ------------------------------------------------------------------ source descriptions
    def source_for(self, endpoint, warnings):
        element = self.one(endpoint, DEDL.exposedBy)
        if element is None:
            element = next(self.g.subjects(DEDL.endpoint, endpoint), None)
        if element is None:
            warnings.append(f"endpoint {self.name(endpoint)} is exposed by no technical element")
            return "unknown"
        if element not in self.sources:
            name = camel(self.name(element))
            entry = {"name": name, "type": "openapi"}
            url = self.openapi.get(self.name(element))
            if url:
                entry["url"] = url
            else:
                entry["url"] = f"./{self.name(element)}-openapi.yaml"
                entry["x-dedl-warnings"] = [
                    "DEDL does not state where the OpenAPI description of this element is; "
                    "pass it with --openapi " + self.name(element) + "=URL"]
            base = self.one(element, DCAT.endpointURL)
            if base is not None:
                entry["x-dedl-endpointURL"] = str(base)
            entry["x-dedl-source"] = str(element)
            self.sources[element] = entry
        return self.sources[element]["name"]

    # ------------------------------------------------------------------ steps
    def step(self, task, step_ids, inputs, produced, warnings):
        sid = step_ids[task]
        step = {"stepId": sid}
        desc = self.one(task, SCHEMA.name)
        if desc is not None:
            step["description"] = str(desc)
        step["x-dedl-source"] = str(task)
        endpoint = self.one(task, DEDL.invokesEndpoint)
        if endpoint is None:
            warnings.append(f"service task {self.name(task)} invokes no endpoint")
            step["operationPath"] = "unknown"
            return step
        source = self.source_for(endpoint, warnings)
        path = self.one(endpoint, DEDL.path)
        method = self.one(endpoint, SCHEMA.httpMethod)
        if path is None or method is None:
            warnings.append(f"endpoint {self.name(endpoint)} lacks dedl:path or schema:httpMethod")
        segments = "".join("~1" + pointer_escape(s) for s in str(path or "").strip("/").split("/"))
        step["operationPath"] = (f"{{$sourceDescriptions.{source}.url}}#/paths/{segments}/"
                                 f"{str(method or 'get').lower()}")

        bearer = self.one(endpoint, DEDL.authenticationScheme) == DEDL.Bearer
        request_schema = self.one(endpoint, DEDL.requestHttpBodySchema)
        params, fields = [], []
        for m in sorted(self.all(task, DEDL.mapsInput), key=str):
            target = self.one(m, DEDL.target)
            value, is_expr = self.value(m, inputs, produced, warnings)
            if target is not None and self.is_a(target, DEDL.HttpParameter):
                pname = str(self.one(target, DEDL.parameterName) or self.name(target))
                loc = self.one(target, DEDL.httpLocation)
                if bearer and pname.lower() == "authorization" and is_expr:
                    value = "Bearer {" + value + "}"
                    warnings.append(f"{sid}: 'Bearer ' prefix taken from dedl:authenticationScheme, "
                                    f"the mapping yields the bare token")
                if self.one(target, DEDL.valueEncoding) is not None:
                    warnings.append(f"{sid}: parameter {pname} requires "
                                    f"{local(self.one(target, DEDL.valueEncoding))} encoding, which "
                                    f"Arazzo cannot express; the request is not executable as written")
                params.append({"name": pname, "in": LOCATION.get(local(loc), "query") if loc else "query",
                               "value": value})
                continue
            if request_schema is None:
                warnings.append(f"{sid}: target of {self.name(m)} is no parameter and the endpoint "
                                f"has no request body schema")
                continue
            seg = self.schema_path(request_schema, target, warnings, f"{sid}: ")
            if seg is None:
                warnings.append(f"{sid}: target of {self.name(m)} is not part of the request body schema")
                continue
            fields.append((seg, value))
        if params:
            step["parameters"] = params
        if fields:
            body = {}
            ctype = self.one(endpoint, HCTL.forContentType)
            if ctype is not None:
                body["contentType"] = str(ctype)
            payload, replacements = build_payload(fields)
            body["payload"] = payload
            if replacements:
                body["replacements"] = replacements
                warnings.append(f"{sid}: mappings target both an object and fields inside it; the "
                                f"fields are written as payload replacements, an order DEDL does not state")
            step["requestBody"] = body

        responses = self.all(endpoint, DEDL.httpResponse)
        ok = sorted({int(py(self.one(r, DEDL.statusCode))) for r in responses
                     if self.one(r, DEDL.statusCode) is not None
                     and 200 <= int(py(self.one(r, DEDL.statusCode))) < 300})
        if ok:
            step["successCriteria"] = [{"condition": " || ".join(f"$statusCode == {c}" for c in ok)}]
        else:
            step["successCriteria"] = [{"condition": "$statusCode >= 200 && $statusCode < 300"}]
            warnings.append(f"{sid}: no 2xx response modelled; any 2xx counts as success")

        outputs = {}
        for m in sorted(self.all(task, DEDL.mapsOutput), key=str):
            src, tgt = self.one(m, DEDL.source), self.one(m, DEDL.target)
            if src is None or tgt is None:
                warnings.append(f"{sid}: output mapping {self.name(m)} lacks source or target")
                continue
            expr = None
            if self.is_a(src, DEDL.HttpParameter):
                expr = f"$response.header.{self.one(src, DEDL.parameterName) or self.name(src)}"
            else:
                for r in responses:
                    root = self.one(r, DEDL.responseHttpBodySchema)
                    seg = self.schema_path(root, src, warnings, f"{sid}: ") if root is not None else None
                    if seg is not None:
                        expr = "$response.body" + ("#/" + "/".join(pointer_escape(str(x)) for x in seg) if seg else "")
                        break
            if expr is None:
                warnings.append(f"{sid}: source of {self.name(m)} is in no response body schema")
                continue
            outputs[self.name(tgt)] = expr
            produced[tgt] = (sid, self.name(tgt))
        if outputs:
            step["outputs"] = outputs
        return step

    # ------------------------------------------------------------------ control flow
    def condition(self, flow, inputs, produced, warnings):
        conds = self.all(flow, BBO.has_conditionExpression)
        if not conds:
            return None
        expr = conds[0]
        text = str(self.one(expr, BBO.body) or "")
        names = {self.name(r): r for r in self.all(expr, DEDL.evaluatesDataResource)}
        # FEEL -> Arazzo simple condition: identifiers, =, and/or, string quotes
        out = re.sub(r'"([^"]*)"', r"'\1'", text)
        out = re.sub(r"(?<![<>!=])=(?!=)", "==", out)
        out = re.sub(r"\band\b", "&&", out)
        out = re.sub(r"\bor\b", "||", out)
        for n in sorted(names, key=len, reverse=True):
            out = re.sub(rf"\b{re.escape(n)}\b", self.expression(names[n], inputs, produced, warnings), out)
        if re.search(r"\b(not|in|between|some|every|if)\b", text):
            warnings.append(f"condition of {self.name(flow)} uses FEEL constructs without an Arazzo "
                            f"counterpart: {text}")
        return out

    def next_actions(self, task, idx, order, step_ids, inputs, produced, warnings):
        flows = self.flows_from(task)
        if len(flows) != 1:
            if len(flows) > 1:
                warnings.append(f"{self.name(task)} has {len(flows)} outgoing flows; only gateways "
                                f"may branch, the first is used")
            if not flows:
                return []
        nxt = self.target(flows[0])
        follower = order[idx + 1] if idx + 1 < len(order) else None

        def action(name, node, criteria=None):
            a = {"name": name}
            if node in step_ids:
                a.update(type="goto", stepId=step_ids[node])
            else:
                if node is not None and not self.is_a(node, BBO.EndEvent):
                    warnings.append(f"flow to {self.name(node)} leads to neither a task nor an end "
                                    f"event; written as end")
                a["type"] = "end"
            if criteria:
                a["criteria"] = [{"condition": criteria}]
            return a

        if nxt in step_ids:
            return [] if nxt == follower else [action(camel(self.name(flows[0])), nxt)]
        if nxt is not None and self.is_a(nxt, BBO.ExclusiveGateway):
            default = self.one(nxt, BBO.has_default)
            actions = []
            for f in sorted(self.flows_from(nxt), key=lambda f: (f == default, str(f))):
                cond = self.condition(f, inputs, produced, warnings)
                if cond is None and f != default:
                    warnings.append(f"flow {self.name(f)} of gateway {self.name(nxt)} has neither a "
                                    f"condition nor is it the default flow")
                actions.append(action(camel(self.name(f)), self.target(f), cond))
            return actions
        if nxt is not None and any(self.is_a(nxt, c) for c in (BBO.ParallelGateway, BBO.InclusiveGateway,
                                                                BBO.EventBasedGateway, BBO.ComplexGateway)):
            warnings.append(f"gateway {self.name(nxt)} is not exclusive; Arazzo steps run sequentially, "
                            f"the branches follow in step order")
            return []
        if follower is None:
            return []
        return [action(camel(self.name(flows[0])), nxt)]

    # ------------------------------------------------------------------ workflow
    def workflow(self, proc, tasks):
        warnings = []
        wf = {"workflowId": camel(self.name(proc))}
        name = self.one(proc, SCHEMA.name)
        if name is not None:
            wf["summary"] = str(name)
        desc = self.one(proc, SCHEMA.description)
        if desc is not None:
            wf["description"] = str(desc)
        wf["x-dedl-source"] = str(proc)

        inputs, optional = self.process_inputs(proc)
        wf["inputs"] = self.input_schema(inputs, optional)
        order = self.order(proc, tasks)
        step_ids = {t: camel(self.name(t)) for t in order}
        produced = {}
        steps = []
        for i, t in enumerate(order):
            step = self.step(t, step_ids, inputs, produced, warnings)
            actions = self.next_actions(t, i, order, step_ids, inputs, produced, warnings)
            if actions:
                step["onSuccess"] = actions
            steps.append(step)
        wf["steps"] = steps

        out_sets = self.io_sets(proc, BBO.has_outputSet)
        outputs = {}
        for s in out_sets:
            for r in self.all(s, BBO.has_resourceOutputRef):
                outputs[self.name(r)] = self.expression(r, inputs, produced, warnings)
        if len(out_sets) > 1:
            warnings.append(f"{len(out_sets)} alternative output sets; Arazzo has one output map per "
                            f"workflow, so their union is written")
        if outputs:
            wf["outputs"] = outputs
        if warnings:
            wf["x-dedl-warnings"] = list(dict.fromkeys(warnings))
        return wf

    def document(self, title=None, version="1.0.0"):
        workflows, skipped = [], []
        for proc, tasks in self.processes():
            if tasks:
                workflows.append(self.workflow(proc, tasks))
            else:
                skipped.append(self.name(proc))
        ecos = sorted(self.g.subjects(RDF.type, DEDL.DataEcosystem), key=str)
        if title is None:
            title = str(self.one(ecos[0], SCHEMA.name)) if ecos and self.one(ecos[0], SCHEMA.name) else "DEDL processes"
        info = {"title": title, "version": version,
                "description": "Generated by dedl2arazzo from a DEDL-O description. The architecture "
                               "(technical elements, operators, dependencies) has no counterpart in "
                               "Arazzo and is not projected."}
        doc = {"arazzo": "1.1.0", "info": info,
               "sourceDescriptions": list(self.sources.values()) or [{"name": "none", "url": "./none.yaml", "type": "openapi"}],
               "workflows": workflows}
        if skipped:
            doc["x-dedl-skipped"] = [f"{p}: no service task" for p in skipped]
        return doc


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("description", type=Path)
    ap.add_argument("-o", "--output", type=Path, help="output file (default: stdout)")
    ap.add_argument("--openapi", action="append", default=[], metavar="ELEMENT=URL",
                    help="location of the OpenAPI description of a technical element (local name)")
    ap.add_argument("--title")
    ap.add_argument("--version", default="1.0.0", help="info.version of the Arazzo document")
    args = ap.parse_args(argv)

    openapi = dict(item.split("=", 1) for item in args.openapi)
    proj = Projector(load(args.description), openapi)
    doc = proj.document(args.title, args.version)
    text = yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=110)
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    n = 0
    for wf in doc["workflows"]:
        for w in wf.get("x-dedl-warnings", []):
            print(f"[{wf['workflowId']}] {w}", file=sys.stderr)
            n += 1
    for s in doc["sourceDescriptions"]:
        for w in s.get("x-dedl-warnings", []):
            print(f"[{s['name']}] {w}", file=sys.stderr)
            n += 1
    print(f"{len(doc['workflows'])} workflows, "
          f"{sum(len(w['steps']) for w in doc['workflows'])} steps, {n} warnings", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
