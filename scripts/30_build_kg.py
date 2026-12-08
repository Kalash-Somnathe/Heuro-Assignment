"""Build the RDF knowledge graph (ontology/kg.ttl) from the PostGIS canonical model.

Every instance comes from a database row; values whose origin matters (area, distance, climate aggregates)
carry prov:wasDerivedFrom links to the source entity.
"""
from decimal import Decimal

from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import OWL, PROV, RDF, RDFS, XSD

from common import ONTOLOGY, db_connect

HO = Namespace("https://example.org/heuro/ontology#")
HD = Namespace("https://example.org/heuro/id/")
GEO = Namespace("http://www.opengis.net/ont/geosparql#")
TYPE_CLASS = {"Road": HO.Road, "RailwayLine": HO.RailwayLine, "RailwayStation": HO.RailwayStation,
              "Canal": HO.Canal, "Drain": HO.Drain, "River": HO.River, "Settlement": HO.Settlement}


def lit(v):
    if v is None:
        return None
    if isinstance(v, bool):
        return Literal(v, datatype=XSD.boolean)
    if isinstance(v, (int,)):
        return Literal(v, datatype=XSD.integer)
    if isinstance(v, (float, Decimal)):
        return Literal(Decimal(str(v)), datatype=XSD.decimal)
    return Literal(str(v))


def add(g, s, p, v):
    if v is not None and v != "":
        g.add((s, p, v if isinstance(v, (URIRef, BNode, Literal)) else lit(v)))


def build(conn) -> Graph:
    g = Graph()
    for pfx, ns in (("ho", HO), ("hd", HD), ("prov", PROV), ("geo", GEO), ("owl", OWL)):
        g.bind(pfx, ns)
    q = lambda sql, *a: conn.execute(sql, a).fetchall()

    for sid, name, url, ts, raw, method in q("select source_id,name,url,access_utc,raw_path,method from heuro.source"):
        s = HD[sid]
        g.add((s, RDF.type, HO.Source))
        add(g, s, RDFS.label, name)
        add(g, s, PROV.atLocation, url)
        add(g, s, PROV.generatedAtTime, Literal(ts.isoformat(), datatype=XSD.dateTime) if ts else None)
        add(g, s, RDFS.comment, f"raw file: {raw}; method: {method}" if raw else method)

    # administrative hierarchy
    for code, name, hi, sid in q("select code,name,name_hi,source_id from heuro.state"):
        n = HD[f"S_{code}"]; g.add((n, RDF.type, HO.State))
        add(g, n, HO.code, code); g.add((n, RDFS.label, Literal(name, lang="en")))
        if hi: g.add((n, RDFS.label, Literal(hi, lang="hi")))
    for tbl, cls, pfx, parent_col, parent_pfx in (("district", HO.District, "D", "state_code", "S"),
                                                  ("tehsil", HO.Tehsil, "T", "district_code", "D"),
                                                  ("village", HO.Village, "V", "tehsil_code", "T")):
        for code, name, hi, parent, sid in q(f"select code,name,name_hi,{parent_col},source_id from heuro.{tbl}"):
            n = HD[f"{pfx}_{code}"]; g.add((n, RDF.type, cls))
            add(g, n, HO.code, code); g.add((n, RDFS.label, Literal(name, lang="en")))
            if hi: g.add((n, RDFS.label, Literal(hi, lang="hi")))
            g.add((n, HO.locatedIn, HD[f"{parent_pfx}_{parent}"]))
            g.add((n, PROV.wasDerivedFrom, HD[sid]))

    # khata
    for vc, kn, korig, kold in q("select village_code,khata_no,khata_original,khata_old from heuro.khata"):
        k = HD[f"KH_{vc}_{kn}"]; g.add((k, RDF.type, HO.Khata))
        add(g, k, HO.khataNumber, kn); add(g, k, HO.originalValue, korig); add(g, k, HO.formerKhataNumber, kold)
        add(g, k, RDFS.label, f"Khata {kn} (Mataur)")

    # parcels
    parcels = q("""select parcel_id,khasra_no,khasra_original,is_part,gata_code,village_code,khata_no,area_ha,
                   land_category_code,geom_quality,geom_uncertainty_m,source_id,ST_AsText(geom) from heuro.parcel""")
    for pid, kno, korig, part, gata, vc, khata, area, cat, gq, unc, sid, wkt in parcels:
        p = HD[pid]; g.add((p, RDF.type, HO.Parcel)); add(g, p, RDFS.label, f"Parcel khasra {kno}, Mataur")
        k = HD[f"K_{vc}_{pid.split('_')[-1]}"]; g.add((k, RDF.type, HO.Khasra))
        add(g, k, HO.khasraNumber, kno); add(g, k, HO.gataUniqueCode, gata); add(g, k, HO.isPartPlot, part)
        g.add((p, HO.hasKhasra, k)); g.add((p, HO.locatedIn, HD[f"V_{vc}"]))
        g.add((p, HO.recordedInKhata, HD[f"KH_{vc}_{khata}"]))
        add(g, p, HO.landCategory, cat); add(g, p, HO.geometryQuality, gq); add(g, p, HO.uncertaintyMetres, unc)
        if wkt:
            g.add((p, GEO.asWKT, Literal(wkt, datatype=GEO.wktLiteral)))
        m = HD[f"{pid}_area"]; g.add((m, RDF.type, HO.Measurement)); g.add((p, HO.areaHectares, m))
        prov_row = q("""select original_value, rule_id, confidence::text from heuro.provenance
                        where entity_table='parcel' and entity_id=%s and field='area_ha'""", pid)
        add(g, m, HO.value, area); add(g, m, HO.unit, "hectare"); g.add((m, PROV.wasDerivedFrom, HD[sid]))
        if prov_row:
            add(g, m, HO.originalValue, prov_row[0][0]); add(g, m, HO.normalizationRule, prov_row[0][1])
            add(g, m, HO.confidence, prov_row[0][2])
        g.add((p, PROV.wasDerivedFrom, HD[sid]))

    # owners and shares
    for oid, core, latin, rel, minor, otype, hon in q(
            "select owner_id,name_core,name_latin,relation_name,is_minor,owner_type,honorific from heuro.owner"):
        o = HD[oid]; g.add((o, RDF.type, HO.Owner))
        g.add((o, RDFS.label, Literal(core, lang="hi")))
        if latin: g.add((o, RDFS.label, Literal(latin, lang="hi-Latn")))
        add(g, o, HO.relationName, rel); add(g, o, HO.isMinor, minor); add(g, o, HO.ownerType, otype)
    for pid, oid, num, den, share, sarea, sid in q(
            "select parcel_id,owner_id,share_num,share_den,share,share_area_ha,source_id from heuro.parcel_owner"):
        g.add((HD[pid], HO.ownedBy, HD[oid]))
        s = HD[f"OWN_{pid}_{oid}"]; g.add((s, RDF.type, HO.Ownership))
        g.add((HD[pid], HO.hasOwnership, s)); g.add((s, HO.owner, HD[oid]))
        add(g, s, HO.shareFraction, f"{num}/{den}"); add(g, s, HO.share, share); add(g, s, HO.shareAreaHectares, sarea)
        g.add((s, PROV.wasDerivedFrom, HD[sid]))
    for a, b in q("select owner_a, owner_b from heuro.owner_match"):
        g.add((HD[a], HO.possibleSameAs, HD[b]))
    for mid, pid, btype, ref, date, sid in q(
            "select mutation_id,parcel_id,basis_type,order_ref,order_date,source_id from heuro.mutation"):
        m = HD[f"MUT_{pid}_{mid}"]; g.add((m, RDF.type, HO.MutationOrder)); g.add((HD[pid], HO.hasMutation, m))
        add(g, m, RDFS.label, f"{btype} {ref or ''} {date or ''}".strip()); g.add((m, PROV.wasDerivedFrom, HD[sid]))

    # infrastructure and proximity
    for aid, atype, cname, ref, conf, sid in q(
            "select asset_id,asset_type,canonical_name,ref,name_confidence::text,source_id from heuro.infrastructure"):
        a = HD[aid]; g.add((a, RDF.type, TYPE_CLASS[atype])); add(g, a, RDFS.label, cname)
        add(g, a, HO.ref, ref); add(g, a, HO.confidence, conf); g.add((a, PROV.wasDerivedFrom, HD[sid]))
        for alias, kind, aconf in q("select alias, alias_kind, confidence::text from heuro.infrastructure_alias "
                                    "where asset_id=%s", aid):
            add(g, a, HO.alias, alias)
    for pid, aid, dist, unc in q("select parcel_id, asset_id, distance_m, uncertainty_m "
                                 "from heuro.v_parcel_infrastructure"):
        px = HD[f"NEAR_{pid}_{aid}"]; g.add((px, RDF.type, HO.Proximity))
        g.add((HD[pid], HO.near, px)); g.add((px, HO.toAsset, HD[aid]))
        add(g, px, HO.distanceMetres, dist); add(g, px, HO.uncertaintyMetres, unc)
        add(g, px, HO.distanceMethod, "PostGIS ST_Distance(geography) from the parcel geometry (BhuNaksha bounding box; see uncertaintyMetres)")
        add(g, px, HO.confidence, "estimated")
        g.add((px, PROV.wasDerivedFrom, HD["SRC_OSM"]))

    # climate: monthly aggregates linked to daily values
    months = q("""select to_char(obs_date,'YYYY_MM'), min(obs_date), max(obs_date), round(avg(temp_c),2),
                  round(sum(precip_mm),2), round(avg(solar_kwh_m2),3), count(temp_c), count(*) filter (where temp_is_fill),
                  count(*) filter (where precip_is_fill), count(*) filter (where solar_is_fill),
                  min(source_id) from heuro.climate_observation group by 1 order by 1""")
    primary = [r[0] for r in parcels if r[0] == "P_118661_798"] + [r[0] for r in parcels if r[12] and r[0] != "P_118661_798"]
    for ym, d0, d1, t, pr, so, valid, fills, pfills, sfills, sid in months:
        c = HD[f"NASA_POWER_{ym}"]; g.add((c, RDF.type, HO.ClimateObservation))
        add(g, c, RDFS.label, f"NASA POWER {ym.replace('_', '-')} (daily T2M, PRECTOTCORR, ALLSKY_SFC_SW_DWN)")
        add(g, c, HO.periodStart, Literal(d0.isoformat(), datatype=XSD.date))
        add(g, c, HO.periodEnd, Literal(d1.isoformat(), datatype=XSD.date))
        add(g, c, HO.meanTempC, t); add(g, c, HO.totalPrecipMm, pr); add(g, c, HO.meanSolarKwhM2, so)
        add(g, c, HO.validDays, valid); add(g, c, HO.fillDays, fills)
        add(g, c, HO.precipFillDays, pfills); add(g, c, HO.solarFillDays, sfills); g.add((c, PROV.wasDerivedFrom, HD[sid]))
        for pid in primary:
            g.add((HD[pid], HO.hasClimateObservation, c))
    for oid, d, t, pr, so, sid in q("select obs_id,obs_date,temp_c,precip_mm,solar_kwh_m2,source_id "
                                    "from heuro.climate_observation"):
        dv = HD[oid]; g.add((dv, RDF.type, HO.DailyClimateValue))
        add(g, dv, HO.observationDate, Literal(d.isoformat(), datatype=XSD.date))
        add(g, dv, HO.tempC, t); add(g, dv, HO.precipMm, pr); add(g, dv, HO.solarKwhM2, so)
        g.add((HD[f"NASA_POWER_{d.strftime('%Y_%m')}"], HO.hasDailyValue, dv))
        g.add((dv, PROV.wasDerivedFrom, HD[sid]))

    for oid, sid, prod, d, ndvi, url in q("select obs_id,source_id,product,obs_date,ndvi,image_url "
                                          "from heuro.satellite_observation"):
        s = HD[oid]; g.add((s, RDF.type, HO.SatelliteObservation)); add(g, s, HO.product, prod)
        add(g, s, HO.observationDate, Literal(d.isoformat(), datatype=XSD.date)); add(g, s, HO.ndvi, ndvi)
        if url:
            g.add((s, HO.imageUrl, Literal(url, datatype=XSD.anyURI)))
        g.add((s, PROV.wasDerivedFrom, HD[sid]))
        for pid in primary:
            g.add((HD[pid], HO.observedIn, s))
    return g


def main():
    with db_connect() as conn:
        g = build(conn)
    out = ONTOLOGY / "kg.ttl"
    g.serialize(out, format="turtle", encoding="utf-8")
    print("triples:", len(g), "->", out)


if __name__ == "__main__":
    main()
