# Reconcile hyperparameterDatatype's property kind with datatype-IRI values

This is independent of the fine-tuning extension. In the current schema,
`mlips:hyperparameterDatatype` is an `owl:DatatypeProperty` with range
`rdfs:Resource`. The shared vocabulary supplies XSD datatype IRIs as its objects.
For example, the intended pattern is:

```turtle
mlips:hyperparameterDatatype a owl:DatatypeProperty ;
    rdfs:range rdfs:Resource .
mlips:numLayers mlips:hyperparameterDatatype xsd:integer .
```

The object `xsd:integer` is an RDF resource, not a literal data value. This does
not match the OWL data-property assertion form. It can pass the current partial
RDFS/datatype gate, which is not an OWL 2 DL profile check.

## Reproduce from a checkout

```sh
.venv/bin/python - <<'PY'
from rdflib import Graph, Namespace, RDF, URIRef
g = Graph().parse('artifacts/ontology/mlips.ttl')
g.parse('artifacts/kg/mlips-vocab.ttl')
m = Namespace('https://w3id.org/mlips#')
print('Declaration:', list(g.objects(m.hyperparameterDatatype, RDF.type)))
for subject, value in g.subject_objects(m.hyperparameterDatatype):
    if isinstance(value, URIRef):
        print('Resource-valued assertion:', subject, value)
PY
```

Please decide whether this should be annotation metadata carrying datatype IRIs,
or a data property with a literal encoding and an appropriate datatype range.
Either route needs coordinated changes to the source XHTML, vocabulary, shapes
and consumers. Changing the property kind should not be described as a purely
editorial correction without reviewing compatibility.

The patch should be tested with both OWL profile validation and reasoning over
the relevant schema/vocabulary/data closure. This report identifies a concrete
property-kind problem, not a proof that every OWL interpretation of the current
graph is globally inconsistent.
