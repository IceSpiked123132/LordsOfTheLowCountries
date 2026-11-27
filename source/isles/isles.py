"""The British Isles for build.py: provinces are made of the real county and council area outlines of Natural Earth
(adm1), merged into the lordships and shires of about 1350. Run alone (python3 isles.py /tmp/geo template.html) it
rewrites the province rows of the isles in the template (names, owners, label points)."""
import json, re, sys
import numpy as np
import shapely
from shapely.geometry import shape, box, Point, MultiPoint, Polygon
from shapely.ops import unary_union

# id, English name, realm, income, manpower, units (adm1 names, "region:X", "carve:Unit" or "box:lon0,lat0,lon1,lat1")
# For carved units the last item is the seed (lon, lat) that claims the nearest part of that unit.
SPEC = [
 # The Crown
 ("london", "London", "england", 3, 2, ["region:Greater London"]),
 ("kent", "Kent", "england", 2, 1, ["Kent", "Medway"]),
 ("surrey", "Surrey", "england", 1, 1, ["Surrey"]),
 ("sussex", "Sussex", "england", 1, 1, ["East Sussex", "West Sussex", "Brighton and Hove"]),
 ("essex", "Essex", "england", 2, 1, ["Essex", "Southend-on-Sea", "Thurrock"]),
 ("hertford", "Hertford", "england", 1, 1, ["Hertfordshire", "Luton", "Bedford", "Central Bedfordshire"]),
 # Duchy of Cornwall
 ("cornwall", "Cornwall", "cornwall", 1, 2, ["Cornwall", "Isles of Scilly"]),
 ("devon", "Devon", "cornwall", 1, 1, ["Devon", "Torbay", "Plymouth"]),
 ("somerset", "Somerset", "cornwall", 1, 1, ["Somerset", "North Somerset", "Bath and North East Somerset", "Bristol"]),
 # Earldom of Salisbury
 ("wiltshire", "Wiltshire", "salisbury", 2, 1, ["Wiltshire", "Swindon"]),
 ("hampshire", "Hampshire", "salisbury", 2, 1, ["Hampshire", "Portsmouth", "Southampton", "Isle of Wight"]),
 ("dorset", "Dorset", "salisbury", 1, 1, ["Dorset", "Bournemouth", "Poole"]),
 # Earldom of Warwick
 ("oxford", "Oxford", "warwick", 1, 1, ["Oxfordshire", "Buckinghamshire", "Milton Keynes", "West Berkshire", "Wokingham",
        "Bracknell Forest", "Royal Borough of Windsor and Maidenhead", "Slough", "Reading"]),
 ("warwick", "Warwick", "warwick", 1, 2, ["Warwickshire", "Coventry", "Solihull", "Birmingham", "Sandwell"]),
 ("northampton", "Northampton", "warwick", 1, 1, ["Northamptonshire"]),
 # Lordships of the Marches
 ("gloucester", "Gloucester", "marches", 1, 1, ["Gloucestershire", "South Gloucestershire"]),
 ("hereford", "Hereford", "marches", 1, 2, ["Herefordshire"]),
 ("worcester", "Worcester", "marches", 1, 1, ["Worcestershire"]),
 ("shropshire", "Shropshire", "marches", 1, 1, ["Shropshire", "Telford and Wrekin"]),
 # Earldom of Norfolk
 ("norfolk", "Norfolk", "norfolk", 2, 2, ["Norfolk"]),
 ("suffolk", "Suffolk", "norfolk", 1, 1, ["Suffolk"]),
 ("cambridge", "Cambridge", "norfolk", 1, 1, ["Cambridgeshire", "Peterborough"]),
 # Earldom of Lincoln
 ("lincoln", "Lincoln", "lincoln", 1, 2, ["Lincolnshire", "North Lincolnshire", "North East Lincolnshire"]),
 ("nottingham", "Nottingham", "lincoln", 1, 1, ["Nottinghamshire", "Nottingham"]),
 ("leicester", "Leicester", "lincoln", 1, 1, ["Leicestershire", "Leicester", "Rutland"]),
 # Duchy of Lancaster
 ("lancashire", "Lancashire", "lancaster", 2, 2, ["Lancashire", "Blackpool", "Blackburn with Darwen", "Wigan", "Bolton", "Bury",
        "Rochdale", "Oldham", "Salford", "Manchester", "Tameside", "Trafford", "Liverpool", "Knowsley", "Sefton", "Merseyside"]),
 ("derby", "Derby", "lancaster", 1, 1, ["Derbyshire", "Derby"]),
 ("stafford", "Stafford", "lancaster", 1, 1, ["Staffordshire", "Stoke-on-Trent", "Walsall", "Wolverhampton", "Dudley"]),
 # Archbishopric of York
 ("york", "York", "york", 2, 2, ["North Yorkshire", "York", "Redcar and Cleveland", "Middlesbrough"]),
 ("westriding", "West Riding", "york", 1, 1, ["Leeds", "Bradford", "Wakefield", "Kirklees", "Calderdale", "Barnsley", "Sheffield",
        "Rotherham", "Doncaster"]),
 ("eastriding", "East Riding", "york", 1, 1, ["East Riding of Yorkshire", "Kingston upon Hull"]),
 # Earldom of Northumberland
 ("northumberland", "Northumberland", "northumberland", 1, 2, ["Northumberland", "Newcastle upon Tyne", "North Tyneside"]),
 ("durham", "Durham", "northumberland", 1, 1, ["Durham", "Hartlepool", "Darlington", "Stockton-on-Tees", "Sunderland", "Gateshead",
        "South Tyneside"]),
 ("cumberland", "Cumberland", "northumberland", 1, 1, ["Cumbria"]),
 # Principality of Wales (with the Earldom of Chester)
 ("cheshire", "Cheshire", "wales", 1, 1, ["Cheshire East", "Cheshire West and Chester", "Halton", "Warrington", "Stockport"]),
 ("gwynedd", "Gwynedd", "wales", 1, 2, ["Gwynedd", "Anglesey", "Conwy"]),
 ("denbigh", "Denbigh", "wales", 1, 1, ["Denbighshire", "Flintshire", "Wrexham"]),
 ("powys", "Powys", "wales", 1, 1, ["Powys"]),
 ("ceredigion", "Ceredigion", "wales", 1, 1, ["Ceredigion"]),
 # Earldom of Pembroke (South Wales)
 ("dyfed", "Dyfed", "pembroke", 1, 2, ["Pembrokeshire", "Carmarthenshire"]),
 ("glamorgan", "Glamorgan", "pembroke", 2, 1, ["Swansea", "Neath Port Talbot", "Bridgend", "Rhondda, Cynon, Taff", "Vale of Glamorgan",
        "Cardiff", "Merthyr Tydfil", "Caerphilly"]),
 ("gwent", "Gwent", "pembroke", 1, 1, ["Monmouthshire", "Newport", "Torfaen", "Blaenau Gwent"]),
 # Kingdom of Scotland
 ("lothian", "Lothian", "scotland", 2, 2, ["East Lothian", "Midlothian", "Edinburgh", "West Lothian"]),
 ("fife", "Fife", "scotland", 1, 1, ["Fife", "Clackmannanshire"]),
 ("stirling", "Stirling", "scotland", 1, 1, ["Stirling", "Falkirk", "West Dunbartonshire", "East Dunbartonshire"]),
 ("perth", "Perth", "scotland", 1, 1, ["Perthshire and Kinross"]),
 ("angus", "Angus", "scotland", 1, 1, ["Angus", "Dundee"]),
 # Earldom of Douglas
 ("lanark", "Lanark", "douglas", 1, 2, ["North Lanarkshire", "South Lanarkshire", "Glasgow", "East Renfrewshire", "Renfrewshire", "Inverclyde"]),
 ("ayr", "Ayr", "douglas", 1, 1, ["North Ayshire", "East Ayrshire", "South Ayrshire"]),
 ("borders", "Borders", "douglas", 1, 1, ["Scottish Borders"]),
 ("galloway", "Galloway", "douglas", 1, 1, ["Dumfries and Galloway"]),
 # Lordship of the Isles
 ("argyll", "Argyll", "isles", 1, 2, ["Argyll and Bute"]),
 ("hebrides", "Hebrides", "isles", 1, 1, ["Eilean Siar"]),
 ("lochaber", "Lochaber", "isles", 1, 1, ["carve:Highland"], (-5.55, 57.0)),
 # Earldom of Moray
 ("moray", "Moray", "moray", 1, 2, ["Moray"]),
 ("aberdeen", "Aberdeen", "moray", 1, 1, ["Aberdeen", "Aberdeenshire"]),
 ("inverness", "Inverness", "moray", 1, 1, ["carve:Highland"], (-4.25, 57.3)),
 ("ross", "Ross", "moray", 1, 1, ["carve:Highland"], (-4.9, 57.75)),
 # Earldom of Orkney
 ("orkney", "Orkney", "orkney", 1, 2, ["Orkney", "Shetland Islands"]),
 ("caithness", "Caithness", "orkney", 1, 1, ["carve:Highland"], (-3.4, 58.4)),
 ("sutherland", "Sutherland", "orkney", 1, 1, ["carve:Highland"], (-4.4, 58.2)),
 # The Pale
 ("dublin", "Dublin", "pale", 2, 2, ["Dublin", "Fingal", "South Dublin", "Dún Laoghaire–Rathdown"]),
 ("meath", "Meath", "pale", 1, 1, ["Meath", "Westmeath"]),
 ("louth", "Louth", "pale", 1, 1, ["Louth"]),
 ("kildare", "Kildare", "pale", 1, 1, ["Kildare", "Wicklow"]),
 # Earldom of Ormond
 ("kilkenny", "Kilkenny", "ormond", 1, 2, ["Kilkenny", "Carlow"]),
 ("tipperary", "Tipperary", "ormond", 1, 1, ["North Tipperary", "South Tipperary"]),
 ("waterford", "Waterford", "ormond", 1, 1, ["Waterford"]),
 ("wexford", "Wexford", "ormond", 1, 1, ["Wexford"]),
 # Earldom of Desmond
 ("cork", "Cork", "desmond", 1, 2, ["Cork"]),
 ("kerry", "Kerry", "desmond", 1, 1, ["Kerry"]),
 ("limerick", "Limerick", "desmond", 1, 1, ["Limerick"]),
 ("clare", "Clare", "desmond", 1, 1, ["Clare"]),
 # Kingdom of Connacht
 ("galway", "Galway", "connacht", 1, 2, ["Galway"]),
 ("mayo", "Mayo", "connacht", 1, 1, ["Mayo"]),
 ("roscommon", "Roscommon", "connacht", 1, 1, ["Roscommon", "Longford"]),
 ("sligo", "Sligo", "connacht", 1, 1, ["Sligo", "Leitrim"]),
 # Earldom of Ulster
 ("antrim", "Antrim", "ulster", 2, 2, ["Antrim", "Ballymena", "Ballymoney", "Moyle", "Larne", "Carrickfergus", "Newtownabbey",
        "Belfast", "Lisburn"]),
 ("down", "Down", "ulster", 1, 1, ["Down", "Ards", "North Down", "Castlereagh"]),
 ("armagh", "Armagh", "ulster", 1, 1, ["Armagh", "Craigavon", "Banbridge", "Newry and Mourne"]),
 # Lordship of Tyrone (the O'Neills)
 ("tyrone", "Tyrone", "tyrone", 1, 2, ["Dungannon", "Omagh", "Strabane", "Mid Ulster"]),
 ("derry", "Derry", "tyrone", 1, 1, ["Derry", "Limavady", "Coleraine", "Magherafelt"]),
 ("donegal", "Donegal", "tyrone", 1, 1, ["Donegal"]),
 ("breifne", "Breifne", "tyrone", 1, 1, ["Fermanagh", "Cavan", "Monaghan"]),
 # Independent
 ("offaly", "Offaly", "independent", 1, 2, ["Offaly", "Laoighis"]),
 ("man", "Man", "independent", 1, 1, ["box:-4.95,54.0,-4.2,54.5"]),
]
IDS = [s[0] for s in SPEC]

def cells(G, P, isles_land):
    """province id -> polygon in map units, plus the leftover land that was not part of any province"""
    feats = [f for f in json.load(open(f"{G}/adm1.geojson"))['features'] if f['properties'].get('admin') in ('United Kingdom', 'Ireland')]
    by_name = {}
    for f in feats: by_name.setdefault(f['properties']['name'], []).append(f)
    used = set()
    def units(token):
        if token.startswith('region:'): fs = [f for f in feats if f['properties'].get('region') == token[7:] and f['properties']['admin'] == 'United Kingdom']
        else: fs = by_name[token]
        used.update(id(f) for f in fs)
        return unary_union([shape(f['geometry']).buffer(0) for f in fs])
    out, carve = {}, {}
    for s in SPEC:
        pid, tokens = s[0], s[5]
        if tokens[0].startswith('carve:'):
            carve.setdefault(tokens[0][6:], []).append((pid, s[6])); continue
        if tokens[0].startswith('box:'):
            x0, y0, x1, y1 = map(float, tokens[0][4:].split(','))
            out[pid] = isles_land.intersection(P(box(x0, y0, x1, y1))).buffer(0); continue
        out[pid] = P(unary_union([units(t) for t in tokens])).buffer(0.3).buffer(-0.3)
    for name, lst in carve.items():
        whole = P(units(name)).buffer(0)
        seeds = [P(Point(*sd)) for _, sd in lst]
        vor = shapely.voronoi_polygons(MultiPoint(seeds), extend_to=whole.envelope.buffer(2000))
        for poly in vor.geoms:
            for (pid, _), sp in zip(lst, seeds):
                if poly.contains(sp): out[pid] = whole.intersection(poly).buffer(0)
    for pid in IDS:
        out[pid] = out[pid].intersection(isles_land.buffer(0.4)).buffer(0)
        assert not out[pid].is_empty, pid
    # land that no unit covers (slivers along borders, small islands): to the nearest province when it is close
    left = isles_land.difference(unary_union(list(out.values())).buffer(0.2)).buffer(0)
    for part in getattr(left, 'geoms', [left]):
        if part.area < 2: continue
        near = min(out, key=lambda k: part.distance(out[k]))
        if part.distance(out[near]) < 25 and part.area < 3000: out[near] = out[near].union(part).buffer(0.2).buffer(-0.2)
    unassigned = sorted(f['properties']['name'] for f in feats if id(f) not in used)
    return out, unassigned

def label_point(cell, sea):
    """Where the province's marker and label go: inside, and near the coast when the province has one"""
    zone = cell.intersection(sea.buffer(34)).buffer(-4)
    base = zone if (not zone.is_empty and zone.area > 120) else cell
    parts = sorted(getattr(base, 'geoms', [base]), key=lambda g: -g.area)
    p = shapely.ops.polylabel(parts[0], tolerance=1.0)
    return p.x, p.y

def load_isles_land(G, P):
    GEO = box(-16, 44, 16, 62.5)
    land = [shape(f['geometry']).buffer(0).intersection(GEO) for f in json.load(open(f"{G}/ne_10m_land.geojson"))['features']]
    parts = []
    for g in land:
        for q in getattr(g, 'geoms', [g]):
            if q.is_empty: continue
            if q.bounds[2] < 2.2 and q.bounds[1] > 49.8 and q.bounds[0] > -11.2: parts.append(q)   # not the Channel Islands, not the continent
    return P(unary_union(parts)), P(unary_union(land))

if __name__ == "__main__":
    G, TPL = sys.argv[1:3]
    P = lambda c: shapely.transform(c, lambda a: a * [150, -220] + [(-4.1*150+20), 53.4*220])
    isles_land, all_land = load_isles_land(G, P)
    cs, unassigned = cells(G, P, isles_land)
    print("adm1 units of the UK and Ireland not in any province:", unassigned)
    sea = box(-3400, -2400, 2000, 2500).difference(all_land)
    inv = lambda x, y: (round((x - (-4.1*150+20)) / 150, 3), round((53.4*220 - y) / 220, 3))
    rows = []
    for s in SPEC:
        pid, name, realm, inc, mp = s[:5]
        x, y = label_point(cs[pid], sea)
        rows.append(f'  {pid}:'.ljust(16) + f'{{ name: "{name}", owner: "{realm}", x: {round(x)}, y: {round(y)}, income: {inc}, manpower: {mp} }}')
    t = open(TPL).read()
    block = "  // ISLES BEGIN (written by source/isles.py)\n" + ",\n".join(rows) + "\n  // ISLES END"
    if "// ISLES BEGIN" in t:
        t = re.sub(r"  // ISLES BEGIN.*?// ISLES END", lambda m: block, t, flags=re.S)
    else:
        raise SystemExit("no ISLES markers in the template")
    open(TPL, "w").write(t)
    print("wrote", len(rows), "provinces")
