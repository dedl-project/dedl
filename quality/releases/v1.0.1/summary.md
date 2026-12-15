# Quality checks for DEDL-O

Date: 2026-12-15 · version of the checked file: 1.0.1

## OOPS!

Scanned: local `dedl.ttl`, sent as RDF/XML to https://oops.linkeddata.es/rest

Pitfalls by importance: 2 Important, 4 Minor

| Code | Importance | Pitfall | Affected | Examples |
|---|---|---|---|---|
| P04 | Minor | Creating unconnected ontology elements | 5 | Person, Decision, Organization, EntryPoint, Process |
| P07 | Minor | Merging different concepts in the same class | 2 | IdentityAndAccessManagement, AuditAndLogging |
| P08 | Minor | Missing annotations | 17 | DataSchema, Task, Process, Expression, Person, Identity, Organization, EntryPoint |
| P11 | Important | Missing domain or range in properties | 10 | source, correspondsToDataProperty, target, httpMethod, forContentType, endpointURL, propertyName, description |
| P13 | Minor | Inverse relationships not explicitly declared | 33 | policyLanguage, status, identity, optionalInputRef, authorizationPattern, policy, requestHttpBodySchema, authorizationArchitecture |
| P30 | Important | Equivalent classes not explicitly declared | 1 | Individual, Person |

Suggestion: SUGGESTION: symmetric or transitive object properties. (composedOf, partOf, dependsOn)

## FOOPS!

Assessed: https://w3id.org/dedl (published version)

Overall score: **0.91**

| Category | Passed | Run |
|---|---|---|
| Findable | 15 | 16 |
| Accessible | 3 | 4 |
| Reusable | 244 | 245 |
| Interoperable | 3 | 3 |

Failed checks:
- R1 Ontology declares detailed metadata: The following metadata was not found: logo
- F4 Ontology found in community registry: Ontology not found in a public registry
- A2 Ontology metadata are accessible, even when the ontology is not: Ontology not found in a public registry

## ROBOT

Checked: local `dedl.ttl` with ROBOT version 1.9.11 and HermiT 1.4.5.456

OWL 2 DL profile: **in profile**

| Checked with HermiT | Result |
|---|---|
| dedl.ttl | consistent, no unsatisfiable classes |
