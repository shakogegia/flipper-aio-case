"""Check the exported parts: solid meshes, lid/floor/button fit, screw path, module clearance. Exits 1 on failure."""
import sys, numpy as np, trimesh
from pathlib import Path
from shapely.geometry import Point
S = Path(__file__).resolve().parent.parent / "print/stl"
L = {n: trimesh.load(S / f"{n}.stl") for n in ("bottom","bottom_labels","lid","lid_labels","rxtx_button","slide_button")}
bad = []
def ok(name, cond, info=""):
    print("ok  " if cond else "FAIL", name, info); cond or bad.append(name)
vol = lambda a, b: abs(trimesh.boolean.intersection([a, b], engine="manifold").volume)
for n, m in L.items(): ok(f"{n} watertight", m.is_watertight, f"size {m.extents.round(2)}, {m.volume/1000:.2f} cm3, {m.body_count} bodies")
for n in ("bottom", "lid"): ok(f"{n} is one body", L[n].body_count == 1)
for n in ("bottom", "lid"): ok(f"{n} labels don't overlap", vol(L[n], L[n+"_labels"]) < .05, f"{vol(L[n], L[n+'_labels']):.3f} mm3")
lid = L["lid"].copy(); lid.apply_transform([[1,0,0,0],[0,-1,0,45.4],[0,0,-1,11.6],[0,0,0,1]])
ok("closed halves don't collide", vol(lid, L["bottom"]) < .5, f"{vol(lid, L['bottom']):.3f} mm3")
HOLES = [(5.65,6.65),(77.15,6.65),(77.15,36.75),(5.65,36.75)]
for x, y in HOLES:
    for length in (10, 12):  # screw core under the head: 2.4 mm, so it also passes the self-tapping hole
        c = trimesh.creation.cylinder(radius=1.2, height=length, transform=trimesh.transformations.translation_matrix([x, y, 11.6 - length/2]))
        ok(f"M3x{length} path at {x},{y}", vol(c, L["bottom"]) + vol(c, lid) < .01)
def section(m, z):
    p, T = m.section(plane_origin=[0,0,z], plane_normal=[0,0,1]).to_2D(to_2D=np.array([[1,0,0,0],[0,1,0,0],[0,0,1,-z],[0,0,0,1.]])); return p.polygons_full
polys = section(L["bottom"], 3.5)
from shapely.ops import unary_union
solid = unary_union(polys)
for x, y in HOLES:
    ring = min((Point(x,y).distance(Point(p)) for p in solid.exterior.coords), default=0) if solid.geom_type == "Polygon" else None
    d = [Point(x,y).buffer(r, 128).boundary.difference(solid).length for r in (2.6,)]
    ok(f"plastic all round the hole at {x},{y}", d[0] < .1, f"missing {d[0]:.2f} mm of a 5.2 mm circle")
# Radio modules measured from board photos: (hole, distance from the hole centre, direction to the module)
for (x, y), dist, (dx, dy), name in (((5.65,36.75), 2.75, (1,-.33), "NRF24"), ((77.15,36.75), 3.6, (-1,-1), "CC1101")):
    u = np.array([dx, dy]) / np.hypot(dx, dy); p = Point(x + u[0]*dist, y + u[1]*dist)
    ok(f"post clear of {name}", not solid.contains(p), f"gap {solid.distance(p):.2f} mm")
for z in (3.0,): pass
b = L["rxtx_button"].copy(); b.apply_translation([37.05-3.4, 25.55-5.4, 1.0-1.85])
for s in (-1, 0, 1):
    c = b.copy(); c.apply_translation([0, s, 0]); ok(f"RX/TX button moves freely at {s:+} mm", vol(c, L["bottom"]) < .05, f"{vol(c, L['bottom']):.3f}")
print("RX/TX knob stands out", round(-1.2 - b.bounds[0][2], 2), "mm")
sys.exit(1 if bad else 0)
