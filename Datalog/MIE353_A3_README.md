# MIE353 Assignment 3 — Building a Semantic Course Management System

**Fall 2026 | Complete solution and teaching guide**

This project converts a traditional university course management system into two knowledge representations: a rule-based Datalog knowledge base and a semantic RDF knowledge graph. It answers the assignment's twelve questions, explains when the two query languages are equivalent, and discusses why absence of evidence is not evidence of absence under OWL semantics.

## 1. Start here: how to run and submit

The assignment is worth 60 marks and is due December 8, 2026, 11:59 ET. The assignment brief is the authority for grading and submission. This working project includes the original starter data, unchanged `kb_facts.lp`, solution files, PDF report, notebook and a separate independent verification script.

1. Extract this **working project** to a folder. Open that folder in VS Code (or use the provided `.devcontainer`).
2. Create a Python environment and install dependencies. Python 3.11 or 3.12 is a reasonable choice for compatibility. On Windows PowerShell:

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```

   On macOS/Linux:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install -r requirements.txt
   ```

3. Install VS Code's Python and Jupyter extensions, choose the `.venv` kernel, and open `A3_notebook.ipynb`. Alternatively upload the entire working folder to Google Drive, mount it in Colab using the commented configuration lines in Step 1, and set the working directory to this project.
4. In Step 1 **replace `your_utorid` with the actual UTORid**. `NOTEBOOK_FILE` is already set to `A3_notebook.ipynb`; keep the other paths and `RDFS_REASONING = False`.
5. Open `part2_rdf/cms_ontology.owl` in desktop Protégé. Inspect the seven classes and their property domains/ranges; save the file in RDF/XML using File → Save as if required by the assignment. The supplied ontology is generated as standard RDF/XML rather than authored interactively in Protégé. No Protégé GUI verification has been performed here.
6. Run notebook Steps 0–9 in sequence. Expect a satisfiable knowledge base, all five Part 1 results, no undeclared vocabulary warning, all seven SPARQL queries, and six implemented Part 2 Datalog queries (query 6 has no answers). The absence of `query2` in Part 2 is intentional (see Section 10).
7. Compare the generated CSVs with the report and the validation summary. Save the notebook **before** running Step 10 so the ZIP includes the latest copy, then run Step 10. Submit only `A3_<UTORid>.zip` to Quercus. The separately supplied submission-template ZIP has the correct structure but still needs your UTORid and final native notebook run.

**Verification status:** The solution was independently validated against the original CSV and Datalog facts using RDFLib, the actual mapping YAML, a restricted bottom-up rule evaluator, and pandas relational joins. The supplied notebook's Step 8 export code was also used. Native clingo, Morph-KGC, owlrl and the Protégé GUI could not be run in the preparation environment; package installation was blocked by network restrictions. The included independent results are not claimed to be native engine output. Run the original notebook in your own environment and compare before submitting. Grades cannot be guaranteed.

### Files and roles

```text
A3_notebook.ipynb                 Official starter notebook, only config filename changed
A3_report.pdf                     Required answers and complete result tables
part1_datalog/
  kb_facts.lp                     Original facts (unchanged)
  kb_rules.lp                     Five required predicates and integrity constraints
  queries.lp                      Q1b queries 1–5
part2_rdf/
  cms_ontology.owl                RDFS vocabulary encoded in RDF/XML
  cms_mappings.yaml                Six CSV-to-RDF mapping rules
  sparql/query1.sparql ... query7.sparql
  datalog/queries.lp              Translations for 1, 3, 4, 5, 6, 7
 data/                            Six original CSV files
 results/                         Independently generated results and validation summary
 validation/verify_independent.py Offline cross-check (not a substitute for native engines)
 README.md                        This teaching guide (not required in submission ZIP)
```

The submission ZIP deliberately excludes starter data, results, README and the verification script because the brief specifies an exact structure. Use the working archive for teaching and reproduction.

## 2. Learning objectives and conceptual map

By the end, a learner should be able to distinguish facts, rules, ontologies and queries; calculate recursive closure; use negation safely; design a graph schema from relational data; map primary and foreign keys into IRIs; write SPARQL joins, aggregates, regex and set difference; translate supported queries to Datalog; and explain open-world vs closed-world reasoning.

```mermaid
flowchart LR
    F[Given Datalog facts] --> R[Rules and recursive closure]
    R --> Q[clingo: Part 1 query answers]
    C[Six CSV tables] --> M[YARRRML mappings]
    M --> G[RDF instance graph]
    O[Protégé ontology] --> K[Combined knowledge graph]
    G --> K
    K --> S[SPARQL answers]
    G --> D[Export Datalog facts]
    D --> T[Part 2 Datalog rules]
    S --> V[Compare answer sets]
    T --> V
```

| Technology | What it represents | Typical question |
|---|---|---|
| Relational database | Tables, keys, rows | Join enrollment and course records |
| Datalog | Facts and declarative inference rules | What prerequisites follow transitively? |
| RDF | Directed, labelled triples | Which student took which offering? |
| RDFS / OWL | Classes, property vocabulary, schema semantics | Why is a student a person? |
| YARRRML | Declarative transformation from source to RDF | How do CSV columns become triples? |
| SPARQL | Graph pattern query language | Which professor taught at least two courses? |

A knowledge base combines stated facts with a mechanism for deriving new information. An ontology describes the vocabulary and meaning of data; it is not the same as the individual records. A query asks for an answer, not necessarily a new stored fact.

## 3. Datalog foundations

A predicate names a relation; arity is its number of arguments. In `completed(s02, mat187, 41).`, the predicate is `completed/3` and the terms are constants. Lowercase atoms such as `s02` are symbolic constants, uppercase terms such as `S` are variables, and double quotes denote strings. A fact ends with a period. A rule `head :- body.` means the head follows whenever every body condition is true. Commas mean conjunction. Multiple rules with the same head implement alternatives (logical OR). `_` is an anonymous variable, used when the value is irrelevant.

```prolog
passed(S,C) :- completed(S,C,G), G >= 50.
failed(S,C) :- completed(S,C,G), G < 50.
```

Think of `S,C,G` as variables ranging over tuples in `completed`. This is a selection (`G >= 50`) followed by a projection (`S,C`) in relational algebra. A student's multiple attempts can generate both `passed` and `failed` for the same course, without contradiction: these predicates describe existence of attempts, not a unique current status. `G = 50` passes; `G = 49` fails.

### Recursion and least fixed point

```prolog
requires(C,P) :- prerequisite(C,P).
requires(C,P) :- prerequisite(C,X), requires(X,P).
```

The first rule seeds direct edges, and the second composes edges. For a tiny unrelated example `prerequisite(c,b). prerequisite(b,a).`, the first iteration yields `(c,b)` and `(b,a)`, and the next yields `(c,a)`. The process stops when no new tuple is found. There are finitely many course pairs, so positive recursion terminates. Do not write just the direct rule; it misses indirect prerequisites.

For the real question, `mie451` directly requires `mie350` and `mie231`. The chains reach `mie245`, `mat187`, `mie250`, `mat186`, `csc190`, and `csc180`. The report gives the explicit rounds.

### Negation as failure and safety

```prolog
missingPrereq(S,C) :- student(S,_,_), requires(C,P), not passed(S,P).
canTake(S,C) :- student(S,_,_), course(C,_,_,_), not passed(S,C), not missingPrereq(S,C).
```

`not passed(S,P)` succeeds when a matching positive atom cannot be derived from the knowledge base. This covers an unattempted course and a course with only failing attempts. All variables in a negative literal are bound by positive atoms (safety). `missingPrereq` is existential: one missing prerequisite is enough. The second rule implements a universal condition through the absence of a counterexample: a course is eligible if it is not already passed and no prerequisite is missing. A course with no prerequisites is eligible by vacuous truth, provided it has not been passed. Current enrollment is not an exclusion because the brief does not specify it.

Datalog with stratified negation evaluates positive dependencies before negation of them. Here `passed` and `requires` precede `missingPrereq`, which precedes `canTake`. A plain positive Datalog program is monotonic, while the safe negation fragment used here is not: adding a fact can remove derived answers. Clingo is a more general answer-set programming engine; this assignment uses its Datalog-like fragment rather than choice rules or stable-model search.

### Integrity constraints

```prolog
:- requires(C,C).
:- completed(S,C,G), G < 0.
:- completed(S,C,G), G > 100.
```

A headless rule forbids its body from being true in an answer set. The first disallows prerequisite cycles; the others enforce valid grades. Do not add a constraint forbidding failed attempts or missing prerequisites: the starter intentionally contains such cases. A constraint is not a derived predicate.

## 4. Part 1 queries: how to read them

| Query | Logic | Key lesson |
|---|---|---|
| 1 | Join `requires(mie451,P)` with `course(P,T,_,_)` | Recursive closure followed by projection |
| 2 | Join `canTake(S,mie368)` with names | Eligibility and negation |
| 3 | Join `failed(S,_)` with names | Existential witness, not latest status |
| 4 | A year-one teaching assignment and no non-year-one assignment | Universal condition with positive witness |
| 5 | Current `enrolled` joined to `missingPrereq` and names | Detect violations without rejecting the whole dataset |

A student's name is stored as two fields, preserving first and last name separately. Duplicate proofs yield a single Datalog atom (set semantics). `query5(F,L,C)` has three arguments because the answer includes two name fields and the course code.

**Class exercise:** Add `completed(s05, mie368, 50).` to a *copy* of the facts. Predict which query loses Sofia Rossi and why. Then remove the temporary fact; never modify the provided knowledge base for submission.

## 5. RDF, RDFS and OWL foundations

An RDF triple is `(subject, predicate, object)`. Subjects are IRIs or blank nodes; predicates are IRIs; objects can be IRIs, blank nodes or literals. An IRI identifies a resource, while a literal describes a value. For example, `ex:student_9000 on:hasFirstName "Lauren"^^xsd:string` is a name assertion, not a link to another resource. The `rdf:type` predicate asserts class membership.

```turtle
@prefix on: <http://stl.mie.utoronto.ca/mie353#> .
@prefix ex: <http://example.com#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
ex:student_9000 a on:Student ; on:hasFirstName "Lauren"^^xsd:string .
on:Student rdfs:subClassOf on:Person .
```

RDFS supplies `rdfs:subClassOf`, `rdfs:domain` and `rdfs:range`. If `Student` is a subclass of `Person` and Lauren is a Student, Lauren is also a Person. Domain and range axioms entail types; they are **not** SQL foreign-key checks or SHACL validation rules. The ontology uses OWL declarations for object/datatype properties and classes while the intended entailments are RDFS. Object properties link resources; datatype properties link resources to typed literals. Numeric grade/year/category values use `xsd:integer`; IDs remain strings, because arithmetic is not appropriate for identifiers.

OWL uses the open-world assumption: missing information is unknown, not automatically false. RDFS subclass reasoning is monotonic. The notebook optionally materializes RDFS entailments; we leave it off and explicitly traverse the hierarchy in SPARQL Q7. The step 8 exported facts contain only mapped assertions, so Datalog must recreate subclass inference itself.

## 6. Understand the source schema and ontology design

| Source | Rows | Key | Meaning |
|---|---:|---|---|
| universities.csv | 4 | universityId | Institution and country |
| students.csv | 100 | studentId | Student name and email |
| professors.csv | 122 | profId | Professor identity, office, institution |
| courses.csv | 91 | universityId + courseId | 90 unique catalog courses; one exact duplicate |
| offerings.csv | 162 | offeringId | Course delivery, year, instructor |
| transcript.csv | 742 | studentId + offeringId | Grade for a particular student's offering |

The same course code appears at multiple institutions. Treating `csc100` as one global resource would incorrectly conflate courses. `course_UT01_csc100` and `course_UO01_csc100` remain distinct. Two offerings of one catalog course remain distinct and can have different instructors or years. Transcript entries must be resources because a grade belongs to a student–offering pair, not just a student or a course. The actual key pair is unique in the starter transcript. The duplicate catalog row contributes the same triples, naturally deduplicated by RDF set semantics; no unique information is lost. `gradCourse` is numeric and contains 0, 1 and 2; preserve all categories rather than converting to a Boolean. Offering year is calendar year, not the year implied by the course code.

```mermaid
classDiagram
    Person <|-- Student
    Person <|-- Professor
    Professor --> University : affiliatedWith
    Course --> University : courseUniversity
    Offering --> University : offeringUniversity
    Offering --> Course : offeringCourse
    Offering --> Professor : taughtBy
    TranscriptEntry --> Student : recordStudent
    TranscriptEntry --> Offering : recordOffering
    class Person {
        firstName
        lastName
        email
    }
    class TranscriptEntry {
        grade
    }
```

The ontology declares 7 classes, 15 datatype properties and 7 object properties. The report provides the complete domain/range table. To inspect in Protégé: select Classes and expand `Person`; select Object properties to inspect relationships; select Data properties and inspect ranges; optionally open the generated `results/cms_graph.ttl` separately to see instance triples. The ontology file is the schema; the TTL file is the mapped data graph.

## 7. YARRRML: transforming CSV rows into RDF triples

YARRRML is a human-readable YAML serialization of RML. Each mapping describes a source, a subject template and predicate-object pairs. An IRI template uses `$(column)` to substitute the row's value. An object with `type: iri` creates a resource link, while `datatype: xsd:integer` creates a typed literal. Source paths use filenames only, because notebook Step 6 runs the mapping from the CSV directory.

```yaml
mappings:
  transcript:
    sources:
      - [transcript.csv~csv]
    s: ex:record_$(studentId)_$(offeringId)
    po:
      - p: rdf:type
        o: {value: on:TranscriptEntry, type: iri}
      - p: on:recordStudent
        o: {value: 'ex:student_$(studentId)', type: iri}
      - p: on:recordOffering
        o: {value: 'ex:offering_$(offeringId)', type: iri}
      - p: on:grade
        o: {value: '$(grade)', datatype: 'xsd:integer'}
```

For the actual row `9000,OFF67,60`, this gives four triples: an instance of TranscriptEntry, a link to student 9000, a link to offering OFF67 and a typed grade 60. Observe how the student IRI exactly matches the one constructed from `students.csv`. This is a foreign-key-to-IRI transformation. The mapping covers every column of every table, including `office`, `country`, `gradCourse`, `year`, institution links and all IDs. The ontology does not duplicate subclass type facts: `Person` is inferred or queried via subclass paths.

## 8. SPARQL foundations and seven queries

A SELECT query consists of a projection (`SELECT` variables), a graph pattern (`WHERE`), and optional modifiers (`DISTINCT`, `ORDER BY`, `GROUP BY`, `HAVING`). Repeated variables join patterns on the same resource. `a` abbreviates `rdf:type`. Semicolons share a subject. `DISTINCT` eliminates duplicate rows; RDF triples are a set but SPARQL results are generally a multiset. Prefixes abbreviate IRIs. Explicit typed string constants match the typed strings emitted by these mappings.

### Q1 — Highest grade in mie444 at University of Toronto

Follow university → catalog course → offering → transcript entry. `MAX(?grade)` aggregates numeric marks across all matching offerings. Joining by university and course avoids mixing data from other universities. An aggregate returns a scalar rather than listing every grade. If no grades existed, SPARQL's aggregate handling of empty groups would need separate attention; this dataset has matches.

### Q2 — Second-year courses

`REGEX(STR(?code), "^[A-Za-z]{3}2[0-9]{2}$")` implements the stated `XXX2YY` pattern: three letters, a 2, and two digits, with start/end anchors. The year is encoded in the fourth character of the code, not the `offeringYear` or `gradCourse` property. `DISTINCT` removes duplicate titles.

### Q3 — Professors teaching at least two courses

`GROUP BY ?p` counts catalog course resources per professor. `HAVING(COUNT(DISTINCT ?c) >= 2)` avoids counting a professor who taught the same course in two years as teaching two distinct courses. Select full names only after identifying qualifying professor resources. Group by identity, not by name (two different people may have the same name).

### Q4 — Students who took a course taught by Patrick Flores

The path `?p ^on:taughtBy/^on:recordOffering/on:recordStudent ?s` traverses backwards from professor to offering, backwards to transcript entries, then forward to students. A caret means inverse edge; slash composes edges. A transcript row means a student has taken the course whether they passed or failed. `DISTINCT` eliminates repeated students.

### Q5 — Students who never took a course taught by Kelsey Lewis

Start with all students, then subtract those connected to Kelsey via the same offering/record path. SPARQL `MINUS` removes matches with a compatible shared binding (`?s` here), implementing set difference. A correlated `FILTER NOT EXISTS` would also express the same condition for this query. This is a statement about the current dataset only, not a guarantee about real-world history.

### Q6 — Took Control Systems I and failed another course

Identify the exact catalog course resource `?c1`, students associated with it, and another transcript record with `?grade <= 49`. The filter `?c1 != ?c2` excludes a failed attempt of Control Systems I itself, including a retake in another offering. The student may have passed or failed Control Systems I; only the *other* course is required to be failed.

### Q7 — All persons

`?p rdf:type/rdfs:subClassOf* on:Person` first follows the type edge and then zero or more subclass edges. The zero-length case includes direct Person instances, and one or more edges include Students and Professors. This works with the notebook's RDFS reasoning disabled; it uses the ontology's explicitly asserted hierarchy. Select names and email from the common Person vocabulary.

## 9. RDF-to-Datalog export and translation

Step 8 converts each class assertion to a unary predicate and each other triple to a binary predicate. The first letter of the local vocabulary name becomes lowercase. An instance IRI's local name is preserved as a quoted string (our prefixes prevent collisions); typed numeric literals become integer terms. For example:

```prolog
student("student_9000").
hasFirstName("student_9000", "Lauren").
recordStudent("record_9000_OFF67", "student_9000").
grade("record_9000_OFF67", 60).
```

A SPARQL join becomes conjunction with a repeated variable in a Datalog rule. A path becomes a chain of positive literals. Projection becomes the head variables. `DISTINCT` is implicit in Datalog's set semantics.

| SPARQL feature | Datalog technique | Query |
|---|---|---|
| MAX over nonempty set | Find a grade with no greater grade using stratified negation | 1 |
| REGEX / substring | Not available for opaque strings in this vocabulary | 2 |
| COUNT ≥ 2 | Two distinct course witnesses using `C1 != C2` | 3 |
| Property path | Join offering and transcript predicates | 4, 5, 6 |
| MINUS | Define positive exclusion predicate then negate it | 5 |
| Numeric and identity filters | `G <= 49`, `C1 != C2` | 6 |
| Subclass path | Explicit `person(P) :- student(P).` and professor rule | 7 |

The maximum rewrite does not use clingo's `#max` aggregate. Define `targetGrade(G)`, derive `beatenGrade(G)` whenever a larger candidate exists, and select un-beaten candidates. For a finite nonempty set this is exactly the maximum. A strict definition of *positive* Datalog excludes negation, but the assignment explicitly requires negation-style eligibility and absence queries; its safe stratified-negation fragment makes this rewrite valid. The report explains the empty-set distinction.

## 10. Expressiveness limits and open-world reasoning

Q2 has no Datalog rewrite in the assignment's plain vocabulary because course codes are atomic strings. Datalog cannot inspect characters, split strings, or run regular expressions. One could introduce a `courseLevel(C,2)` relation computed upstream, a character relation, or an external string function, but that changes the vocabulary or language. Enumerating the known codes is a hard-coded dataset-specific answer, not a general rewrite. This is why there is no `query2` predicate in `part2_rdf/datalog/queries.lp`.

Q5 illustrates open versus closed worlds. In a closed dataset, not finding a recorded Kelsey course supports a database query answer. In OWL, a student with no known Kelsey record may have taken such a course in a possible model with additional facts. An OWL class expression such as `Student and not (hasTaken some KelseyTaughtOffering)` can describe the intended complement if suitable properties exist, but the reasoner cannot infer membership just because links are absent. Explicit negative facts, closure axioms or complete restrictions would be needed for corresponding classifications. That is not part of the supplied knowledge base.

## 11. Validation and grading checklist

| Rubric item | Points | Evidence |
|---|---:|---|
| Q1a rules | 8 | Five named predicates, safe recursion and integrity checks |
| Q1b queries | 8 | Five rules, full result tables |
| Q1c report | 6 | Fixed-point derivation, retake logic, counterfactual |
| Q2a ontology | 8 | Seven classes, all 22 property domains/ranges and rationale |
| Q2b mappings | 8 | Six sources, all columns, typed values, composite keys |
| Q2c SPARQL | 8 | Seven query files and results |
| Q2d Datalog | 6 | Six general translations and explained omission |
| Q2e report | 8 | Expressiveness, result comparison, OWL semantics, subclass inference |
| **Total** | **60** | All rubric categories addressed; final grading is up to the instructor |

To repeat the independent verification (optional; `pip install pandas rdflib pyyaml`):

```bash
python validation/verify_independent.py
```

It expands the supplied mapping YAML, checks every column is represented and every class/property declared, verifies declared domain/range types, executes all seven SPARQL files with RDFLib, runs the actual Step 8 export code, evaluates the actual simple Datalog rules with an independent fixed-point evaluator, compares answers as unordered sets, checks each query against direct relational joins, and tests the Q1c counterfactual on a temporary fact file. This script is a diagnostic and does not replace the official notebook. The native run is the final acceptance test.

### Independently verified results

| Part 1 query | Result count | Interpretation |
|---|---:|---|
| 1 | 8 | Direct and indirect prerequisites of mie451 |
| 2 | 1 | Sofia Rossi |
| 3 | 3 | Daniel Okafor, Lucas Martin, Omar Haddad |
| 4 | 3 | Emmy Noether, Grace Hopper, Lillian Gilbreth |
| 5 | 2 | Ethan Novak (mie250), Zara Ali (mie368) |

| Part 2 query | SPARQL | Datalog |
|---|---:|---:|
| 1 | 96 (one grade) | 96 (one grade) |
| 2 | 17 titles | Not expressible |
| 3 | 49 names | 49 names |
| 4 | 10 names | 10 names |
| 5 | 95 names | 95 names |
| 6 | 0 names | 0 names |
| 7 | 217 name/email tuples | 217 name/email tuples |

All six translated answer sets match exactly. The mapped graph has 5,760 triples, and the ontology contains 105 triples. Q6 really is empty: the only failing attempt among the six Control Systems I students is a failure of Control Systems I itself, which is not another course. The notebook's Step 9 prints `No answers` rather than writing a CSV for an empty Datalog result; the independent verifier writes an empty header-only CSV for comparison. Q7 yields 217 distinct tuples from 222 persons because five pairs of separate individuals share the same projected name and email. The graph retains each identity.

### Suggested teaching sequence (90 minutes)

- 0–15 min: facts, predicates, joins and grade thresholds; show Omar's two attempts.
- 15–30 min: draw prerequisite paths, compute recursion manually, discuss safe negation and integrity constraints.
- 30–45 min: identify primary/foreign keys, draw graph schema, inspect Protégé classes and properties.
- 45–55 min: map one transcript row by hand, then run notebook Step 6.
- 55–75 min: run SPARQL queries; discuss aggregate, regex, grouping, path, anti-join and inequality.
- 75–85 min: translate queries to Datalog, discuss maximum and count rewrites and regex limitation.
- 85–90 min: open-world reasoning and compare results.

### Troubleshooting

- `ModuleNotFoundError`: install `requirements.txt` in the same kernel environment; restart kernel.
- Missing input files: launch from the extracted working project root, not the submission-template archive.
- Empty graph: check source paths, mapping prefixes, and BOM-aware CSV handling; do not rename the original columns.
- No answer set: inspect integrity constraints; do not remove the given facts to make them pass.
- Part 2 `No query2 rule written yet`: expected and explained, not an incomplete solution.
- SPARQL versus Datalog discrepancies: compare unordered rows, numeric types, distinct course identity, and class inference. Confirm `RDFS_REASONING = False` for the documented setup.
- Missing report in ZIP: ensure `A3_report.pdf` is in project root and the notebook was saved before packaging.

### Further reading

- Assignment brief and original starter notebook (primary requirements).
- YARRRML specification: https://rml.io/yarrrml/spec/
- Morph-KGC mapping guide: https://morph-kgc.readthedocs.io/en/latest/rml/
- W3C RDF 1.1 Concepts: https://www.w3.org/TR/rdf11-concepts/
- W3C SPARQL 1.1 Query: https://www.w3.org/TR/sparql11-query/
- Protégé: https://protege.stanford.edu/
