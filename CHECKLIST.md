# Project checklist

Compared with the AI311 project brief (Fall 2026).

## Done

- [x] App: Vikram, Pragyan, EOS-02 and AzaadiSAT now show their launching States (all 189 satellites do)
- [x] App reads from the GraphDB endpoint, with the exported file as fallback
- [x] App front end: interactive globe, quiz, explore page and SPARQL page
- [x] CQ9: UN registration documents added from GCAT `psatcat.tsv` (159 registered, 30 without a document)
- [x] Satellite types and organisation types filled in from GCAT
- [x] CQ11: rocket names harmonised before comparing with Wikidata (139 of 139 agree; 35 before)
- [x] SWRL: rule saved in `output/hand10_swrl.owl`; Pellet result now stable and equal to the Python rules
- [x] GraphDB: repository, data load and SPARQL endpoint tested; 13 questions give the same answers as Python
- [x] Federated SPARQL queries (CQ11, CQ13) run from GraphDB against live Wikidata
- [x] Conceptual model diagram and readable class hierarchy
- [x] HermiT: full 189-satellite graph is consistent
- [x] `requirements.txt`, README files, `data/` folder
- [x] Report draft: `docs/Space_Liability_KG_Report.docx`

## Your friend (Protege)

- [ ] Ontology visualisation screenshot (OWLViz or VOWL)
- [ ] Graph loaded in Protege, with screenshot
- [ ] Reasoner run and classification screenshots
- [ ] Paste them into section 6 of the report

## You

- [ ] Start GraphDB on your own computer and rehearse (`graphdb/README.md`)
- [ ] Fill in the yellow parts of the report: names, registration numbers, evidence, reflection
- [ ] Read the assumptions in report section 8, they are likely viva questions
- [ ] Prepare slides and rehearse the demo
- [ ] Submit on Teams and in hard copy
