"""Render ontology/ontology.png (schema) and ontology/kg_parcel_798.png (instance graph around the primary parcel).
Both are drawn from the Turtle files, not hand-made."""
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import networkx as nx  # noqa: E402
import rdflib  # noqa: E402
from rdflib.namespace import OWL, RDF, RDFS  # noqa: E402

from common import ONTOLOGY  # noqa: E402

HO = rdflib.Namespace("https://example.org/heuro/ontology#")
HD = rdflib.Namespace("https://example.org/heuro/id/")
plt.rcParams["font.family"] = ["Nirmala UI", "DejaVu Sans"]

COLORS = {"Parcel": "#E8B04B", "Owner": "#7FB3D5", "Ownership": "#AED6F1", "Khasra": "#F5CBA7", "Khata": "#F5CBA7",
          "AdministrativeUnit": "#A9DFBF", "State": "#A9DFBF", "District": "#A9DFBF", "Tehsil": "#A9DFBF",
          "Village": "#A9DFBF", "Infrastructure": "#D7BDE2", "Road": "#D7BDE2", "RailwayLine": "#D7BDE2",
          "RailwayStation": "#D7BDE2", "Canal": "#D7BDE2", "Drain": "#D7BDE2", "River": "#D7BDE2",
          "Settlement": "#D7BDE2", "WaterBody": "#D7BDE2", "Proximity": "#E5E7E9",
          "ClimateObservation": "#F9E79F", "SatelliteObservation": "#F9E79F", "Observation": "#F9E79F",
          "DailyClimateValue": "#F9E79F", "Measurement": "#E5E7E9", "MutationOrder": "#FADBD8", "Source": "#D5D8DC"}


def short(u):
    return str(u).split("#")[-1].split("/")[-1]


def draw_ontology():
    g = rdflib.Graph().parse(ONTOLOGY / "heuro.ttl")
    G = nx.DiGraph()
    for p in g.subjects(RDF.type, OWL.ObjectProperty):
        d, r = g.value(p, RDFS.domain), g.value(p, RDFS.range)
        if d and r:
            G.add_edge(short(d), short(r), label=short(p))
    G.add_edge("Village", "Tehsil", label="locatedIn"); G.add_edge("Tehsil", "District", label="locatedIn")
    G.add_edge("District", "State", label="locatedIn"); G.add_edge("Parcel", "Village", label="locatedIn")
    G.add_edge("Proximity", "Infrastructure", label="toAsset")
    for c in g.subjects(RDF.type, OWL.Class):
        sup = g.value(c, RDFS.subClassOf)
        if sup and short(sup) not in ("Entity",) and short(sup) not in ("Observation",):
            G.add_edge(short(c), short(sup), label="subClassOf", sub=True)
    pos = {"Parcel": (0, 0), "Khasra": (-2.6, 1.4), "Khata": (-2.6, 0.5), "Owner": (-2.6, -1.4), "Ownership": (-1.3, -2.4),
           "MutationOrder": (-2.6, -0.5), "Measurement": (-1.0, 1.9),
           "Village": (2.2, 1.6), "Tehsil": (3.9, 1.6), "District": (5.6, 1.6), "State": (7.3, 1.6),
           "AdministrativeUnit": (4.75, 2.9),
           "Proximity": (2.2, -0.2), "Infrastructure": (4.4, -0.2), "Road": (6.4, 0.6), "RailwayLine": (6.4, 0.1),
           "RailwayStation": (6.4, -0.4), "WaterBody": (6.4, -1.0), "Settlement": (6.4, -1.5),
           "Canal": (8.1, -0.6), "Drain": (8.1, -1.0), "River": (8.1, -1.4),
           "ClimateObservation": (1.8, -2.2), "DailyClimateValue": (4.2, -2.6), "SatelliteObservation": (0.3, -3.2)}
    G = G.subgraph([n for n in G if n in pos]).copy()
    fig, ax = plt.subplots(figsize=(16, 9))
    main_edges = [(u, v) for u, v, d in G.edges(data=True) if not d.get("sub")]
    sub_edges = [(u, v) for u, v, d in G.edges(data=True) if d.get("sub")]
    nx.draw_networkx_edges(G, pos, edgelist=main_edges, ax=ax, arrows=True, arrowsize=14, edge_color="#555",
                           node_size=2600, connectionstyle="arc3,rad=0.06")
    nx.draw_networkx_edges(G, pos, edgelist=sub_edges, ax=ax, arrows=True, arrowsize=10, edge_color="#AAA",
                           style="dashed", node_size=2600)
    nx.draw_networkx_nodes(G, pos, ax=ax, node_size=2600, node_shape="s",
                           node_color=[COLORS.get(n, "#EEE") for n in G])
    nx.draw_networkx_labels(G, pos, ax=ax, font_size=8, font_weight="bold")
    nx.draw_networkx_edge_labels(G, pos, ax=ax, edge_labels={(u, v): d["label"] for u, v, d in G.edges(data=True)
                                                             if not d.get("sub")}, font_size=7, label_pos=0.5)
    ax.set_title("Heuro ontology (ontology/heuro.ttl) — solid: object properties, dashed: subClassOf", fontsize=12)
    ax.axis("off"); fig.tight_layout(); fig.savefig(ONTOLOGY / "ontology.png", dpi=130); plt.close(fig)


def label(g, n):
    for l in g.objects(n, RDFS.label):
        if getattr(l, "language", None) in ("hi-Latn", "en", None):
            return str(l)
    return short(n)


def draw_parcel():
    g = rdflib.Graph().parse(ONTOLOGY / "heuro.ttl").parse(ONTOLOGY / "kg.ttl")
    p = HD.P_118661_798
    G = nx.DiGraph()
    kind = {}

    def node(n, text, k):
        G.add_node(n, text=text); kind[n] = k

    node(p, "P_118661_798\nkhasra 798\n" + f"{g.value(g.value(p, HO.areaHectares), HO.value)} ha", "Parcel")
    v = HD.V_118661; t = HD.T_00732; d = HD.D_138; s = HD.S_09
    for n, txt, k in ((v, "Village Mataur\n118661", "Village"), (t, "Tehsil Sardhana\n00732", "Tehsil"),
                      (d, "District Meerut\n138", "District"), (s, "Uttar Pradesh\n09", "State")):
        node(n, txt, k)
    G.add_edge(p, v, l="locatedIn"); G.add_edge(v, t, l="locatedIn"); G.add_edge(t, d, l="locatedIn"); G.add_edge(d, s, l="locatedIn")
    kh = g.value(p, HO.recordedInKhata)
    node(kh, f"Khata {g.value(kh, HO.khataNumber)}\n(old {g.value(kh, HO.formerKhataNumber)})", "Khata"); G.add_edge(p, kh, l="recordedInKhata")
    p800 = HD.P_118661_800; node(p800, "P_118661_800\nkhasra 800", "Parcel"); G.add_edge(p800, kh, l="recordedInKhata")
    k = g.value(p, HO.hasKhasra); node(k, f"Khasra 798\n{g.value(k, HO.gataUniqueCode)}", "Khasra"); G.add_edge(p, k, l="hasKhasra")
    for own in g.objects(p, HO.hasOwnership):
        o = g.value(own, HO.owner)
        node(o, f"{label(g, o)}\n{g.value(own, HO.shareFraction)}", "Owner"); G.add_edge(p, o, l="ownedBy")
    for px in g.objects(p, HO.near):
        a = g.value(px, HO.toAsset)
        dist = g.value(px, HO.distanceMetres)
        if float(dist) <= 2000:
            node(a, f"{label(g, a)}\n~{int(float(dist))} m", short(g.value(a, RDF.type))); G.add_edge(p, a, l="near")
    for c in g.objects(p, HO.hasClimateObservation):
        node(c, f"{short(c)}\nT {g.value(c, HO.meanTempC)}°C, P {g.value(c, HO.totalPrecipMm)} mm", "ClimateObservation")
        G.add_edge(p, c, l="hasClimateObservation")
    sats = [x for x in g.objects(p, HO.observedIn) if g.value(x, HO.ndvi) is not None]
    for x in sorted(sats)[-2:]:
        node(x, f"MODIS NDVI {g.value(x, HO.observationDate)}\n{g.value(x, HO.ndvi)}", "SatelliteObservation")
        G.add_edge(p, x, l="observedIn")

    pos = {p: (0, 0), v: (3, 2.6), t: (5.2, 2.6), d: (7.4, 2.6), s: (9.6, 2.6), kh: (-2.6, 2.6), p800: (-2.6, 4.0), k: (0, 2.6)}
    owners = [n for n in G if kind[n] == "Owner"]
    for i, o in enumerate(owners):
        ang = 0.74 * math.pi + (i + 0.5) * 0.76 * math.pi / len(owners)  # left half only
        pos[o] = (-0.6 + 6.8 * math.cos(ang), -0.6 + 4.9 * math.sin(ang))
    rest = [n for n in G if n not in pos]
    for i, n in enumerate(rest):
        pos[n] = (3.6 + 3.2 * (i % 2), 1.1 - 1.2 * (i // 2))
    fig, ax = plt.subplots(figsize=(18, 11))
    nx.draw_networkx_edges(G, pos, ax=ax, arrows=True, arrowsize=10, edge_color="#777", node_size=1800)
    nx.draw_networkx_nodes(G, pos, ax=ax, node_size=[3200 if n == p else 1800 for n in G], node_shape="o",
                           node_color=[COLORS.get(kind[n], "#EEE") for n in G])
    nx.draw_networkx_labels(G, pos, labels={n: G.nodes[n]["text"] for n in G}, ax=ax, font_size=7)
    nx.draw_networkx_edge_labels(G, pos, edge_labels={(u, w): dd["l"] for u, w, dd in G.edges(data=True)
                                                      if dd["l"] != "ownedBy"}, font_size=6, ax=ax)
    ax.set_title("Knowledge graph around parcel P_118661_798 (from ontology/kg.ttl). Owners shown with recorded share; "
                 "distances from estimated parcel point (village centroid, ±1.25 km); assets ≤ 2 km shown", fontsize=10)
    ax.axis("off"); fig.tight_layout(); fig.savefig(ONTOLOGY / "kg_parcel_798.png", dpi=120); plt.close(fig)


if __name__ == "__main__":
    draw_ontology()
    draw_parcel()
    print("wrote ontology.png, kg_parcel_798.png")
