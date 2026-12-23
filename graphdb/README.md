# GraphDB setup

Tested with GraphDB 10.8.9.

## 1. Start GraphDB

With Docker:

```bash
docker run -d --name graphdb -p 7200:7200 -e GDB_JAVA_OPTS="-Dhttp.agent=SpaceLiabilityKG/1.0-student-project" ontotext/graphdb:10.8.9
```

With GraphDB Desktop: open its settings and add the Java option `-Dhttp.agent=SpaceLiabilityKG/1.0-student-project`, then restart. (The desktop version was not tested.)

**Do not skip the `http.agent` option.** Wikidata refuses requests without an identifying user agent, and the federated queries then fail with "Please set a user-agent".

## 2. Create the repository and load the data

Easiest: run the notebook with GraphDB running. Section 12.1 creates the repository, loads the graph and compares the answers.

By hand, from the project folder:

```bash
curl -F config=@graphdb/repo-config.ttl http://localhost:7200/rest/repositories
```

```bash
curl -X PUT -H "Content-Type: text/turtle" --data-binary @output/final_kg_inferred.ttl http://localhost:7200/repositories/spaceliability/statements
```

The repository uses the `empty` ruleset on purpose. All inferences are already in the file, and GraphDB's own `owl:sameAs` reasoning would show every State several times.

## 3. Run the queries

Open http://localhost:7200, choose the repository `spaceliability`, open **SPARQL**, and paste a file from `queries/`. `CQ11_federated.rq` and `CQ13_federated.rq` contact live Wikidata, so they need internet access.

For the picture: **Explore > Visual graph**, then search for `Badr B`.

SPARQL endpoint: `http://localhost:7200/repositories/spaceliability`
