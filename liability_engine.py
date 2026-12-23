"""Rule engine + explanation module for the Space Liability KG (academic prototype, not legal advice)."""
from rdflib import Graph, Namespace, URIRef, RDF, RDFS, OWL

SLNS = "https://syeda-khadija-hassan.github.io/spaceliablity/ontology#"      # keep identical to BASE + '/ontology#' in the notebook
BASE = SLNS.rsplit("/ontology#", 1)[0]
SL = Namespace(SLNS); SCHEMA = Namespace("http://schema.org/")
PFX = f"""PREFIX sl: <{SLNS}>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
"""

RULES = [
 ("R1  sub-properties -> hasLaunchingState (Art. I)",
  "INSERT { ?s sl:hasLaunchingState ?o } WHERE { ?p rdfs:subPropertyOf sl:hasLaunchingState . ?s ?p ?o }"),
 ("R2  LiabilityConventionParty = State and liabilityStatus value Ratified",
  "INSERT { ?s a sl:LiabilityConventionParty } WHERE { ?s a sl:State ; sl:liabilityStatus sl:Ratified }"),
 ("R3  NonPartyState: asserted status other than Ratified (closed over *known* statuses)",
  "INSERT { ?s a sl:NonPartyState } WHERE { ?s a sl:State ; sl:liabilityStatus ?st . FILTER(?st != sl:Ratified) }"),
 ("R4a LaunchingState", "INSERT { ?s a sl:LaunchingState } WHERE { ?o sl:hasLaunchingState ?s }"),
 ("R4b LaunchingOperatorState", "INSERT { ?s a sl:LaunchingOperatorState } WHERE { ?o sl:launchedByState ?s }"),
 ("R4c ProcuringState", "INSERT { ?s a sl:ProcuringState } WHERE { ?o sl:procuredByState ?s }"),
 ("R4d TerritoryState", "INSERT { ?s a sl:TerritoryState } WHERE { ?o sl:launchedFromTerritoryOf ?s }"),
 ("R4e FacilityState", "INSERT { ?s a sl:FacilityState } WHERE { ?o sl:launchedFromFacilityOf ?s }"),
 ("R5  ClaimableLaunchingState = LaunchingState and Party",
  "INSERT { ?s a sl:ClaimableLaunchingState } WHERE { ?s a sl:LaunchingState , sl:LiabilityConventionParty }"),
 ("R6  JointlyLiableObject (>= 2 launching States, Art. V)",
  """INSERT { ?o a sl:JointlyLiableObject } WHERE {
       { SELECT ?o WHERE { ?o sl:hasLaunchingState ?s } GROUP BY ?o HAVING (COUNT(DISTINCT ?s) >= 2) } }"""),
 ("R7  FullyCoveredObject (every launching State is a party)",
  """INSERT { ?o a sl:FullyCoveredObject } WHERE { ?o sl:hasLaunchingState ?x .
       FILTER NOT EXISTS { ?o sl:hasLaunchingState ?s . FILTER NOT EXISTS { ?s a sl:LiabilityConventionParty } } }"""),
 ("R8  LowOrbitObject (apogee <= 2000 km)",
  "INSERT { ?o a sl:LowOrbitObject } WHERE { ?o sl:apogeeKm ?a . FILTER(?a <= 2000) }"),
 ("R9  EarthSideDamage = SurfaceDamage or AircraftDamage",
  "INSERT { ?d a sl:EarthSideDamage } WHERE { ?d a ?c . VALUES ?c { sl:SurfaceDamage sl:AircraftDamage } }"),
 ("R10a Art. II: EarthSideDamage -> Absolute", "INSERT { ?d sl:hasLiabilityType sl:Absolute } WHERE { ?d a sl:EarthSideDamage }"),
 ("R10b Art. III: InSpaceDamage -> FaultBased", "INSERT { ?d sl:hasLiabilityType sl:FaultBased } WHERE { ?d a sl:InSpaceDamage }"),
 ("R11 SWRL rule: potentiallyLiableFor (Art. II + VII(a) + VII(b))",
  """INSERT { ?s sl:potentiallyLiableFor ?d } WHERE {
       ?d a sl:EarthSideDamage ; sl:causedBy ?o ; sl:harmsNationalOf ?v ; sl:victimExcludedUnderArticleVIIb "false"^^xsd:boolean .
       ?o sl:hasLaunchingState ?s . ?s a sl:LiabilityConventionParty . ?v a sl:LiabilityConventionParty . FILTER(?s != ?v) }"""),
 ("R12 conditionallyLiableFor (Art. III: only if fault is proved)",
  """INSERT { ?s sl:conditionallyLiableFor ?d } WHERE {
       ?d a sl:InSpaceDamage ; sl:causedBy ?o ; sl:harmsNationalOf ?v ; sl:victimExcludedUnderArticleVIIb "false"^^xsd:boolean .
       ?o sl:hasLaunchingState ?s . ?s a sl:LiabilityConventionParty . ?v a sl:LiabilityConventionParty . FILTER(?s != ?v) }"""),
]

def materialize(g, verbose=False, rules=RULES):
    """Return a NEW graph = g + all inferred triples (rules applied once, in order; they are stratified so one pass suffices)."""
    out = Graph()
    for p, n in g.namespaces(): out.bind(p, n)
    for t in g: out.add(t)
    for name, q in rules:
        before = len(out); out.update(PFX + q)
        if verbose: print(f"{name:75s} +{len(out) - before}")
    return out

GROUNDS = {"launchedByState": "launched the object (Art. I(a)(i))", "procuredByState": "procured the launch (Art. I(a)(ii))",
           "launchedFromTerritoryOf": "launch from its territory (Art. I(b)(i))", "launchedFromFacilityOf": "launch from its facility (Art. I(b)(ii))"}

def _local(u): return str(u).split("#")[-1].split("/")[-1]

def status_of(g, state):
    v = g.value(state, SL.liabilityStatus)
    return _local(v) if v is not None else None

def iso_of(g, state):
    v = g.value(state, SCHEMA.identifier)
    return str(v) if v is not None else _local(state)

def id_of(node):
    """Last part of a URI, e.g. the sat_id of a satellite."""
    return _local(node)

def label_of(g, node):
    v = g.value(node, RDFS.label)
    return str(v) if v is not None else _local(node)

def launching_states(g, sat_id):
    """{iso: [ground labels]} for one satellite (sat_id = last part of its URI: the COSPAR ID, or COSPAR_JCAT when GCAT gives two objects one COSPAR ID), from the asserted sub-property facts (works on raw or materialised graph)."""
    sat = URIRef(f"{BASE}/id/satellite/{sat_id}"); res = {}
    for prop, text in GROUNDS.items():
        for st in g.objects(sat, SL[prop]): res.setdefault(iso_of(g, st), []).append(text)
    return res

def assess(g, sat_id, harm, victim_iso, participant=False):
    """Explainable liability assessment. harm in {'surface','aircraft','space'}. Returns (summary, rows)."""
    harm = harm.lower(); absolute = harm in ("surface", "aircraft")
    ltype, art = ("Absolute", "Art. II") if absolute else ("FaultBased", "Art. III")
    victim = URIRef(f"{BASE}/id/state/{victim_iso}"); vstat = status_of(g, victim)
    states = launching_states(g, sat_id); rows = []
    for iso, grounds in sorted(states.items()):
        st = URIRef(f"{BASE}/id/state/{iso}"); sstat = status_of(g, st)
        if participant:
            res, why = "excluded", "Art. VII(b): victim took part in the operation / was invited to the launch or recovery area"
        elif iso == victim_iso:
            res, why = "excluded", "Art. VII(a): victim is a national of this launching State"
        elif sstat is None:
            res, why = "unknown", "treaty status of this State not verified (open world: nothing inferred)"
        elif sstat != "Ratified":
            res, why = "not covered", f"State is not a Liability Convention party (status {sstat})"
        elif vstat != "Ratified":
            res, why = "not covered", f"victim State {victim_iso} is not a verified party (status {vstat})"
        else:
            res = "liable" if absolute else "liable only if fault is proved"
            why = f"launching State + party; {art} -> {ltype}"
        rows.append({"state": iso, "grounds": "; ".join(grounds), "status": sstat, "result": res, "reason": why})
    liable = [r["state"] for r in rows if r["result"].startswith("liable")]
    summary = {"satellite": sat_id, "liability_type": ltype, "article": art, "launching_states": sorted(states),
               "potentially_liable": liable,
               "joint_and_several": len(liable) > 1 and "Art. V: launching States are jointly and severally liable" or None,
               "disclaimer": "Potential liability under the 1972 Convention only; academic prototype, not legal advice."}
    return summary, rows