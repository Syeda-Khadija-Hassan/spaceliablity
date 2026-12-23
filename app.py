import html, json, os, random, re, requests
from pathlib import Path
import altair as alt, streamlit as st, pandas as pd
from rdflib import Graph, RDF, RDFS, Namespace
import liability_engine as LE

st.set_page_config(page_title="Space Liability Explorer", page_icon="🛰️", layout="wide")
SL, GEO = LE.SL, Namespace("http://www.w3.org/2003/01/geo/wgs84_pos#")
ENDPOINT = os.environ.get("GRAPHDB_URL", "http://localhost:7200") + "/repositories/spaceliability"
LIABLE, FAULT, VICTIM, OUT, BLUE = "#e5484d", "#b98a00", "#8b6cf0", "#7d879b", "#3a86f0"      # result colours; always shown together with a text label

# ISO code -> (numeric id in the world map, label position lon, lat)
MAP = {"PK": ("586", 69, 30), "IN": ("356", 79, 22), "BD": ("050", 90, 24), "NP": ("524", 84, 28), "LK": ("144", 81, 7), "BT": ("064", 90.5, 27.5),
       "CN": ("156", 104, 35), "RU": ("643", 95, 62), "KZ": ("398", 71, 50.5), "US": ("840", -98, 39), "FR": ("250", 2.5, 46.5), "JP": ("392", 138, 36),
       "NZ": ("554", 172, -42), "UA": ("804", 31, 49), "IT": ("380", 12.5, 42.5), "KR": ("410", 128, 36.5), "KP": ("408", 127, 40), "IR": ("364", 53, 32), "IL": ("376", 35, 31.5)}
DAMAGE = {"surface": "🏠 On the ground", "aircraft": "✈️ Aircraft in flight", "space": "🛰️ Another satellite"}
KINDS = {"CommunicationSatellite": "Communication", "EarthObservationSatellite": "Earth observation", "NavigationSatellite": "Navigation", "TechnologySatellite": "Technology", "LunarSpacecraft": "Lunar"}


# ---------- data ----------
@st.cache_resource(show_spinner="Loading the knowledge graph…")
def load():
    """Read the graph from the GraphDB endpoint; fall back to the exported file if GraphDB is not running or empty."""
    try:
        r = requests.get(ENDPOINT + "/statements", headers={"Accept": "application/n-triples"}, timeout=15); r.raise_for_status()
        g = Graph().parse(data=r.content, format="nt")
        if (None, RDF.type, SL.Satellite) in g: return g, True
    except requests.exceptions.RequestException:
        pass
    return Graph().parse(Path(__file__).parent / "output/final_kg_inferred.ttl", format="turtle"), False

@st.cache_data
def tables():
    """Satellites (one row each) and States, read from the graph."""
    val = lambda s, p: g.value(s, p) if s is not None else None
    num = lambda v: None if v is None else float(v)
    names = {LE.iso_of(g, s): LE.label_of(g, s) for s in g.subjects(RDF.type, SL.State)}
    rows = []
    for s in g.subjects(RDF.type, SL.Satellite):          # keyed by URI, not COSPAR ID: two objects can share one COSPAR ID
        launch, org = val(s, SL.launchedOn), val(s, SL.ownedBy)
        site, rocket = val(launch, SL.fromSite), val(launch, SL.usesVehicle)
        rows.append({"id": LE.id_of(s), "name": str(val(s, SL.objectName)), "cospar": str(val(s, SL.cosparID)), "date": str(val(s, SL.launchDate) or "")[:10],
                     "owner": LE.iso_of(g, val(s, SL.procuredByState)), "operator": LE.label_of(g, org), "rocket": LE.label_of(g, rocket),
                     "launcher": LE.iso_of(g, val(s, SL.launchedByState)), "site": LE.label_of(g, site), "lat": num(val(site, GEO.lat)), "lon": num(val(site, GEO.long)),
                     "inc": num(val(s, SL.inclinationDeg)) or 0, "apogee": num(val(s, SL.apogeeKm)) or 500,
                     "kinds": [v for k, v in KINDS.items() if (s, RDF.type, SL[k]) in g], "states": len(LE.launching_states(g, LE.id_of(s)))})
    df = pd.DataFrame(rows).sort_values("name", key=lambda c: c.str.lower()).reset_index(drop=True)
    df["year"] = pd.to_numeric(df["date"].str[:4], errors="coerce")
    return df, names

g, LIVE = load()
SATS, NAMES = tables()
BY_ID = SATS.set_index("id")
OWNERS = [o for o in SATS["owner"].value_counts().index]
name = lambda iso: NAMES.get(iso, iso)
listing = lambda isos: (lambda n: n[0] if len(n) == 1 else ", ".join(n[:-1]) + " and " + n[-1])([name(i) for i in isos])
sat_label = lambda i: f"{BY_ID.name[i]}  ({BY_ID.cospar[i]})"


# ---------- building blocks ----------
STYLE = """<style>
.stMainBlockContainer{padding-top:4.5rem}h1{font-size:2.2rem!important;text-wrap:balance}
.verdict{font-size:1.9rem;line-height:1.2;font-weight:700;margin:.2rem 0 .3rem;text-wrap:balance}
.sub{color:#b4c1d6;margin:0 0 .9rem;max-width:70ch}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px;margin-bottom:.6rem}
.card{background:#13203a;border:1px solid #263a5e;border-radius:8px;padding:14px 16px}
.card h4{margin:0 0 2px;padding:0;font-size:1.15rem}.card p{margin:.45rem 0 0;font-size:.93rem;color:#c3cee0}
.res{display:flex;gap:8px;align-items:center;font-weight:600;font-size:.95rem}.res i{width:12px;height:12px;border-radius:3px;flex:none}
.legend{display:flex;flex-wrap:wrap;gap:4px 18px;justify-content:center;font-size:.9rem;color:#c3cee0}.legend i{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:7px}.legend .dot{border-radius:50%}
.facts{display:grid;grid-template-columns:auto 1fr;gap:4px 14px;font-size:.93rem;margin:.2rem 0 .6rem!important;padding:0}.facts b{color:#9fb0c9;font-weight:400}
</style>"""
esc = lambda s: html.escape(str(s))

def globe(countries, markers=(), arcs=(), orbit=None, center=(75, 25), height=520):
    data = {"countries": countries, "markers": list(markers), "arcs": list(arcs), "orbit": orbit, "center": center}
    js = (Path(__file__).parent / "assets/globe.js").read_text(encoding="utf-8")
    st.components.v1.html(f"""<style>body{{margin:0;background:#0a1222;overflow:hidden}}canvas{{width:100%;height:{height}px;display:block;cursor:grab;touch-action:none}}canvas:active{{cursor:grabbing}}
#t{{position:absolute;max-width:210px;pointer-events:none;background:#13203a;color:#e8edf6;border:1px solid #35507f;border-radius:6px;padding:6px 9px;font:13px/1.4 'Source Sans','Segoe UI',sans-serif}}</style>
<canvas id="c" role="img" aria-label="Globe with the launch site and the launching States"></canvas><div id="t" hidden></div>
<script>{js}</script><script>drawGlobe(document.getElementById("c"),document.getElementById("t"),{json.dumps(data).replace("</", "<\\/")})</script>""", height=height)

def facts(sat):
    r = BY_ID.loc[sat]
    items = {"Owner": f"{r.operator}, {name(r.owner)}", "Launched": f"{r.date or 'date unknown'} on {r.rocket}", "From": r.site, "Type": ", ".join(r.kinds) or "Not classified"}
    st.html("<div class='facts'>" + "".join(f"<b>{k}</b><span>{esc(v)}</span>" for k, v in items.items()) + "</div>")

def result_style(res):
    return {"liable": (LIABLE, "Could be liable"), "liable only if fault is proved": (FAULT, "Liable if fault is proved"), "excluded": (OUT, "Excluded"),
            "not covered": (OUT, "Not covered")}.get(res, (OUT, "Unknown"))

def explain(row, victim):
    """Plain-language version of the engine's reason."""
    if row["result"].startswith("liable"): return "It is a launching State and a party to the Convention (Articles I and " + ("II" if row["result"] == "liable" else "III") + ")."
    if "VII(b)" in row["reason"]: return "The victim took part in the operation or was invited to the launch area, so the Convention does not apply (Article VII(b))."
    if "VII(a)" in row["reason"]: return "The victim is its own national. The Convention does not cover that (Article VII(a))."
    if row["status"] not in (None, "Ratified"): return f"{name(row['state'])} is not a party to the Convention" + (" (signed but not ratified)." if row["status"] == "SignedOnly" else ".")
    if "victim State" in row["reason"]: return f"{name(victim)} is not a party, so it has no claim under the Convention in this model."
    return row["reason"]

def draw_case(sat, rows, victim, reveal=True):
    """Globe for one case. reveal=False hides the answer (used by the quiz)."""
    r = BY_ID.loc[sat]; countries, arcs, site = {}, [], [r.lon, r.lat]
    if victim in MAP: countries[MAP[victim][0]] = {"color": VICTIM, "name": name(victim), "at": MAP[victim][1:], "tip": f"{name(victim)}: the victim's country"}
    for row in rows if reveal else []:
        if row["state"] not in MAP: continue
        num, lon, lat = MAP[row["state"]]; color, label = result_style(row["result"])
        both = " (also the victim's country)" if row["state"] == victim else ""
        countries[num] = {"color": color if not both else VICTIM, "name": name(row["state"]), "at": [lon, lat], "tip": f"{name(row['state'])}{both}: {label.lower()}"}
        arcs.append({"from": site, "to": [lon, lat], "color": color if color != OUT else "#ffffff"})
    globe(countries, [{"at": site, "r": 6, "color": "#ffffff", "tip": f"Launch site: {r.site}"}], arcs,
          {"inc": r.inc, "h": .14 + min(.3, r.apogee / 36000 * .3), "lon": r.lon, "lat": r.lat}, [r.lon * .6 + 75 * .4 if 0 < r.lon < 140 else r.lon, r.lat])

    seen = dict.fromkeys(result_style(x["result"]) for x in rows if x["state"] != victim) if reveal else {}
    keys = [("#ffffff", "Launch site", "dot"), (VICTIM, "Victim's country", "")] + [(c, t, "") for c, t in seen]
    st.html("<div class='legend'>" + "".join(f"<span><i class='{k}' style='background:{c}'></i>{t}</span>" for c, t, k in keys) + "</div>")


# ---------- page 1: investigate ----------
def surprise():
    s = SATS[SATS.states > 1].sample(1).iloc[0]
    st.session_state.update(owner=None, sat=s.id, harm=random.choice(list(DAMAGE)), victim=random.choice(["IN", "PK", "LK", "CN", "US", "BD"]), participant=False)

def investigate():
    ss = st.session_state
    for k, v in {"owner": None, "sat": "2001-056C", "harm": "surface", "victim": "IN", "participant": False}.items(): ss[k] = ss.get(k, v)
    st.title("Something fell from space. Who answers for it?")
    left, right = st.columns([5, 6], gap="large")
    with left:
        st.pills("Satellites of", OWNERS, format_func=name, key="owner")
        pool = list(SATS.id if ss.owner is None else SATS[SATS.owner == ss.owner].id)
        if ss.sat not in pool: ss.sat = pool[0]
        st.selectbox("Satellite", pool, format_func=sat_label, key="sat", help="Type to search")
        facts(ss.sat)
        st.segmented_control("What did it hit?", list(DAMAGE), format_func=DAMAGE.get, key="harm", required=True)
        st.selectbox("The victim is from", sorted(NAMES, key=name), format_func=name, key="victim")
        st.checkbox("The victim took part in the operation or was invited to the launch area", key="participant")
        st.button("Surprise me", icon=":material/casino:", on_click=surprise)
    summary, rows = LE.assess(g, ss.sat, ss.harm, ss.victim, ss.participant)
    with right:
        draw_case(ss.sat, rows, ss.victim)
    liable = summary["potentially_liable"]; space = ss.harm == "space"
    if liable:
        head = f"{listing(liable)} could be liable" + (" if fault is proved" if space else "")
        sub = "In space, the victim must prove that the State was at fault (Article III)." if space else "Liability is absolute: nobody has to prove fault (Article II)."
        if summary["joint_and_several"]: sub += " The victim can claim the full amount from any of these States (Article V)."
    else:
        head, sub = "No State could be held liable under the Convention", "The cards show why each launching State drops out. Other law may still apply."
    cards = "".join(f"<div class='card'><h4>{esc(name(r['state']))}</h4><div class='res'><i style='background:{result_style(r['result'])[0]}'></i>{result_style(r['result'])[1]}</div>"
                    f"<p>Its link to the launch: {esc(r['grounds'])}.</p><p>{esc(explain(r, ss.victim))}</p></div>" for r in rows)
    st.html(f"<div class='verdict'>{esc(head)}</div><p class='sub'>{esc(sub)}</p><div class='cards'>{cards}</div>")
    report = "\n".join([f"# Case: {sat_label(ss.sat)}", "", f"- Damage: {DAMAGE[ss.harm].split(' ', 1)[1]}", f"- Victim from: {name(ss.victim)}", f"- Took part or was invited: {'yes' if ss.participant else 'no'}", "",
                        f"**{head}.** {sub}", ""] + [f"- **{name(r['state'])}**: {result_style(r['result'])[1]}. Link: {r['grounds']}. {explain(r, ss.victim)}" for r in rows] + ["", f"_{summary['disclaimer']}_"])
    st.download_button("Download case report", report, f"case_{ss.sat}.md", icon=":material/download:")


# ---------- page 2: quiz ----------
ROUNDS = 5
def new_case():
    ss = st.session_state
    pool = SATS[(SATS.states > 1) & ~SATS.id.isin(ss.quiz["seen"])]
    for _ in range(50):
        s = pool.sample(1).iloc[0]; harm = random.choice(["surface", "surface", "aircraft", "space"]); part = random.random() < .12
        launching = sorted(LE.launching_states(g, s.id))
        victim = random.choice(launching) if random.random() < .35 else random.choice(["IN", "PK", "LK", "CN", "US", "NP", "BD", "FR"])
        summary, rows = LE.assess(g, s.id, harm, victim, part)
        if summary["potentially_liable"] or random.random() < .3: break      # keep "no State" cases rare
    decoys = random.sample([i for i in ["RU", "KZ", "US", "FR", "CN", "IN", "PK", "JP"] if i not in launching], 2)
    ss.quiz["seen"].append(s.id)
    ss.quiz["case"] = {"sat": s.id, "harm": harm, "victim": victim, "part": part, "answer": summary["potentially_liable"], "rows": rows, "options": sorted(launching + decoys, key=name), "done": False}
    ss.quiz["n"] += 1

def start_quiz():
    st.session_state.quiz = {"n": 0, "score": 0, "seen": []}; new_case()

def check():
    ss = st.session_state; q = ss.quiz; c = q["case"]
    picked = set(ss.get(f"pick{q['n']}") or []); c.update(done=True, picked=sorted(picked, key=name), right=picked == set(c["answer"])); q["score"] += c["right"]

def quiz():
    ss = st.session_state
    st.title("You be the judge")
    if "quiz" not in ss:
        st.write(f"{ROUNDS} cases from the real satellite catalogue. Decide which States could be liable, then see how the knowledge graph rules.")
        with st.expander("The rules in 30 seconds", expanded=True):
            st.markdown("""- **Launching States** are those that launched the object, procured the launch, or provided the territory or the facility.
- **On the ground or in the air:** liability is absolute. **In space:** only if fault is proved.
- A State is **not** liable to its own nationals, or to people who took part or were invited to the launch.
- Both the launching State and the victim's State must be **parties** to the Convention. Nepal, Bangladesh and Bhutan are not.""")
        st.button("Start", type="primary", on_click=start_quiz); return
    q = ss.quiz; c = q["case"]; r = BY_ID.loc[c["sat"]]
    st.progress(q["n"] / ROUNDS, text=f"Case {q['n']} of {ROUNDS}   |   Score {q['score']}")
    left, right = st.columns([5, 6], gap="large")
    with left:
        hit = {"surface": "Debris destroys a house belonging to", "aircraft": "Debris hits an aircraft carrying", "space": "It collides with a satellite belonging to"}[c["harm"]]
        st.subheader(f"{r['name']} is out of control")
        st.write(f"{hit} **a victim from {name(c['victim'])}**." + (" The victim had been **invited to the launch area**." if c["part"] else ""))
        facts(c["sat"])
        st.pills("Which States could be liable" + (" if fault is proved?" if c["harm"] == "space" else "?"), c["options"], selection_mode="multi", format_func=name, key=f"pick{q['n']}", disabled=c["done"],
                 help="Choose nothing if you think no State could be liable.")
        if not c["done"]:
            st.button("Give my verdict" if ss.get(f"pick{q['n']}") else "No State is liable", type="primary", on_click=check)
        else:
            truth = f"{listing(c['answer'])} could be liable." if c["answer"] else "No State could be liable."
            (st.success if c["right"] else st.error)(("Correct. " if c["right"] else "Not quite. ") + truth, icon=":material/check_circle:" if c["right"] else ":material/cancel:")
            for row in c["rows"]: st.markdown(f"**{name(row['state'])}**, {result_style(row['result'])[1].lower()}. Link: {row['grounds']}. {explain(row, c['victim'])}")
            wrong = [i for i in c["picked"] if i not in [x["state"] for x in c["rows"]]]
            if wrong: st.markdown(f"**{listing(wrong)}** had no part in this launch.")
            if q["n"] < ROUNDS: st.button("Next case", type="primary", on_click=new_case)
            else:
                st.subheader(f"Final score: {q['score']} of {ROUNDS}")
                st.write("Perfect. You could sit on the Claims Commission." if q["score"] == ROUNDS else "Good judgement." if q["score"] >= 3 else "Tricky, isn't it? Try another five.")
                if q["score"] == ROUNDS and not q.get("party"): st.balloons(); q["party"] = True
                st.button("Play again", type="primary", on_click=start_quiz)
    with right: draw_case(c["sat"], c["rows"], c["victim"], reveal=c["done"])


# ---------- page 3: explore ----------
def explore():
    st.title("Explore the satellites")
    a, b, c = st.columns([5, 5, 4])
    owners = a.multiselect("Owner country", OWNERS, format_func=name, placeholder="All countries")
    kinds = b.multiselect("Type", list(KINDS.values()), placeholder="All types")
    lo, hi = int(SATS.year.min()), int(SATS.year.max()); years = c.slider("Launch year", lo, hi, (lo, hi))
    d = SATS[SATS.year.between(*years)]
    if owners: d = d[d.owner.isin(owners)]
    if kinds: d = d[d.kinds.map(lambda k: bool(set(k) & set(kinds)))]
    if d.empty: st.info("No satellite matches these filters. Remove one to see more."); return
    left, right = st.columns([6, 5], gap="large")
    with left:
        s = d.groupby(["site", "lat", "lon"]).size().reset_index(name="n").sort_values("n", ascending=False)
        globe({}, [{"at": [r.lon, r.lat], "r": 4 + 2.2 * r.n ** .5, "color": BLUE, "alpha": .9, "tip": f"{r.site}: {r.n} satellite{'s' if r.n > 1 else ''}"} for r in s.itertuples()], center=(80, 25), height=560)
        st.html("<div class='legend'><span><i class='dot' style='background:#3a86f0'></i>Launch site, larger means more satellites</span></div>")
    with right:
        cnt = d.assign(state=d.launcher.map(name)).groupby("state").size().reset_index(name="satellites")
        st.markdown("**Which State launched them**")
        base = alt.Chart(cnt).encode(y=alt.Y("state:N", sort="-x", title=None), x=alt.X("satellites:Q", title=None, axis=None), tooltip=[alt.Tooltip("state:N", title="State"), alt.Tooltip("satellites:Q", title="Satellites")])
        st.altair_chart((base.mark_bar(color=BLUE, cornerRadiusEnd=4, height=16) + base.mark_text(align="left", dx=5, color="#e8edf6").encode(text="satellites:Q")).properties(height=30 * len(cnt) + 10))
        st.markdown("**Satellites per launch year**")
        yr = d.groupby("year").size().reset_index(name="satellites")
        st.altair_chart(alt.Chart(yr).mark_bar(color=BLUE, cornerRadiusEnd=3, width=7).encode(
            x=alt.X("year:Q", title=None, axis=alt.Axis(format="d", grid=False, tickMinStep=1), scale=alt.Scale(domain=[years[0] - 1, years[1] + 1])), y=alt.Y("satellites:Q", title=None, axis=alt.Axis(tickMinStep=1, tickCount=4)),
            tooltip=[alt.Tooltip("year:Q", title="Year", format="d"), alt.Tooltip("satellites:Q", title="Satellites")]).properties(height=210))
    st.markdown("**The list**")
    st.dataframe(pd.DataFrame({"Name": d.name, "COSPAR ID": d.cospar, "Launched": d.date, "Owner": d.owner.map(name), "Operator": d.operator, "Rocket": d.rocket, "Launching State": d.launcher.map(name), "Site": d.site, "Type": d.kinds.map(", ".join)}), hide_index=True, width="stretch")


# ---------- page 4: ask the graph ----------
@st.cache_data(show_spinner="Asking the graph…")
def ask(q, live):
    if live:
        r = requests.post(ENDPOINT, data={"query": q}, headers={"Accept": "application/sparql-results+json"}, timeout=90)
        if not r.ok: raise RuntimeError(r.text[:300])
        d = r.json(); cols = d["head"]["vars"]; rows = [[b.get(v, {}).get("value") for v in cols] for b in d["results"]["bindings"]]
    else:
        res = g.query(q); cols = [str(v) for v in res.vars]; rows = [[None if x is None else str(x) for x in row] for row in res]
    return pd.DataFrame([[re.split(r"[#/]", x)[-1] if str(x).startswith("http") else x for x in row] for row in rows], columns=cols)

def questions():
    st.title("Ask the graph")
    files = sorted((Path(__file__).parent / "graphdb/queries").glob("*.rq"), key=lambda p: (int(re.search(r"\d+", p.stem)[0]), p.stem))
    Q = {}
    for p in files:
        first, body = p.read_text(encoding="utf-8").split("\n", 1); Q[p.stem] = (lambda t: t[0].upper() + t[1:])(first.split(":", 1)[1].strip().removeprefix("federated: ")), body
    pick = st.selectbox("Competency question", list(Q), format_func=lambda k: f"{k.split('_')[0]}: {Q[k][0]}" + (" (live Wikidata)" if "_federated" in k else ""))
    with st.expander("See or change the SPARQL"): body = st.text_area("Query", Q[pick][1], height=320, key=f"q_{pick}")
    if "SERVICE" in body.upper() and not LIVE:
        st.info("This question also asks Wikidata, which needs GraphDB. Start it as described in graphdb/README.md, then reload the app."); return
    try: df = ask(body, LIVE)
    except Exception as e: st.error(f"The query did not run. {str(e)[:300]}"); return
    st.markdown(f"**{len(df)} result{'' if len(df) == 1 else 's'}**")
    if len(df): st.dataframe(df, hide_index=True, width="stretch")
    else: st.write("Nothing matches. For CQ4b that is good news: every launching State has a known treaty status." if pick == "CQ4b" else "Nothing matches.")


st.html(STYLE)
page = st.navigation([st.Page(investigate, title="Investigate", icon=":material/search:", default=True), st.Page(quiz, title="You be the judge", icon=":material/gavel:"),
                      st.Page(explore, title="Explore", icon=":material/public:"), st.Page(questions, title="Ask the graph", icon=":material/hub:")], position="top")
for k in ("owner", "sat", "harm", "victim", "participant"):          # Streamlit drops widget values of pages that are not shown; keep them
    if k in st.session_state: st.session_state[k] = st.session_state[k]
page.run()
st.divider()
st.caption(f"Academic prototype about the 1972 Liability Convention. It shows potential liability only and is not legal advice. Data: GCAT, UNOOSA; borders: Natural Earth, simplified. "
           f"Source: {'GraphDB endpoint ' + ENDPOINT if LIVE else 'exported file (GraphDB is not running)'}.")
