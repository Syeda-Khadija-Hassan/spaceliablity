import streamlit as st, pandas as pd
from rdflib import Graph, RDF, RDFS
import liability_engine as LE

st.set_page_config(page_title="Space Liability KG", layout="wide")
st.title("🛰️ Space Liability Explorer – 1972 Liability Convention")
st.caption("Academic prototype. Reports POTENTIAL liability only – not legal advice.")

@st.cache_resource
def load():
    g = Graph(); g.parse("output/final_kg_inferred.ttl", format="turtle"); return g
g = load()

sats = {}
for s in g.subjects(RDF.type, LE.SL.Satellite):
    cos = g.value(s, LE.SL.cosparID); nm = g.value(s, LE.SL.objectName)
    if cos: sats[f"{nm}  ({cos})"] = str(cos)
states = {}
for s in g.subjects(RDF.type, LE.SL.State):
    states[LE.label_of(g, s)] = LE.iso_of(g, s)

c1, c2, c3 = st.columns(3)
sat_label = c1.selectbox("Satellite", sorted(sats))
harm_label = c2.selectbox("Type of damage", ["Earth surface", "Aircraft in flight", "In space (another space object)"])
victim_label = c3.selectbox("Country of the victim", sorted(states))
participant = st.checkbox("Victim took part in the operation / was invited to the launch area (Art. VII(b))")
harm = {"Earth surface": "surface", "Aircraft in flight": "aircraft"}.get(harm_label, "space")

summary, rows = LE.assess(g, sats[sat_label], harm, states[victim_label], participant)
st.subheader(f"{summary['liability_type']} liability  ·  {summary['article']}")
st.write("**Potentially liable:**", ", ".join(summary["potentially_liable"]) or "none inferred")
if summary["joint_and_several"]: st.info(summary["joint_and_several"])
st.dataframe(pd.DataFrame(rows), use_container_width=True)
st.caption(summary["disclaimer"])
