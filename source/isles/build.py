import os
# Builds the map shapes and writes them into the game template.
import json, sys, re, shapely
from shapely.geometry import shape, box, Point, MultiPoint, LineString, Polygon
from shapely.ops import unary_union
G, TPL, OUT = sys.argv[1:4]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import isles as ISL
def load(f): return json.load(open(f"{G}/{f}.geojson"))['features']
P = lambda c: shapely.transform(c, lambda a: a * [150, -220] + [(-4.1*150+20), 53.4*220])
BIG = box(-3000, -2800, 2500, 2100)   # the whole drawn world: the playable map plus grey land and sea around it
import numpy as np
def warp(a, amp=1.0):
    """A smooth, gentle wobble of the map plane. Applied to the cell partition (never to the coast), it turns the
    straight lines between provinces into natural looking borders, and every shared border moves the same way."""
    x, y = a[:, 0], a[:, 1]
    dx = amp * (6.0 * np.sin(x / 30.0 + y / 41.0 + 1.3) + 3.4 * np.sin(x / 14.0 - y / 17.0 + 0.4) + 1.5 * np.sin(y / 6.5 + x / 9.0 + 2.1))
    dy = amp * (6.0 * np.sin(y / 33.0 - x / 37.0 + 0.2) + 3.4 * np.sin(y / 15.0 + x / 12.0 + 1.7) + 1.5 * np.sin(x / 7.0 - y / 8.0 + 0.9))
    return np.column_stack([x + dx, y + dy])
GEO = box(-11.0, 48.5, 9.6, 59.2)
GEO_W = box(-16.0, 44.0, 20.0, 66.0)   # land that is only drawn (grey, not playable), so zooming out shows more than the map
adm1 = load('adm1')
land = unary_union([shape(f['geometry']).buffer(0).intersection(GEO_W) for f in load('ne_10m_land') if shape(f['geometry']).intersects(GEO_W)])
lakes = [shape(f['geometry']) for f in load('ne_10m_lakes') if f['properties'].get('name') in ('IJsselmeer','Lauwerszee')]
flevo = [shape(f['geometry']) for f in adm1 if f['properties'].get('name')=='Flevoland' and f['properties'].get('admin')=='Netherlands']
# The Afsluitdijk (1932) is cut out too: in 1350 the Zuiderzee was open sea
afsluitdijk = LineString([(5.035, 52.938), (5.17, 53.005), (5.33, 53.072), (5.385, 53.098)]).buffer(0.013)
# Water around 1350 that is land today. Outlines are approximate (lon, lat), drawn from
# historical maps at the scale of the game; small creeks and peat ponds are left out.
HIST_WATER = {
    # Kop van Noord-Holland: Wieringermeer (drained 1930), Amstelmeer/Balgzand (Anna Paulowna,
    # 1846) and the Zijpe (1597). Wieringen becomes an island again; the dunes from Petten to
    # Den Helder stay as a thin strip, broken by the Zijpe inlet.
    "kop": [(4.700, 52.790), (4.745, 52.790), (4.790, 52.808), (4.840, 52.800), (4.900, 52.786),
            (4.960, 52.775), (5.040, 52.772), (5.095, 52.770), (5.130, 52.790), (5.130, 52.910),
            (5.060, 52.905), (5.000, 52.888), (4.930, 52.878), (4.870, 52.880), (4.845, 52.893),
            (4.830, 52.915), (4.790, 52.965), (4.765, 52.940), (4.745, 52.900),
            (4.735, 52.860), (4.715, 52.830), (4.690, 52.800)],
    "zijpe_inlet": [(4.660, 52.800), (4.700, 52.790), (4.715, 52.820), (4.672, 52.830)],
    # The IJ: a wide arm of the Zuiderzee from Amsterdam to Spaarndam, with the Wijkermeer
    # (drained 1873, North Sea Canal 1876)
    "ij": [(5.060, 52.390), (4.990, 52.393), (4.930, 52.388), (4.880, 52.386), (4.830, 52.394), (4.770, 52.405),
           (4.715, 52.410), (4.690, 52.420), (4.665, 52.440), (4.665, 52.468), (4.690, 52.475),
           (4.715, 52.458), (4.740, 52.440), (4.790, 52.425), (4.840, 52.412), (4.890, 52.404),
           (4.940, 52.404), (4.990, 52.410), (5.060, 52.414)],
    # Haarlemmermeer (drained 1852), here at its smaller medieval size
    "haarlemmermeer": [(4.640, 52.355), (4.680, 52.365), (4.720, 52.350), (4.735, 52.322),
                       (4.715, 52.300), (4.680, 52.292), (4.650, 52.305), (4.632, 52.330)],
    # North Holland lakes drained in the 17th century (the smaller Wormer and
    # Leidsemeer are left out: at game scale they looked like map markers)
    "schermer": [(4.775, 52.635), (4.825, 52.640), (4.860, 52.620), (4.860, 52.585), (4.825, 52.565),
                 (4.790, 52.572), (4.770, 52.600)],
    "beemster": [(4.875, 52.585), (4.935, 52.590), (4.975, 52.565), (4.965, 52.530), (4.920, 52.518),
                 (4.880, 52.528), (4.868, 52.555)],
    "purmer": [(4.950, 52.538), (4.990, 52.540), (5.010, 52.520), (4.995, 52.500), (4.960, 52.502)],
    # Friesland: the last part of the Middelzee, now Het Bildt (diked 1505)
    "middelzee": [(5.520, 53.310), (5.590, 53.258), (5.650, 53.245), (5.720, 53.238),
                  (5.770, 53.268), (5.790, 53.330), (5.700, 53.400), (5.520, 53.380)],
    # The Lauwerszee, much bigger before the dikes of the 16th to 20th century
    "lauwerszee": [(6.060, 53.420), (6.050, 53.350), (6.100, 53.300), (6.170, 53.285),
                   (6.250, 53.310), (6.290, 53.360), (6.300, 53.430)],
    # The Dollard, which the sea started eating from 1277 on (here before the 1362 flood)
    "dollard": [(7.040, 53.320), (7.010, 53.265), (7.050, 53.215), (7.120, 53.200),
                (7.200, 53.215), (7.260, 53.250), (7.260, 53.320)],
    # Zeeland: the Sloe kept Walcheren an island until the railway dam of 1871; it runs on
    # through the Veerse Gat (dammed 1961), which the land data shows as closed
    "sloe": [(3.680, 51.630), (3.720, 51.630), (3.732, 51.500), (3.748, 51.470), (3.742, 51.425),
             (3.700, 51.425), (3.708, 51.470), (3.695, 51.500)],
}
# The Flemish coast. The Zwin was a tidal inlet from Knokke and Cadzand to Damme and Sluis, Bruges' sea gate.
HIST_WATER["zwin"] = [(3.351, 51.376), (3.331, 51.330), (3.306, 51.290), (3.276, 51.255), (3.300, 51.246),
                      (3.334, 51.288), (3.359, 51.330), (3.380, 51.376)]
# Land of 1350 that the sea took later: Saeftinghe (lost 1570s) and Reimerswaal (lost 1530). They tie the
# Waasland and Zeeuws-Vlaanderen to the Brabant side of the Scheldt.
LAND_ADD = {
    "saeftinghe": [(4.080, 51.335), (4.170, 51.325), (4.255, 51.330), (4.290, 51.365), (4.262, 51.402),
                   (4.185, 51.418), (4.100, 51.395), (4.070, 51.365)],
    "reimerswaal": [(3.930, 51.435), (4.020, 51.425), (4.110, 51.440), (4.120, 51.470), (4.050, 51.482),
                    (3.960, 51.470)],
}
# Rivers that Natural Earth leaves out (lon, lat): the Leie (Lys), the Dender
EXTRA_RIVERS = {
    "leie": [(2.880, 50.690), (3.000, 50.730), (3.120, 50.800), (3.265, 50.828), (3.380, 50.880), (3.530, 50.980),
             (3.620, 51.020), (3.715, 51.052)],
    "dender": [(3.780, 50.620), (3.850, 50.720), (3.900, 50.800), (3.960, 50.900), (4.040, 50.935), (4.090, 51.030)],
}
def smooth(c, rounds=3):
    # Chaikin corner cutting, so the hand-drawn outlines look like real shores
    for _ in range(rounds):
        c = [q for a, b in zip(c, c[1:] + c[:1]) for q in ((0.75*a[0]+0.25*b[0], 0.75*a[1]+0.25*b[1]),
                                                       (0.25*a[0]+0.75*b[0], 0.25*a[1]+0.75*b[1]))]
    return Polygon(c)
hist = [smooth(c) for c in HIST_WATER.values()]
addland = unary_union([smooth(c) for c in LAND_ADD.values()])
# Islands in the Zuiderzee that disappeared into the Noordoostpolder (1942)
ISLANDS = [Point(5.598, 52.662).buffer(0.010), Polygon([(5.755, 52.670), (5.775, 52.660), (5.795, 52.615),
           (5.780, 52.612), (5.760, 52.655)])]  # Urk, Schokland
water = unary_union(lakes + flevo + [afsluitdijk] + hist)
land = land.difference(water).union(unary_union(ISLANDS)).union(addland)
assert all(Polygon(c).is_valid for c in list(HIST_WATER.values()) + list(LAND_ADD.values()))
# Drop leftover bits of the dike floating in the Zuiderzee
from shapely.geometry import MultiPolygon
dike_area = box(5.05, 52.93, 5.36, 53.09)
land = MultiPolygon([g for g in getattr(land, 'geoms', [land])
                     if g.geom_type == 'Polygon' and not dike_area.contains(g.representative_point())])
land_ll = land   # lon/lat, used for the sea distances
# Great Britain, Ireland and their islands are the land masses that do not reach the continent
isles_ll = unary_union([g for g in getattr(land, 'geoms', [land]) if g.bounds[2] < 2.2 and g.bounds[1] > 49.8 and g.bounds[3] < 61.5 and g.bounds[0] > -11.2])
land = P(land).intersection(BIG)
nl = unary_union([shape(f['geometry']).buffer(0).intersection(GEO) for f in load('ne_10m_admin_0_countries') if f['properties']['ADMIN']=='Netherlands'])
be = unary_union([shape(f['geometry']).buffer(0) for f in adm1 if f['properties'].get('admin')=='Belgium'
                  and f['properties']['name'] in ('Antwerp','Limburg','Brussels','Flemish Brabant','Walloon Brabant')])
# Flanders, Hainaut and a strip of the German side (Cleves, Julich) join the playable land, trimmed to the seeds' reach
def adm(name, admin): return unary_union([shape(f['geometry']).buffer(0).intersection(GEO) for f in adm1
                         if f['properties'].get('admin')==admin and f['properties']['name']==name])
flanders = unary_union([adm('West Flanders','Belgium'), adm('East Flanders','Belgium')])
hainaut = adm('Hainaut','Belgium').intersection(box(3.2, 50.42, 4.6, 51.0))
rhine_de = adm('Nordrhein-Westfalen','Germany').intersection(box(5.8, 50.6, 6.95, 52.0))
seed_pts = {m[0]: (float(m[1]), float(m[2])) for m in re.findall(r'(\w+):\s*\{ name: "[^"]+",\s*owner: "\w+",\s*x: (-?\d+),\s*y: (-?\d+)', open(TPL).read())}
# Provinces of the British Isles: the ones west of the Strait of Dover (their land is separate from the continent's)
ISLE_IDS = set(ISL.IDS)
# The new edge provinces (Cleves, Julich, Hainaut) may reach into land that was not on the old map, as a band along
# the old edge (it follows the border instead of drawing a straight or round cut) and not further than their seeds' reach
reach = unary_union([Point(seed_pts[i]).buffer(r) for i, r in (("cleves", 95), ("julich", 95), ("hainaut", 95))])
band = P(unary_union([nl, be, flanders])).buffer(52)
outer = P(unary_union([hainaut, rhine_de])).intersection(reach).intersection(band)
play = P(unary_union([nl, be, flanders, addland]).difference(water)).union(outer.difference(P(water))).buffer(0.8).buffer(-0.8).intersection(land.buffer(0.3))
play_old = play   # the play area of the 39 province map: those provinces keep exactly their old shapes
# The bigger map adds land around it, up to a wobbly edge around all the seeds, always inside the real coastline
isles_land = P(isles_ll).intersection(BIG)
cont_land = land.difference(isles_land.buffer(0.5)).buffer(0)
isle_seeds = [seed_pts[i] for i in seed_pts if i in ISLE_IDS]
cont_seeds = [seed_pts[i] for i in seed_pts if i not in ISLE_IDS]
HULL_C = MultiPoint(cont_seeds).convex_hull.buffer(30)
HULL_C = shapely.transform(HULL_C.segmentize(4), lambda a: warp(a, 2.0)).buffer(0)
HULL_I = MultiPoint(isle_seeds).convex_hull.buffer(85)
HULL_I = shapely.transform(HULL_I.segmentize(4), lambda a: warp(a, 2.0)).buffer(0)
play = play_old.union(HULL_C.intersection(cont_land.buffer(0.3))).buffer(0.8).buffer(-0.8).intersection(land.buffer(0.3))
ISLES_LAND, _ = ISL.load_isles_land(G, P)
ISLE_CELLS, _unassigned = ISL.cells(G, P, ISLES_LAND)
assert not _unassigned, _unassigned
rivers = P(unary_union([shape(f['geometry']).intersection(GEO) for f in load('ne_10m_rivers_lake_centerlines')
    if f['properties'].get('name') in ('IJssel','Nederrijn','Lek','Rhine','Waal','Schelde','Maas','Lippe','Ruhr','Ems','Sambre','Mosel','Moselle','Meuse','Scheldt','Rhein') and shape(f['geometry']).intersects(GEO)]
    + [LineString(c) for c in EXTRA_RIVERS.values()])).intersection(BIG)
src = open(TPL).read()
seeds = {m[0]: (float(m[1]), float(m[2])) for m in re.findall(r'(\w+):\s*\{ name: "[^"]+",\s*owner: "\w+",\s*x: (-?\d+),\s*y: (-?\d+)', src)}
ids = list(seeds); assert len(ids) >= 20, len(ids)
OLD_IDS = ["alkmaar", "haarlem", "amsterdam", "leiden", "delft", "dordrecht", "middelburg", "utrecht", "amersfoort", "zwolle",
           "deventer", "drenthe", "twente", "harderwijk", "zutphen", "arnhem", "tiel", "nijmegen", "venlo", "roermond",
           "hertogenbosch", "breda", "bergen", "eindhoven", "antwerp", "brussels", "leuven", "ghent", "bruges", "ypres",
           "kortrijk", "hulst", "cleves", "julich", "hainaut", "friesland", "groningen", "hasselt", "maastricht"]
assert all(i in seeds for i in OLD_IDS)
# 1. The old provinces: exactly the old partition of the old play area (straight Voronoi lines, as before)
cells = {}
vor_old = shapely.voronoi_polygons(MultiPoint([seeds[i] for i in OLD_IDS]), extend_to=BIG.buffer(300))
for poly in vor_old.geoms:
    for i in OLD_IDS:
        if poly.contains(Point(seeds[i])): cells[i] = poly.intersection(play_old).buffer(0)
assert len(cells) == len(OLD_IDS)
# 2. The new land: split between all seeds by a Voronoi diagram that bends more the further it lies from the old map
#    (no change at the old edge, so old and new borders meet cleanly)
def taper_warp(a):
    d = shapely.distance(shapely.points(a), play_old)
    k = np.clip((d - 4) / 50.0, 0, 1)[:, None]
    return a + (warp(a) - a) * k
newland = play.difference(play_old.buffer(0.05)).buffer(0)
isle_ids = [i for i in ids if i in ISLE_IDS]; cont_ids = [i for i in ids if i not in ISLE_IDS]
for group, region in ((cont_ids, newland.difference(isles_land.buffer(0.5)).buffer(0)),):
    vor = shapely.voronoi_polygons(MultiPoint([seeds[i] for i in group]), extend_to=BIG.buffer(300))
    for poly in vor.geoms:
        wp = shapely.transform(poly.segmentize(4), taper_warp).buffer(0)
        for i in group:
            if wp.contains(Point(seeds[i])):
                piece = wp.intersection(region).buffer(0)
                cells[i] = piece if i not in cells else cells[i].union(piece).buffer(0.3).buffer(-0.3)
cells.update(ISLE_CELLS)
assert len(cells) == len(ids), (len(cells), len(ids))
# Coast and islands next to the playable land belong to the nearest province too, so no land is left unassigned
_taken = unary_union(list(cells.values())).buffer(0.2)
_left = land.difference(_taken).intersection(_taken.buffer(40)).buffer(0)
for part in getattr(_left, 'geoms', [_left]):
    if part.area < 1.5: continue
    near = min(cells, key=lambda k: part.distance(cells[k]))
    if part.distance(cells[near]) < 45 and near not in ISLE_IDS and part.area < 4000:
        cells[near] = cells[near].union(part).buffer(0.2).buffer(-0.2)
# every province must be one piece of land: drop crumbs
for i in ids:
    if cells[i].geom_type == 'MultiPolygon':
        parts = sorted(cells[i].geoms, key=lambda g: -g.area)
        cells[i] = MultiPolygon([g for g in parts if g.area > (4 if i in ISLE_IDS else 40)] or parts[:1])
if os.environ.get("COAST"):
    sea_poly = BIG.difference(land).buffer(1.2)
    print("COAST", [i for i in ids if cells[i].boundary.intersection(sea_poly).length > 12])
if os.environ.get("AREAS"):
    ar = {i: cells[i].area for i in ids}
    avg = sum(ar[i] for i in OLD_IDS) / len(OLD_IDS)
    print("AREAS avg old", round(avg))
    for i in ids: print("AREA", i, "new" if i not in OLD_IDS else "old", round(ar[i] / avg, 2))
# Zeeuws-Vlaanderen south of the Western Scheldt was Flemish: it goes from Middelburg's cell to Hulst's
zv = P(box(3.3, 51.2, 4.1, 51.405))
moved = cells['middelburg'].intersection(zv)
cells['middelburg'] = cells['middelburg'].difference(zv).buffer(0)
cells['hulst'] = cells['hulst'].union(moved).buffer(0)
def path(g, closed=True, tol=0.4):
    g = g.simplify(tol); out = []
    def walk(p):
        if p.geom_type == 'Polygon':
            if p.area < 2: return
            for r in [p.exterior, *[i for i in p.interiors if Polygon(i).area > 4]]:
                out.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in r.coords[:-1]) + "Z")
        elif p.geom_type == 'LineString':
            out.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in p.coords))
        elif hasattr(p, 'geoms'):
            for q in p.geoms: walk(q)
    walk(g); return "".join(out)
# Voronoi edges that only meet across open water and should not count as a land border
NO_BORDER = {('ghent', 'middelburg')}
borders = []
border_lines = {}
for a in range(len(ids)):
    for b in range(a+1, len(ids)):
        A, Bc = ids[a], ids[b]
        if cells[A].distance(cells[Bc]) > 1: continue
        line = cells[A].boundary.intersection(cells[Bc].buffer(0.6))
        L = 0 if line.is_empty else line.length
        if L >= 4: border_lines[f"{A}|{Bc}"] = path(line)
        if L < 15 or (A, Bc) in NO_BORDER: continue
        near = line.intersection(rivers.buffer(7)).length
        cross = LineString([seeds[A], seeds[Bc]]).intersects(rivers)
        river = (near / L > 0.4) or (cross and near / L > 0.15)
        borders.append((A, Bc, river)); print(A, Bc, round(L), 'RIVER' if river else '')
# Neighbours that only meet across the Western Scheldt (a ferry crossing, counted as a river border)
for pair in (('hulst', 'middelburg'),):
    if not any(b[:2] == pair for b in borders): borders.append((*pair, True)); print(*pair, 'FERRY RIVER')
# Islands that touch no other province are tied to their nearest neighbours by a ferry (counted as a river border)
_linked = {x for b in borders for x in b[:2]}
for i in ids:
    if i in _linked: continue
    near = sorted((j for j in ids if j != i), key=lambda j: cells[i].distance(cells[j]))[:2]
    for j in near:
        a, b = sorted((i, j)); borders.append((a, b, True)); print(a, b, 'FERRY ISLAND')
# Sea distances (km along open water) between every pair of coastal provinces, for the port system.
# Dijkstra over a water grid of 0.02 degrees; a province connects to the sea at the water cell nearest to its seed.
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
coastal = re.findall(r'"(\w+)"', re.search(r'const COASTAL = \[(.*?)\];', src, re.S).group(1))
STEP = 0.02
lons = np.arange(-11.0, 9.6, STEP); lats = np.arange(49.4, 59.2, STEP)
LON, LAT = np.meshgrid(lons, lats)
is_land = shapely.contains_xy(land_ll.buffer(0), LON, LAT)
ny, nx = is_land.shape
kmx = lambda lat: STEP * 111.3 * np.cos(np.radians(lat))
kmy = STEP * 111.3
idx = lambda j, i: j * nx + i
rows, cols, w = [], [], []
water = ~is_land
J, I = np.meshgrid(np.arange(ny), np.arange(nx), indexing='ij')
for dj, di in ((0, 1), (1, 0), (1, 1), (1, -1)):
    j0, i0 = J[:ny - dj, :], I[:ny - dj, :]
    if di >= 0: sel = (I[:ny - dj] + di) < nx
    else: sel = (I[:ny - dj] + di) >= 0
    j1, i1 = j0 + dj, np.clip(i0 + di, 0, nx - 1)
    ok = sel & water[j0, i0] & water[j1, i1]
    if dj and di: ok &= ~(is_land[j0, i1] & is_land[j1, i0])   # no slipping between two land corners
    jj0, ii0, jj1, ii1 = j0[ok], i0[ok], j1[ok], i1[ok]
    d = np.hypot(di * kmx(lats[jj0]), dj * kmy)
    a_, b_ = jj0 * nx + ii0, jj1 * nx + ii1
    rows += [a_, b_]; cols += [b_, a_]; w += [d, d]
rows, cols, w = [np.concatenate(rows)], [np.concatenate(cols)], [np.concatenate(w)]
N0 = ny * nx
water_ij = None
from scipy.ndimage import label
comp, ncomp = label(~is_land, structure=np.ones((3, 3)))
sea_comp = np.bincount(comp[comp > 0]).argmax()   # the open sea, not an inland lake
water_ij = np.argwhere(comp == sea_comp)
# Each province reaches the sea at every water cell within 15 km of its nearest one (a coastal town on a bay or
# a river can use either side), paying the distance over land. Separate "leave" and "arrive" nodes per province,
# so a route can never cut across a province.
nco = len(coastal)
extra_r, extra_c, extra_w = [], [], []
for k, pid in enumerate(coastal):
    lon, lat = (seed_pts[pid][0] + 595) / 150, (11748 - seed_pts[pid][1]) / 220
    d = np.hypot((lons[water_ij[:, 1]] - lon) * 111.3 * np.cos(np.radians(lat)), (lats[water_ij[:, 0]] - lat) * 111.3)
    for n in np.where(d <= d.min() + 15)[0]:
        node = idx(*water_ij[n])
        extra_r += [N0 + k, node]; extra_c += [node, N0 + nco + k]; extra_w += [float(d[n]), float(d[n])]
rows = np.concatenate([rows[0], extra_r]); cols = np.concatenate([cols[0], extra_c]); w = np.concatenate([w[0], extra_w])
graph = coo_matrix((w, (rows, cols)), shape=(N0 + 2 * nco, N0 + 2 * nco)).tocsr()
dist, pred = dijkstra(graph, directed=True, indices=[N0 + k for k in range(nco)], return_predecessors=True)
sea_km = {a: {} for a in coastal}
for ia, a in enumerate(coastal):
    for ib, b in enumerate(coastal):
        if a == b: continue
        d = dist[ia][N0 + nco + ib]
        if np.isfinite(d): sea_km[a][b] = int(round(d))
# The route a fleet takes: the water cells of the shortest path, simplified, between the two provinces' markers
sea_path = {}
def _unit(lon, lat): return [round(lon * 150 - 595, 1), round(11748 - lat * 220, 1)]
for ia, a in enumerate(coastal):
    for ib, b in enumerate(coastal):
        if not a < b or b not in sea_km[a]: continue
        node, chain = N0 + nco + ib, []
        while node != N0 + ia and node >= 0:
            if node < N0: chain.append(node)
            node = pred[ia][node]
        chain.reverse()
        pts = [tuple(seed_pts[a])] + [tuple(_unit(lons[n % nx], lats[n // nx])) for n in chain] + [tuple(seed_pts[b])]
        line = LineString(pts).simplify(3.5)
        sea_path[a + "|" + b] = [[round(x), round(y)] for x, y in line.coords]
print("sea paths", len(sea_path), "avg points", round(sum(len(v) for v in sea_path.values()) / max(1, len(sea_path)), 1))
print("sea km", {a: len(v) for a, v in sea_km.items()})
x0, y0, x1, y1 = unary_union(list(cells.values())).bounds
M = 300   # grey margin around the playable map
vb = f"{x0-M:.0f} {y0-M:.0f} {x1-x0+2*M:.0f} {y1-y0+2*M:.0f}"
print("viewBox", vb, "borders", len(borders))
rows = ",\n".join('  ["%s","%s"%s]' % (a, b, ', true' if r else '') for a, b, r in borders)
subs = {"__PLAYTEST__": "true" if os.environ.get("PLAYTEST") else "false", "__VIEWBOX__": vb, "__BORDERS__": rows,
        "__TERRITORIES__": json.dumps({i: path(cells[i]) for i in ids}),
        "__BORDER_LINES__": json.dumps(border_lines),
        "__SEA_KM__": json.dumps(sea_km),
        "__SEA_PATH__": json.dumps(sea_path, separators=(",", ":")),
        "__MAP_SHAPES__": json.dumps({"land": path(land, tol=0.6), "rivers": path(rivers, tol=0.5)}),
        "__ICONS__": open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons.js"), encoding="utf-8").read()}
for k, v in subs.items():
    assert src.count(k) >= 1, k; src = src.replace(k, v)
if os.environ.get("PLAYTEST"):
    src = src.replace("<title>Lords of the Low Countries</title>", "<title>Lords of the Low Countries: British Isles (playtest)</title>")
    src = src.replace('og:url" content="https://icespiked123132.github.io/LordsOfTheLowcountries/"', 'og:url" content="https://icespiked123132.github.io/LordsOfTheLowCountries/isles.html"')
open(OUT, 'w').write(src)
