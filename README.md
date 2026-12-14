# DEDL-O – Data Ecosystem Description Language Ontology

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24052637.svg)](https://doi.org/10.5281/zenodo.24052637)

DEDL-O is an OWL ontology for describing the technical architecture of data ecosystems, their processes and the connection between both. Its integration layer states which process step calls which API endpoint and how data is mapped between them, which neither architecture nor process vocabularies can express on their own.

DEDL-O is the ontology of DEDL, the Data Ecosystem Description Language, whose information model was published at [WorldCIST 2026](https://link.springer.com/chapter/10.1007/978-3-032-32026-1_7).

| | |
|---|---|
| Namespace | `https://w3id.org/dedl#` (prefix `dedl`) |
| Current version | 1.0.1, <https://w3id.org/dedl/1.0.1> |
| Previous versions | 1.0.0, <https://w3id.org/dedl/1.0.0> (compatible); 0.1, <https://w3id.org/dedl/0.1> (not compatible with 1.0.x) |
| Documentation | <https://w3id.org/dedl> |
| JSON-LD context | <https://w3id.org/dedl/context.jsonld> |
| DOI | [10.5281/zenodo.24052637](https://doi.org/10.5281/zenodo.24052637) (all versions, resolves to the latest; the DOI of each version is listed on Zenodo) |
| License | [CC BY 4.0](LICENSE) for the ontology and documentation, [LGPL-3.0-or-later](COPYING.LESSER) for code |

## Structure

DEDL-O describes a data ecosystem in three layers of one graph:

- **Architecture layer:** the technical elements of an ecosystem (`dedl:TechnicalDataEcosystemElement` and subclasses such as `dedl:API` or `dedl:IdentityProvider`), their directed dependencies (`dedl:dependsOn`) and who operates them (`dedl:operatedBy`).
- **Process layer:** processes, service tasks, gateways and sequence flows, reused from the BPMN-based ontology [BBO](https://www.irit.fr/recherches/MELODI/ontologies/BBO/index-en.html), with declared input and output sets.
- **Integration layer:** which service task invokes which endpoint (`dedl:invokesEndpoint`) and how each request parameter is filled (`dedl:ParameterMapping`).

Further reused vocabularies: schema.org, DCAT, W3C Web of Things (hypermedia controls and JSON schema), DMN FEEL for conditions, Dublin Core terms.

## Using DEDL-O

The ontology resolves by content negotiation: `https://w3id.org/dedl` returns the HTML documentation for browsers and Turtle, RDF/XML, JSON-LD or N-Triples for RDF clients.

```bash
curl -L -H "Accept: text/turtle" https://w3id.org/dedl
```

## Repository content

| Path | Content |
|---|---|
| `dedl.ttl` | the ontology (source of truth) |
| `docs/` | documentation of the current version, served at https://w3id.org/dedl |
| `docs/1.0.1/`, `docs/1.0.0/`, `docs/0.1/` | documentation of each released version |
| `docs/context.jsonld` | JSON-LD context with short names for all `dedl:` terms |
| [`requirements/ORSD.md`](requirements/ORSD.md) | ontology requirements specification (LOT): purpose, scope, users, intended uses, competency questions and statements |
| `quality/` | script for the OOPS!, FOOPS! and ROBOT (HermiT, OWL 2 DL) checks; results per release in `quality/releases/` |
| `shapes/` | SHACL shapes for descriptions (`dedl-shapes.ttl`), validator `validate.py` and negative tests in `shapes/tests/` |
| `arazzo/` | `dedl2arazzo.py`, which projects the processes of a description onto an [Arazzo 1.1](https://spec.openapis.org/arazzo/latest.html) workflow document and lists what does not carry over; example and tests in `arazzo/tests/` |
| `scripts/` | `widoco_postprocess.py`, which corrects the order of authors and the release date in the WIDOCO output |

Install the Python dependencies with `pip install -r requirements.txt`.

The documentation is generated with [WIDOCO](https://github.com/dgarijo/Widoco) 1.4.25. Introduction, references and namespace table are written by hand.

Parts of the code and tests were developed with the assistance of Claude (Anthropic). The authors reviewed all of it and are responsible for the content.

## Citation

> Lennart Klöpper, Jiahang Chen. Data Ecosystem Description Language Ontology (DEDL-O). Version 1.0.1. https://w3id.org/dedl/1.0.1. DOI: [10.5281/zenodo.24052637](https://doi.org/10.5281/zenodo.24052637)

## License

The DEDL vocabulary (`dedl.ttl`), its documentation, the SHACL shapes (`shapes/dedl-shapes.ttl`), the competency question queries (`requirements/cq/`) and the example descriptions are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), see [LICENSE](LICENSE).
The Python code (all `.py` files, in `shapes/`, `quality/`, `arazzo/` and `scripts/`) is licensed under the [GNU Lesser General Public License v3.0 or later](https://www.gnu.org/licenses/lgpl-3.0.html), see [COPYING.LESSER](COPYING.LESSER) and [COPYING](COPYING); each file states this in an SPDX header.
Copyright © 2026 RWTH Aachen University, Institute for Man-Machine Interaction (MMI). Authors: Lennart Klöpper, Jiahang Chen.
Third-party components bundled with the generated documentation in `docs/resources/` and `docs/webvowl/` (e.g., jQuery, D3, WebVOWL) remain under their own licenses.
