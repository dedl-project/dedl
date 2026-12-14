# Ontology Requirements Specification for DEDL-O

| | |
|---|---|
| Authors | Lennart Klöpper, Jiahang Chen |
| Creation date | 08.11.2026 (written retrospectively, see below) |
| Last modification date | 13.12.2026 |
| Related projects | DEDL-O 1.0.x |

> **Status:** The CQs with priority High and the statements have been reviewed in a first validation round (see [Requirements completion](#9-requirements-completion)). The CQs with priority Medium and Low are still proposed. Each CQ with priority High or Medium is tested by a SPARQL query (`cqNN.rq`).

This document is the ontology requirements specification document (ORSD) of DEDL-O. Sections 1–7 follow the ORSD template of the LOT methodology ([oeg-upm/LOT-resources](https://github.com/oeg-upm/LOT-resources)); sections 8–10 document further steps of its requirements specification activity. LOT is described by Poveda-Villalón et al., 2022, [doi:10.1016/j.engappai.2022.104755](https://doi.org/10.1016/j.engappai.2022.104755). LOT allows functional requirements as competency questions, as natural language statements or as tables, and to combine them. DEDL-O uses competency questions (CQs; Grüninger and Fox, 1995, [doi:10.1007/978-0-387-34847-6_3](https://doi.org/10.1007/978-0-387-34847-6_3)) for what the ontology must *answer* and statements for what a description must *satisfy*. CQs are tested with SPARQL queries, statements with SHACL shapes. From the next release on, this ORSD is linked from the WIDOCO documentation, as LOT recommends.

**History.** DEDL-O has been developed since 2025 (version 0.1, `dcterms:created` 2025-05-01) from the DEDL information model and the modeling of the case studies. Its requirements were implicit in these sources and in the check rules, but not written down as an ORSD. This document makes them explicit for version 1.0.x and is maintained from now on: LOT works in iterations, and new or changed requirements from maintenance and from users enter here with their status.

## 1. Purpose

DEDL-O provides a machine-readable technical description of data ecosystems across their life cycle. It describes in one graph

- the **system architecture**: the technical elements, the participants that operate them and, optionally, those that use them, the dependencies between technical elements and the endpoints they expose;
- the **system behavior**: the processes of an ecosystem, with their tasks, inputs and outputs;
- the **integration** of the two: which step calls which endpoint, in which order, with which values, and how it authenticates.

The description does not depend on the concept or initiative an ecosystem implements, e.g., a data space, a data trustee or an IoT platform. They are described with the same terms, so that they can be compared and combined.

The description gives the parties that build and run an ecosystem a shared vocabulary for its technical side. Participants can use it to learn what an ecosystem offers and what they must provide and call to join it. Operators and architects can use it to assess what a change affects, to analyze and compare ecosystems and to derive deployment artifacts for their technical elements. Integrators can use it to derive integration artifacts such as API workflows instead of implementing each ecosystem by hand, and to find what links several ecosystems. Tools can use it to check descriptions.

## 2. Scope

| In scope | Out of scope |
|---|---|
| data ecosystems and their composition, their technical elements and the participants that operate them | execution and monitoring of processes at runtime (execution artifacts such as Arazzo can be generated from DEDL-O) |
| dependencies between technical elements, endpoints with method, path and schemas | semantics of usage policies and contracts (no ODRL or IDS alignment) |
| processes based on BBO: tasks, gateways, input and output sets, data flow | deployment and infrastructure beyond the container image |
| integration: which task calls which endpoint, parameter mappings, authentication | business models and legal agreements between participants |
| classification of security mechanisms (auxiliary vocabulary) | error paths of processes, i.e., how a process continues when a call fails |

## 3. Implementation language

OWL 2, published as Turtle, RDF/XML, JSON-LD and N-Triples.

## 4. Intended end users 

| ID | User | Interest |
|---|---|---|
| U1 | participant (organization or individual) that wants to join an ecosystem | which processes it can run, which inputs it must provide itself, which endpoints it will call and who operates them and how it authenticates |
| U2 | ecosystem operator or architect | describe and maintain the ecosystem, assess changes, analyze and compare it with others, deploy its technical elements |
| U3 | integrator or software developer who connects systems to one or more ecosystems, e.g., the provider of a data space portal | derive integration artifacts (workflows, forms) from the description instead of implementing each ecosystem by hand; find what several ecosystems share |
| U4 | ontology developers | extend DEDL-O without breaking existing descriptions |

Decision makers, researchers and learners benefit indirectly, through analyses and tools built on DEDL-O.

## 5. Intended uses

| ID | Use case | Users | Requirements |
|---|---|---|---|
| UC1 | **Onboarding.** A new participant wants to join ecosystem *E*. It needs to know which processes exist, which inputs it must provide itself, which endpoints the processes call and who operates them, and how to authenticate. | U1 | CQ1, CQ4, CQ5, CQ7–CQ9, CQ11, CQ17, CQ24 |
| UC2 | **Integration planning.** A tool reads the description of a process and derives the sequence of API calls with their parameters, e.g., an execution plan or an Arazzo workflow. | U3 | CQ3, CQ6–CQ9, CQ13–CQ16, CQ20, S3–S5 |
| UC3 | **Change and dependency analysis.** An operator wants to know what depends on a technical element before changing or retiring it, or when it is compromised, e.g., through a vulnerable container image, and whether a technical element that executes a process depends on all technical elements the process calls. | U2 | CQ1, CQ2, CQ10, CQ12, CQ18, CQ23, CQ28, S6 |
| UC4 | **Model quality.** An author wants to know whether a description is complete and consistent before tools use it. | U2, U4 | S1–S8, CQ19 |
| UC5 | **Analysis and comparison.** An operator or architect wants to know how the architecture and processes of an ecosystem differ from another one or from an earlier version, how concentrated its dependencies are, and which security and sovereignty properties the description supports. | U2 | CQ1, CQ2, CQ4, CQ11, CQ18, CQ21; later: CQ22, CQ25, CQ26 |
| UC6 | **Deployment.** An operator wants to derive deployment artifacts for its technical elements from the description, e.g., Docker Compose or Kubernetes manifests or a test environment. | U2, U3 | CQ1, CQ2, CQ23 |
| UC7 | **Cross-ecosystem integration.** An architect or integrator wants to know which participants and technical elements several ecosystems share and which processes link them. | U2, U3 | CQ22, CQ27 |

**Who carries out a use.** UC1–UC7 can be carried out by people or by AI assistants acting for them, e.g., an assistant that explains to a new participant how to join (UC1), explains why a process is affected by a change (UC3) or compares two ecosystems (UC5). DEDL-O gives such an assistant a fixed vocabulary with definitions, the CQ queries as tools whose answers can be traced back to the description, and the shapes to check what it produces. This adds no requirements beyond those of UC1–UC7.

**Further uses** (not requirements of this version). DEDL-O also serves as target vocabulary for drafting architectures from natural-language requirements, which is subject of ongoing work; such drafts are checked with S1–S8 (UC4).

## 6. Ontology requirements

### 6a. Non-functional requirements

| ID | Requirement | Status |
|---|---|---|
| NF1 | The ontology has a persistent namespace that serves HTML documentation, Turtle, JSON-LD, RDF/XML and N-Triples by content negotiation. | met: `https://w3id.org/dedl` |
| NF2 | Every release has a version IRI, a version number and a citable DOI. | met for 1.0.0 |
| NF3 | Labels, comments and documentation are in English. | met |
| NF4 | The ontology is published under an open licence. | met: CC BY 4.0 |
| NF5 | Existing vocabularies are reused where they fit (BBO, schema.org, WoT, DCAT, Dublin Core) instead of minting new terms. | met |
| NF6 | The ontology has no critical pitfalls in OOPS! and is FAIR according to FOOPS!. | met: no critical pitfalls, FOOPS! 0.89 (`quality/releases/v1.0.0`) |
| NF7 | The ontology is consistent under an OWL 2 reasoner. | met: HermiT 1.4.5 (via ROBOT 1.9.11, `quality/check_quality.py --robot`) finds it consistent with no unsatisfiable classes, also together with each case-study description |
| NF8 | A new version does not break existing descriptions unless it is marked as incompatible. | met: `owl:incompatibleWith` for 0.1 |

### 6b. Functional requirements

LOT groups functional requirements into lists or tables of competency questions and sentences. The CQs ask what a description states at interface level; whether a workflow actually runs is out of scope.

#### Competency questions

**Terms.** *Technical element* stands for `dedl:TechnicalDataEcosystemElement`, e.g., an identity provider, a storage or an interface; it is always written in full, because *element* alone would include participants (`dedl:DataEcosystemElement`). *Participant* stands for `dedl:Participant`, and *task* for a `BBO:task`; a *service task* is a task that calls an endpoint. Placeholders: *E* ecosystem, *T* technical element, *P* process, *ST* service task, *G* gateway, *EP* endpoint, *CI* container image, *D* data item, i.e., an input or output of a task or process.

**Fields.** The CQ table uses the requirement fields of the LOT template: *ID*, *Competency question*, *Domain* (A = architecture, P = process, I = integration, X = all three layers), *Answer*, *Status*, *Provenance*, *Priority* and *Comments*. *Status* uses the six LOT values, for CQs and statements alike (see below). *Provenance* says where a requirement comes from (see below). Three deviations: *Answer* gives the form of the answer rather than an example answer, since the concrete answers per case study come from the SPARQL tests; *Superseded by* is not a column of its own: a superseded requirement names its successor in the status cell (e.g., *Superseded by CQ9a, CQ9b*); and *Main terms* is added, because DEDL-O already exists and the column replaces the pre-glossary (Sect. 7). The statements table adds *Checked by*, the shape or rule that checks a statement.

**Status** (LOT values).

| Status | Meaning |
|---|---|
| **Proposed** | formulated by the ontology developers, not yet confirmed |
| **Accepted** | confirmed by users in the validation round (Sect. 9) |
| **Rejected** | judged not needed in the validation round |
| **Pending** | cannot be decided yet, because no case study can check it |
| **Deprecated** | was accepted, no longer applies |
| **Superseded** | replaced by the requirements named in the status cell |

**Priorities** (LOT: High, Medium, Low).

| Priority | Meaning |
|---|---|
| **High** | core questions of the intended uses that support stakeholders in identifying, assessing and joining an ecosystem and operators in changing its technical elements, i.e., onboarding, integration planning, change and dependency analysis, and the comparison of ecosystems; tested first |
| **Medium** | more detailed questions, or questions for further uses; tested with SPARQL as well |
| **Low** | later work; may need further terms or a case study that uses them |

**Provenance.** Where a requirement comes from; a CQ can have several.

| Provenance | Meaning |
|---|---|
| *UC1* … *UC7* | the use case the question serves (Sect. 5) |
| *Information model* | a concept of the DEDL information model (Sect. 8) |
| *R1* … *R18* | a check rule that existed before the requirement was written down (table below) |
| *Case study* | a gap or error found while modeling a case study; the comment says which |
| *Review round* | raised by a user in the validation round (Sect. 9) |

**Check rules.** All 18 check rules, including those named as provenance above. All but R3 are SHACL shapes, and R3 is checked by the validator, which runs all of them over a description (Sect. 10).

| Rule | Checks that |
|---|---|
| R1 | for every process, some technical element depends on every technical element whose endpoints the process calls |
| R2 | the declared inputs of a process are exactly the data its tasks and gateways use but no task produces |
| R3 | every identifier in the body of a condition is a data resource listed through `evaluatesDataResource`, and every listed data resource occurs in the body |
| R4 | every placeholder in the path of an endpoint has a path parameter of the same name, and every path parameter has a placeholder |
| R5 | every data resource is in an input or output set (BBO) |
| R6 | every value template has placeholders, these match the data resources listed through `insertsDataResource`, and these are in the input set of the task |
| R7 | every parameter mapping belongs to a task and takes its value in exactly one way (source, constant or template); constants and templates only for request fields |
| R8 | a call is complete: the task fills every parameter and every required request field of the endpoint it invokes |
| R9 | every output of a task is used by a later task or condition or returned by the process; a warning, since a description may leave out what a technical element does internally |
| R10 | every endpoint with a request body states its content type |
| R11 | every service task invokes exactly one endpoint, and every endpoint is exposed by exactly one technical element |
| R12 | input mappings fill fields of the request of the invoked endpoint, and output mappings read fields of one of its responses |
| R13 | the input and output sets of every task contain exactly the data its parameter mappings read and write |
| R14 | a task or gateway uses data produced in the process only after a task that produces it |
| R15 | every declared output of a process is produced by one of its tasks or passed through from its inputs |
| R16 | every endpoint states whether it requires authentication; if so, it has exactly one scheme, if not, neither scheme nor protocol |
| R17 | every process has a start and an end event, every element is reachable from a start event, and an end event is reachable from every element |
| R18 | every endpoint with the bearer scheme has an `Authorization` header parameter |

| ID | Competency question | Domain | Main terms | Answer | Status | Provenance | Priority | Comments |
|---|---|---|---|---|---|---|---|---|
| CQ1 | Which technical elements belong to data ecosystem *E*, and which participant operates each of them? | A | `technicalDataEcosystemElement`, `operatedBy` | pairs (technical element, participant), one participant per technical element | Accepted | UC1, UC3, UC5, UC6 | High | Inventory of an ecosystem; entry point for most other questions. |
| CQ2 | On which technical elements does technical element *T* depend, directly or transitively? | A | `dependsOn` | list of technical elements, each with whether it is a direct dependency | Proposed | UC3, UC5, UC6 | Medium | Operators come from CQ1. The transitive part is answered with a property path (`dependsOn+`), so no `owl:TransitiveProperty` is needed. |
| CQ3 | Which endpoints does technical element *T* expose, with HTTP method and path? | A | `endpoint`, `exposedBy`, `schema:httpMethod`, `path` | triples (endpoint, method, path) | Proposed | UC2 | Medium | No call is possible without the endpoint. Method and path reuse WoT and schema.org terms. |
| CQ4 | Which processes does data ecosystem *E* offer? | P | `process`, `byDataEcosystem` | list of processes | Proposed | UC1, UC5 | Medium | What can a participant do in this ecosystem? |
| CQ5 | Which inputs does process *P* require, and which of them are optional? | P | `BBO:InputSet`, `optionalInputRef` | list of the inputs of *P*, each marked required or optional | Accepted | UC1 | High | What must a participant bring? `optionalInputRef` extends BBO for optional inputs. |
| CQ6 | Which data does a task of process *P* use that an earlier task produced? | P | `BBO:OutputSet`, `BBO:InputSet`, `BBO:SequenceFlow` | triples (data, producing task, consuming task) | Proposed | UC2, R14 | Medium | Makes the data flow between tasks explicit, which BPMN diagrams leave implicit. |
| CQ7 | Which endpoint does each service task of process *P* invoke? | P, I | `invokesEndpoint` | pairs (service task, endpoint), one endpoint per task | Accepted | UC1, UC2 | High | Links a task to the endpoint it calls. |
| CQ8 | For each field of a request that service task *ST* sends (path, header or body), where does its value come from: data produced earlier, a constant, or a template? | I | `mapsInput`, `target`, `source`, `constantValue`, `valueTemplate`, `insertsDataResource` | per field exactly one of: data (with the task or process input it comes from), constant, template (with the data it inserts) | Accepted | UC1, UC2, R7 | High | Each value has exactly one origin (S4). Data produced earlier includes the inputs of the process. Constants and templates cover values that no task produces. |
| CQ9 | How does a service task authenticate when it calls endpoint *EP*: is authentication required, which scheme, and which data produced earlier carries the credential? | A, I | `authenticationRequired`, `authenticationScheme`, `httpParameter`, `mapsInput` | per call: required yes/no, scheme (e.g., Bearer), data that carries the credential | Accepted | UC1, UC2, R16, R18, Case study | High | Authentication is where integrations most often fail. Uses part A of the security vocabulary. Found in S³I: the token request was first described with the realm missing from its URL and as JSON instead of form-encoded, and would have failed. |
| CQ10 | Which technical elements does process *P* call, and which technical elements could send all of these calls, i.e., depend on each of them? | X | `invokesEndpoint`, `exposedBy`, `dependsOn` | the called technical elements; the technical elements that depend on each of them (none if no described technical element can send all calls of *P*) | Accepted | UC3, R1 | High | Example: if a process calls an identity provider and a registry, a backend that depends on both could send all calls, but the identity provider could not. DEDL-O does not state who executes a process, so the answer lists candidates, not the actual executor. If it is empty, a dependency or the executing client is missing from the description, and S6 is violated. |
| CQ11 | Which participants does process *P* involve, i.e., operate a technical element that the process calls? | X | `invokesEndpoint`, `exposedBy`, `operatedBy` | list of participants with the technical elements they operate | Proposed | UC1, UC5 | Medium | With whom does a participant deal when it runs this process? |
| CQ12 | Which processes are affected if technical element *T* changes? | X | `exposedBy`, `invokesEndpoint`, `dependsOn` | list of processes with the affected tasks | Accepted | UC3 | High | Impact of a change; needs architecture, process and integration together. |
| CQ13 | With which alternative results can process *P* end? | P | several `BBO:OutputSet` | list of output sets with their data | Proposed | UC2 | Medium | A process can end with alternative results, e.g., success or rejection. |
| CQ14 | On which data does gateway *G* decide, and which data is therefore needed although no task consumes it? | P | `BBO:ExclusiveGateway`, `BBO:FormalExpression`, `evaluatesDataResource` | list of data, each with whether a task consumes it | Proposed | UC2, R2, Case study | Medium | Data needed only for a decision is easy to miss when describing a process. Found in S³I: the input `createDefaultHMI` only decides at a gateway whether a default HMI is created; no task uses it, so it was first missing from the description. |
| CQ15 | Which media type and body structure does a request to endpoint *EP* need? | A | `hctl:forContentType`, `requestHttpBodySchema`, `jsonschema:propertyName` | media type and list of body properties | Proposed | UC2, R10, Case study | Medium | Needed to build a request. Reuses `hctl` and `jsonschema`. Found in S³I: two endpoints with a request body had no content type. |
| CQ16 | Which fields of the response of endpoint *EP* are read into which data of the process? | I | `mapsOutput`, `httpResponse`, `responseHttpBodySchema` | pairs (response field, data) | Proposed | UC2, R13 | Medium | Closes the data flow from the response back into the process. |
| CQ17 | What does a new participant need to join ecosystem *E*: which processes it runs, which inputs it must provide itself, and which endpoints it will call and who operates them? | X | combines CQ4, CQ5, CQ7, CQ11 | per process: own inputs and the operators of the called technical elements | Accepted | UC1 | High | The onboarding question in one piece; adds no terms of its own. |
| CQ18 | For each participant, which of its technical elements are called by processes, and which technical elements of other participants depend on them? | X | `operatedBy`, `invokesEndpoint`, `exposedBy`, `dependsOn` | triples (technical element, process, dependent technical element of another participant) | Proposed | UC3, UC5 | Medium | Dependencies between participants, relevant for operating shared technical elements. |
| CQ19 | Which endpoints and technical elements are not used by any process? | X | `invokesEndpoint`, `exposedBy` | list of endpoints and technical elements | Proposed | UC4 | Medium | Not necessarily empty, because a description may contain endpoints that no described process calls. Rather a model-quality check; candidate for a SHACL shape. |
| CQ20 | Which parameter values must be transformed before sending, e.g., base64url-encoded? | A | `valueEncoding`, `httpLocation` | pairs (field, encoding) | Proposed | UC2, Case study | Medium | Needed when a value is sent in another encoding than it was produced; OpenAPI does not state this. Found in both case studies: the AAS repository and registry expect identifiers base64url-encoded. |
| CQ21 | Which participants receive data *D* in process *P*, e.g., personal data such as a name? | X | `mapsInput`, `source`, `insertsDataResource`, `invokesEndpoint`, `exposedBy`, `operatedBy` | per data item: endpoint, technical element and operating participant that receive it directly | Accepted | UC5 | High | Which data counts as personal is given by the asker, not by the description. Only direct recipients are visible: whether a technical element passes the data on internally, e.g., to a database or another service, is not described. |
| CQ22 | Of which data ecosystems is ecosystem *E* composed, and which processes cross their boundaries? | A, X | `composedOf`, `partOf` | list of ecosystems; processes with tasks in more than one of them | Proposed | Information model, UC5, UC7 | Low | federation of ecosystems; analysis (UC5) and cross-ecosystem integration (UC7) |
| CQ23 | From which container image is each technical element deployed? | A | `containerImage` | pairs (technical element, container image) | Proposed | UC3, UC6 | Medium | Answers what a deployment tool takes from the description (image, operator via CQ1, dependencies via CQ2); ports, start commands and configuration stay outside DEDL-O (see Scope) |
| CQ24 | Which identity provider issues the token that a service task presents to endpoint *EP*? | X | `mapsInput`, `mapsOutput`, `invokesEndpoint`, `IdentityProvider` | per call: identity provider and the service task that obtained the token | Proposed | UC1, R16 | Low | refines CQ9; follows the token back to the service task that obtained it |
| CQ25 | Which access control model and policy language govern the data of each entity? | A | `Entity`, `policy`, `accessControlModel`, `policyLanguage` | per entity: access control model and policy language | Pending | Information model, UC5 | Low | analysis (UC5); uses the auxiliary security vocabulary; no case study models it |
| CQ26 | Which participants use technical element *T*? | A | `uses`, `usedBy` | list of participants | Proposed | Information model, UC5 | Low | Only covers participants described with `uses`; descriptions usually model operators, not all users. |
| CQ27 | Which participants and technical elements belong to more than one ecosystem, and which endpoints are called by processes of another ecosystem? | A, X | `inDataEcosystem`, `byDataEcosystem`, `invokesEndpoint`, `exposedBy` | shared participants and technical elements; endpoints with the calling process and its ecosystem | Pending | UC7 | Low | Not verifiable yet, because the case studies are described separately |
| CQ28 | If container image *CI* is compromised, which technical elements run it, who operates them, and which processes, participants and data are affected? | A, X | `containerImage`, `operatedBy`, `dependsOn`, `invokesEndpoint`, `exposedBy` | technical elements with their operators; dependent technical elements; affected processes with the participants they involve and the data they send to them | Proposed | UC3 | Medium | Combines CQ23 with CQ11, CQ12 and CQ21. Scanners find the vulnerable image; the description adds the processes, participants and data across organizations. A digest in `containerImage` identifies the image more reliably than a tag. Only as complete as the images in the description. |

#### Statements

Requirements that a description must *satisfy* rather than questions it must answer. They are checked, not queried: under the open-world semantics of OWL a cardinality restriction does not reject an incomplete description, so each statement gets a SHACL shape (Sect. 10). The check rules above add further constraints; this list keeps the requirements behind them.

| ID | Statement | Provenance | Checked by | Status |
|---|---|---|---|---|
| S1 | Every technical element is operated by exactly one participant. | OWL restriction on `TechnicalDataEcosystemElement` | SHACL Core | Accepted |
| S2 | Every data ecosystem has at least one participant, one process and one technical element; every participant, technical element and process belongs to an ecosystem. | OWL restrictions on `DataEcosystem`, `DataEcosystemElement`, `Process` | SHACL Core | Accepted |
| S3 | Every service task invokes exactly one endpoint, and every endpoint is exposed by exactly one technical element. | R11 | SHACL Core | Accepted |
| S4 | Every parameter mapping connects a field of a request or response with exactly one of: a data item of its task, a constant or a template. | R7 | SHACL Core | Accepted |
| S5 | A process uses data only after a task has produced it or it is an input of the process. | R14 | SHACL-SPARQL | Accepted |
| S6 | Every process can be executed by a described technical element, i.e., one that depends on all technical elements the process calls. | R1 | SHACL-SPARQL | Accepted |
| S7 | Every data ecosystem, participant, technical element, endpoint, entity, policy and process has a name (`schema:name`). | OWL restriction on `Base` | SHACL Core | Accepted |
| S8 | Every technical element has a type more specific than technical element, e.g., API or identity provider. | Review round | SHACL-SPARQL | Accepted |

## 7. Pre-glossary of terms

Omitted: DEDL-O already exists, so the *Main terms* column of each CQ names the ontology terms directly.

## 8. Sources

The requirements are drawn from these sources (LOT: data exchange identification, not part of the ORSD template):

- the DEDL information model (Klöpper, Chen, Roßmann, WorldCIST 2026, [doi:10.1007/978-3-032-32026-1_7](https://doi.org/10.1007/978-3-032-32026-1_7));
- BPMN 2.0 as formalized by BBO, the W3C WoT Thing Description (`hctl`, `jsonschema`) and DCAT;
- the API descriptions of the modeled technical elements (OpenAPI documents of the S³I services, Keycloak, OPA);
- the case studies Organizational S³I (depth) and Catena-X (breadth), including the findings recorded while modeling them;
- the check rules R1–R18, which were run over the case-study descriptions while modeling them and are listed in Sect. 6b.


## 9. Requirements completion

LOT asks domain experts and users to confirm that the requirements are correct, complete, consistent, verifiable, comprehensible, unambiguous and concise (LOT, Sect. 3.1.5). Open points:

- CQ25 and CQ27 are not verifiable with the current case studies (status Pending).
- CQ9 and CQ10 bundle several questions; they are split if their queries differ.

**Validation round.** The CQs with priority High and the statements are reviewed by the co-authors and by users of DEDL-O, e.g., students who built tools on it. Reviewers mark each requirement as accept, change or reject and name requirements that are missing. Requirements that reviewers confirm change their status from Proposed to Accepted. Requirements they ask to change are reworded first. Requirements raised by reviewers enter with the provenance *Review round*, e.g., S8. The first round took place in December 2026 for version 1.0.1. The CQs with priority Medium and Low follow in a later round.

## 10. Tests

Each accepted CQ becomes a test (LOT: functional ontological requirements formalization):

- `cq/cqNN.rq` next to this document: one SPARQL query per CQ, with the requirement ID and a short description in the header comment, and parameters such as *E* or *P* as `VALUES`.
- The runner executes the queries over the case studies and records per CQ the query, the answer and whether it was answered. It lives with the case studies, because it needs the case-study graphs.
- S³I (depth) should answer all questions with priority High and Medium; CQ21 may be empty for Catena-X, which describes no personal data. Catena-X (breadth) should answer at least CQ1–CQ4, CQ7, CQ10 and CQ11.

Each statement is checked by a SHACL shape (`../shapes/dedl-shapes.ttl`):

- The shapes cover S1–S8, the OWL restriction on `Entity` and the check rules R1, R2 and R4–R18, in SHACL Core where a cardinality or value suffices and in SHACL-SPARQL where a rule follows paths through a process or compares placeholders in paths and templates with edges. R9 reports a warning, not a violation, because a description may leave out what a technical element does internally. R3 compares the identifiers in a FEEL condition with the data resources listed for it, which needs a tokenizer rather than a shape, and is checked in Python by `validate.py`.
- `shapes/validate.py` validates a description with dedl.ttl as ontology graph, so that subclasses resolve, adds the results of R3 and groups all results by statement or rule.
- `shapes/tests/` holds a synthetic description that satisfies every shape and 50 mutations of it, at least one per requirement, each of which must be detected (`test_shapes.py`).
