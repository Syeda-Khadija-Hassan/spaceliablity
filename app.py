import html, os, random, re, requests
from pathlib import Path
import altair as alt, streamlit as st, pandas as pd
from rdflib import Graph, RDF, RDFS, Namespace
import liability_engine as LE

st.set_page_config(page_title="Space Liability Explorer", page_icon="🛰️", layout="wide")
SL, GEO = LE.SL, Namespace("http://www.w3.org/2003/01/geo/wgs84_pos#")
ENDPOINT = os.environ.get("GRAPHDB_URL", "http://localhost:7200") + "/repositories/spaceliability"
LIABLE, FAULT, VICTIM, OUT, LIME, PINK = "#e5484d", "#e0a800", "#8b6cf0", "#9aa6bd", "#8ee000", "#ff5fa2"      # result colours; always shown together with a text label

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
.legend{display:flex;flex-wrap:wrap;gap:4px 18px;justify-content:center;font-size:.9rem;color:#c3cee0}.legend i{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:7px}.legend .dot{border-radius:50%}
.facts{display:grid;grid-template-columns:auto 1fr;gap:4px 14px;font-size:.93rem;margin:.2rem 0 .6rem!important;padding:0}.facts b{color:#9fb0c9;font-weight:400}
</style>"""
esc = lambda s: html.escape(str(s))

ASSET = lambda f: (Path(__file__).parent / "assets" / f).read_text(encoding="utf-8")
def globe_data(countries, markers=(), arcs=(), orbit=None, center=(75, 25)):
    return {"countries": countries, "markers": list(markers), "arcs": list(arcs), "orbit": orbit, "center": center}

CARDS = {k: st.components.v2.component(f"sl_{k.lower()}", css=ASSET("cards.css"), js=ASSET("globe.js") + ASSET("cards.js") + f"\nexport default mount{k};\n") for k in ("Globe", "Verdict", "Quiz", "Ask", "Code")}
def globe(data, height=520):
    CARDS["Globe"](data={"globe": data, "height": height}, key="globe")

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

LINKS = {"launched the object": ["🚀", "Launched it"], "procured the launch": ["📝", "Ordered it"], "launch from its territory": ["📍", "Its land"], "launch from its facility": ["🏗️", "Its launch pad"]}
country = lambda iso: {"iso": iso, "name": name(iso), "id": MAP.get(iso, ("",))[0]}

def verdict_card(iso, row, victim):
    """One answer card: colour, icon, a few words, and the full reason for whoever taps it."""
    if row is None: return {**country(iso), "liable": False, "color": "#33486e", "icon": "👋", "short": "Not involved", "why": f"{name(iso)} had no part in this launch."}
    ok = row["result"].startswith("liable"); why = row["reason"]
    short, icon = (("Could be liable", "⚖️") if row["result"] == "liable" else ("Liable if at fault", "⚖️")) if ok else ("Victim was invited", "🎟️") if "VII(b)" in why else ("Its own citizen", "🪪") if "VII(a)" in why \
        else ("Not in the treaty", "✍️") if row["status"] not in (None, "Ratified") else ("Victim's State is not in the treaty", "✍️") if "victim State" in why else ("Unknown", "❓")
    return {**country(iso), "liable": ok, "color": result_style(row["result"])[0], "icon": icon, "short": short, "why": f"Link to the launch: {row['grounds']}. {explain(row, victim)}"}

def case_globe(sat, rows, victim, reveal=True):
    """Globe for one case and the colours that need a key. reveal=False hides the answer (used by the quiz)."""
    r = BY_ID.loc[sat]; countries, arcs, site = {}, [], [r.lon, r.lat]
    if victim in MAP: countries[MAP[victim][0]] = {"color": VICTIM, "name": name(victim), "at": MAP[victim][1:], "tip": f"{name(victim)}: the victim's country"}
    for row in rows if reveal else []:
        if row["state"] not in MAP: continue
        num, lon, lat = MAP[row["state"]]; color, label = result_style(row["result"])
        both = " (also the victim's country)" if row["state"] == victim else ""
        countries[num] = {"color": color if not both else VICTIM, "name": name(row["state"]), "at": [lon, lat], "tip": f"{name(row['state'])}{both}: {label.lower()}"}
        arcs.append({"from": site, "to": [lon, lat], "color": color if color != OUT else "#ffffff"})
    data = globe_data(countries, [{"at": site, "r": 6, "color": "#ffffff", "tip": f"Launch site: {r.site}"}], arcs,
          {"inc": r.inc, "h": .14 + min(.3, r.apogee / 36000 * .3), "lon": r.lon, "lat": r.lat}, [r.lon * .6 + 75 * .4 if 0 < r.lon < 140 else r.lon, r.lat])
    seen = dict.fromkeys(result_style(x["result"]) for x in rows if x["state"] != victim) if reveal else {}
    return data, [list(x) for x in seen]

def draw_case(sat, rows, victim):
    data, seen = case_globe(sat, rows, victim); globe(data)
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
    tags = [["⚖️", "Fault must be proved" if space else "No fault needed"]] if liable else []
    if liable and summary["joint_and_several"]: tags.append(["💰", "Claim the full amount from any one of them"])
    CARDS["Verdict"](data={"head": head, "tags": tags, "note": "" if liable else sub, "cards": [{**verdict_card(r["state"], r, ss.victim), "links": [v for k, v in LINKS.items() if k in r["grounds"]]} for r in rows]}, key="verdict")
    report = "\n".join([f"# Case: {sat_label(ss.sat)}", "", f"- Damage: {DAMAGE[ss.harm].split(' ', 1)[1]}", f"- Victim from: {name(ss.victim)}", f"- Took part or was invited: {'yes' if ss.participant else 'no'}", "",
                        f"**{head}.** {sub}", ""] + [f"- **{name(r['state'])}**: {result_style(r['result'])[1]}. Link: {r['grounds']}. {explain(r, ss.victim)}" for r in rows] + ["", f"_{summary['disclaimer']}_"])
    st.download_button("Download case report", report, f"case_{ss.sat}.md", icon=":material/download:")


# ---------- page 2: quiz ----------
HARM = {"surface": {"icon": "🏠", "title": "A house", "where": "hit on the ground"}, "aircraft": {"icon": "✈️", "title": "An aircraft", "where": "hit in flight"}, "space": {"icon": "🛰️", "title": "A satellite", "where": "hit in space"}}

def new_deck(n=5):
    """Pick n satellites and let the engine judge each case. The page only shows the result."""
    cases = []
    for _, s in SATS[SATS.states > 1].sample(n).iterrows():
        launching = sorted(LE.launching_states(g, s.id))
        for _ in range(50):
            harm = random.choice(["surface", "surface", "aircraft", "space"]); part = random.random() < .12
            victim = random.choice(launching) if random.random() < .35 else random.choice(["IN", "PK", "LK", "CN", "US", "NP", "BD", "FR"])
            summary, rows = LE.assess(g, s.id, harm, victim, part)
            if summary["potentially_liable"] or random.random() < .3: break      # keep "nobody" cases rare
        decoys = random.sample([i for i in ["RU", "KZ", "US", "FR", "CN", "IN", "PK", "JP"] if i not in launching], 2); by = {r["state"]: r for r in rows}
        after, key = case_globe(s.id, rows, victim)
        cases.append({"name": s["name"], "owner": country(s.owner), "rocket": s.rocket, "place": s.site.split(",")[-1].strip(), "year": s.date[:4] or "year unknown", "harm": HARM[harm], "space": harm == "space", "victim": country(victim), "invited": part,
                      "options": [verdict_card(i, by.get(i), victim) for i in sorted(launching + decoys, key=name)], "before": case_globe(s.id, rows, victim, reveal=False)[0], "after": after, "key": key})
    st.session_state.deck = {"id": f"{random.random()}", "cases": cases}

def quiz():
    st.title("You be the judge")
    if "deck" not in st.session_state: new_deck()
    CARDS["Quiz"](data=st.session_state.deck, key="quizcards", on_again_change=new_deck)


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
        globe(globe_data({}, [{"at": [r.lon, r.lat], "r": 4 + 2.2 * r.n ** .5, "color": LIME, "alpha": .92, "tip": f"{r.site}: {r.n} satellite{'s' if r.n > 1 else ''}"} for r in s.itertuples()], center=(80, 25)), height=560)
        st.html("<div class='legend'><span><i class='dot' style='background:#8ee000'></i>Launch site, larger means more satellites</span></div>")
    with right:
        cnt = d.assign(state=d.launcher.map(name)).groupby("state").size().reset_index(name="satellites")
        st.markdown("**Which State launched them**")
        hov = alt.selection_point(on="pointerover", clear="pointerout", empty=True, encodings=["y"]); hoy = alt.selection_point(on="pointerover", clear="pointerout", empty=True, encodings=["x"])
        base = alt.Chart(cnt).encode(y=alt.Y("state:N", sort="-x", title=None), x=alt.X("satellites:Q", title=None, axis=None), tooltip=[alt.Tooltip("state:N", title="State"), alt.Tooltip("satellites:Q", title="Satellites")])
        st.altair_chart((base.mark_bar(color=LIME, cornerRadiusEnd=4, height=18).encode(opacity=alt.condition(hov, alt.value(1), alt.value(.35))).add_params(hov) + base.mark_text(align="left", dx=5, color="#e8edf6").encode(text="satellites:Q")).properties(height=30 * len(cnt) + 10))
        st.markdown("**Satellites per launch year**")
        yr = d.groupby("year").size().reset_index(name="satellites")
        st.altair_chart(alt.Chart(yr).mark_bar(color=PINK, cornerRadiusEnd=3, width=7).encode(opacity=alt.condition(hoy, alt.value(1), alt.value(.35)),
            x=alt.X("year:Q", title=None, axis=alt.Axis(format="d", grid=False, tickMinStep=1), scale=alt.Scale(domain=[years[0] - 1, years[1] + 1])), y=alt.Y("satellites:Q", title=None, axis=alt.Axis(tickMinStep=1, tickCount=4)),
            tooltip=[alt.Tooltip("year:Q", title="Year", format="d"), alt.Tooltip("satellites:Q", title="Satellites")]).add_params(hoy).properties(height=210))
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

# per question: icon, short title, what is counted, and how to draw it (group = one card per value, item = what the card opens, value = number on the card)
VIEW = {"CQ1": ("🚀", "Who launched Badr B?", "links to a State", dict(group="state", item="ground")), "CQ2": ("🤝", "Shared launches", "satellites", dict(group="states", item="name", suffix=" launching States")),
        "CQ3": ("🌍", "Pakistan's launches abroad", "satellites", dict(group="territory", item="name")), "CQ4": ("✍️", "Outside the treaty", "States", dict(group="state", note="status")),
        "CQ4b": ("❓", "Unknown treaty status", "States", dict(group="state")), "CQ5": ("🛡️", "Fully covered", "satellites", dict(item="name")), "CQ6": ("💥", "Badr B hits India", "States could be liable", dict(group="state", note="grounds")),
        "CQ7": ("⚖️", "Fault or no fault?", "incidents", dict(group="type", item="event", icon="⚖️", suffix=" liability")), "CQ8": ("🚫", "Who is excluded?", "exclusions", dict(group="event", note="reason", icon="🚫")),
        "CQ9": ("📄", "No UN paperwork", "satellites", dict(item="name")), "CQ10": ("🏆", "Top launchers for others", "States", dict(group="stateLabel", value="n", note="satellites of other countries")),
        "CQ11_federated": ("🔗", "Our rockets vs Wikidata", "satellites compared", dict(group="ourVehicle", item="name", extra="wikidataVehicle", icon="🚀")), "CQ12": ("🛰️", "Shared, still in low orbit", "satellites", dict(item="name", extra="apogee", unit=" km")),
        "CQ13_federated": ("👥", "People behind the States", "States", dict(group="state", value="population", note="people")), "CQ14": ("📍", "Shared launch sites", "launch sites", dict(item="site", globe=True))}
WORDS = {"launchedByState": "Launched it", "procuredByState": "Ordered it", "launchedFromTerritoryOf": "Its territory", "launchedFromFacilityOf": "Its launch pad", "NoAction": "Never signed", "SignedOnly": "Signed, not ratified", "FaultBased": "Fault-based"}
words = lambda v: ", ".join(WORDS.get(x, x) for x in str(v).split(", "))
def big(v): return f"{v / 1e9:.2f} bn" if v >= 1e9 else f"{v / 1e6:.0f} m" if v >= 1e6 else f"{v:,.0f}"

def picture(df, v):
    """Turn a result table into cards. Columns can be missing when someone has edited the SPARQL; then plain chips are shown."""
    has = lambda k: v.get(k) in df.columns; out = {"groups": [], "items": [], "globe": None}
    if df.empty: return out
    ids = {name(i): m[0] for i, m in MAP.items()}
    extra = lambda r: "" if not has("extra") or pd.isna(r[v["extra"]]) else f"{float(r[v['extra']]):,.0f}{v['unit']}" if "unit" in v else str(r[v["extra"]])
    if has("group"):
        parts = [(k, d) for k, d in df.groupby(v["group"], sort=False, dropna=False)]
        num = lambda d: float(d[v["value"]].iloc[0]) if has("value") else len(d) if has("item") else 0
        for k, d in sorted(parts, key=lambda p: -num(p[1])):
            n = num(d)
            out["groups"].append({"name": f"{words(k)}{v.get('suffix', '')}", "id": ids.get(str(k), ""), "icon": v.get("icon", "🛰️"), "value": n, "label": big(n) if n else "",
                                  "note": words(d[v["note"]].iloc[0]) if has("note") else v.get("note", "") if has("value") else "", "items": [[words(r[v["item"]]), extra(r)] for _, r in d.iterrows()] if has("item") else []})
    else:
        col = v["item"] if has("item") else df.columns[0]; out["items"] = [[str(r[col]), extra(r)] for _, r in df.iterrows()]
        if v.get("globe") and {"lat", "long"} <= set(df.columns):
            out["globe"] = globe_data({}, [{"at": [float(r["long"]), float(r["lat"])], "r": 8, "color": LIME, "tip": str(r[col])} for _, r in df.iterrows()], center=(75, 25))
    return out

def split_query(q):
    """PREFIX lines as (name, address) pairs, and the rest of the query."""
    found = re.findall(r"^\s*PREFIX\s+(\S*:)\s*(<[^>]*>)\s*$", q, flags=re.M | re.I)
    return found, re.sub(r"^\s*PREFIX\s+\S*:\s*<[^>]*>\s*$\n?", "", q, flags=re.M | re.I).strip()

def questions():
    st.title("Ask the graph")
    files = sorted((Path(__file__).parent / "graphdb/queries").glob("*.rq"), key=lambda p: (int(re.search(r"\d+", p.stem)[0]), p.stem))
    Q = {}
    for p in files:
        first, body = p.read_text(encoding="utf-8").split("\n", 1); Q[p.stem] = (lambda t: t[0].upper() + t[1:])(first.split(":", 1)[1].strip().removeprefix("federated: ")), body
    view = lambda k: VIEW.get(k, ("🔎", Q[k][0], "results", {}))
    ss = st.session_state; pick = (ss.get("askcards") or {}).get("pick") or ss.get("asked", "CQ3"); ss.asked = pick
    body = ss.get(f"q_{pick}", Q[pick][1]); icon, _, unit, spec = view(pick); df = pd.DataFrame()
    answer = {"question": Q[pick][0], "icon": icon, "unit": unit, "count": 0, "message": "", "hint": "", "groups": [], "items": [], "globe": None}
    if "SERVICE" in body.upper() and not LIVE: answer.update(message="This one also asks Wikidata", hint="Start GraphDB first (see graphdb/README.md), then reload the app.", unit="Needs GraphDB")
    else:
        try: df = ask(body, LIVE); answer.update(count=len(df), **picture(df, spec))
        except Exception as e: answer.update(message="The query did not run", hint=str(e)[:300], unit="No answer")
        else:
            if df.empty: answer.update(message="Nothing missing" if pick == "CQ4b" else "Nothing matches", hint="Every launching State has a known treaty status." if pick == "CQ4b" else "No row in the graph fits this query.")
    CARDS["Ask"](data={"cards": [{"key": k, "icon": view(k)[0], "title": view(k)[1], "live": "_federated" in k} for k in Q], "pick": pick, "answer": answer}, key="askcards", on_pick_change=lambda: None)
    # the query without its PREFIX lines, which the panel shows separately
    prefixes, main = split_query(Q[pick][1])
    def run():
        text = ss[f"code_{pick}"].run
        if text is None: return
        own = {n for n, _ in split_query(text)[0]}; ss.runs = ss.get("runs", 0) + 1
        ss[f"q_{pick}"] = "".join(f"PREFIX {n} {u}\n" for n, u in prefixes if n not in own) + text
    shown = split_query(ss.get(f"q_{pick}", Q[pick][1]))[1]
    CARDS["Code"](data={"key": pick, "runs": ss.get("runs", 0), "prefixes": prefixes, "query": shown, "original": main, "error": answer["hint"] if answer["unit"] == "No answer" else "",
                        "columns": list(df.columns), "rows": df.astype(object).where(df.notna(), "").astype(str).values.tolist()}, key=f"code_{pick}", on_run_change=run)


st.html(STYLE)
page = st.navigation([st.Page(investigate, title="Investigate", icon=":material/search:", default=True), st.Page(quiz, title="You be the judge", icon=":material/gavel:"),
                      st.Page(explore, title="Explore", icon=":material/public:"), st.Page(questions, title="Ask the graph", icon=":material/hub:")], position="top")
for k in ("owner", "sat", "harm", "victim", "participant"):          # Streamlit drops widget values of pages that are not shown; keep them
    if k in st.session_state: st.session_state[k] = st.session_state[k]
page.run()
st.divider()
st.caption(f"Academic prototype about the 1972 Liability Convention. It shows potential liability only and is not legal advice. Data: GCAT, UNOOSA; borders: Natural Earth, simplified. "
           f"Source: {'GraphDB endpoint ' + ENDPOINT if LIVE else 'exported file (GraphDB is not running)'}.")
