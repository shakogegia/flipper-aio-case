"""Write a multi-plate Bambu Studio project 3MF: several objects, each made of parts pinned to filament slots,
each placed on a numbered plate at a given bed position (A1, 0.20mm Standard).
A name ending in "+support" prints with supports and a brim.
usage: make_project_3mf.py out.3mf "Object name@plate@x,y" part=a.stl:filament [part=b.stl:filament ...] "Next@2@128,60" ...
An object's parts keep their shared coordinates; the object's bounding-box centre lands on (x, y) of its plate, min z 0."""
import json, os, sys, uuid, zipfile, numpy as np, trimesh
from xml.sax.saxutils import quoteattr

BED_CENTRE = (128.0, 128.0)
CORE = 'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"'
RELS = "http://schemas.openxmlformats.org/package/2006/relationships"
MODEL_REL = "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"
OBJECTS = "3D/Objects/object_1.model"
IDENTITY = "1 0 0 0 1 0 0 0 1 0 0 0"
SYS = os.path.expanduser("~/Library/Application Support/BambuStudio/system/BBL")
APP_VERSION = "02.08.04.61"
PRINTER, PROCESS = "Bambu Lab A1 0.4 nozzle", "0.20mm Standard @BBL A1"
# slot 1: eSUN matte PLA cream white (no Bambu preset, so Generic PLA); slot 2: Bambu PLA Matte orange
FILAMENTS = ["Generic PLA @BBL A1", "Bambu PLA Matte @BBL A1"]
COLOURS = ["#F1E9DA", "#F99963"]
PRESET_ONLY = {"name", "inherits", "from", "setting_id", "instantiation", "type", "description", "include", "compatible_printers", "compatible_printers_condition", "compatible_prints", "compatible_prints_condition", "filament_id", "version"}

def load(kind, name):
    """One preset file with its `include` templates folded in (the A1's start/change/end G-code live in templates)."""
    j = json.load(open(f"{SYS}/{kind}/{name}.json"))
    inc = {}
    for t in j.get("include", []):
        inc.update({k: v for k, v in json.load(open(f"{SYS}/{kind}/{t}.json")).items() if k not in ("name", "instantiation")})
    return {**inc, **j}

def chain(kind, name):
    j = load(kind, name); merged = dict(j)
    while j.get("inherits"):
        j = load(kind, j["inherits"])
        merged = {**j, **merged}
    return merged

def project_settings(n):
    """Flattened printer + process + n filament slots; Bambu Studio fills any key not given with its default."""
    m, p = chain("machine", PRINTER), chain("process", PROCESS)
    fs = [chain("filament", name) for name in FILAMENTS[:n]]
    cfg = {k: v for src in (m, p) for k, v in src.items() if k not in PRESET_ONLY}
    for k in set().union(*fs) - PRESET_ONLY:
        vals = [f.get(k) for f in fs]
        ref = next(v for v in vals if v is not None)
        # A key only one preset sets: reuse its value for the other slot.
        cfg[k] = sum((v if v is not None else ref for v in vals), []) if isinstance(ref, list) else ref
    cfg.update(name="project_settings", **{"from": "project"}, version=APP_VERSION,
               printer_settings_id=PRINTER, print_settings_id=PROCESS, filament_settings_id=FILAMENTS[:n],
               filament_ids=[f["filament_id"] for f in fs], filament_self_index=[str(i + 1) for i in range(n)],
               filament_colour=COLOURS[:n], filament_map=["1"] * n,
               inherits_group=[""] * (n + 2), different_settings_to_system=[""] * (n + 2))
    return cfg


# Bambu lays plates out in a grid with a gap of 1/5 bed width between them (PartPlate LOGICAL_PART_PLATE_GAP).
BED = 256.0
STRIDE = BED * 1.2

def plate_origin(plate, n_plates):
    cols = max(1, int(np.ceil(np.sqrt(n_plates))))
    i = plate - 1
    return np.array([(i % cols) * STRIDE, -(i // cols) * STRIDE])

out, args = sys.argv[1], sys.argv[2:]
objects = []
for a in args:
    if "@" in a and "=" not in a:
        oname, plate, xy = a.split("@")
        objects.append(dict(name=oname.removesuffix("+support"), support=oname.endswith("+support"), plate=int(plate), at=np.array([float(v) for v in xy.split(",")]), parts=[]))
    else:
        pname, rest = a.split("=", 1)
        path, filament = rest.rsplit(":", 1)
        m = trimesh.load(path); m.merge_vertices()
        objects[-1]["parts"].append((pname, m, int(filament)))
n_plates = max(o["plate"] for o in objects)
uid = lambda: str(uuid.uuid4())

def mesh_xml(m, shift):
    v = m.vertices + shift
    verts = "".join(f'<vertex x="{a:.6f}" y="{b:.6f}" z="{c:.6f}"/>' for a, b, c in v)
    tris = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in m.faces)
    return f"<mesh><vertices>{verts}</vertices><triangles>{tris}</triangles></mesh>"

next_id = 1
mesh_objs, root_objs, items, cfg_objs, assemble = [], [], [], [], []
plates = {p: [] for p in range(1, n_plates + 1)}
for o in objects:
    lo = np.min([m.bounds[0] for _, m, _ in o["parts"]], axis=0); hi = np.max([m.bounds[1] for _, m, _ in o["parts"]], axis=0)
    shift = np.array([-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2]])
    pids = []
    for pname, m, f in o["parts"]:
        mesh_objs.append(f'<object id="{next_id}" p:UUID="{uid()}" type="model">{mesh_xml(m, shift)}</object>\n'); pids.append(next_id); next_id += 1
    oid = next_id; next_id += 1
    world = plate_origin(o["plate"], n_plates) + o["at"]
    t = f"1 0 0 0 1 0 0 0 1 {world[0]:.4f} {world[1]:.4f} 0"
    comps = "".join(f'<component p:path="/{OBJECTS}" objectid="{i}" p:UUID="{uid()}" transform="{IDENTITY}"/>' for i in pids)
    root_objs.append(f'<object id="{oid}" p:UUID="{uid()}" type="model"><components>{comps}</components></object>\n')
    items.append(f'<item objectid="{oid}" p:UUID="{uid()}" transform="{t}" printable="1"/>\n')
    cfg_objs.append(f'<object id="{oid}">\n<metadata key="name" value={quoteattr(o["name"])}/>\n<metadata key="extruder" value="{o["parts"][0][2]}"/>\n'
        + ('<metadata key="enable_support" value="1"/>\n<metadata key="brim_type" value="outer_only"/>\n' if o["support"] else "")
        + "".join(f'<part id="{i}" subtype="normal_part"><metadata key="name" value={quoteattr(pn)}/>'
                  '<metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>'
                  f'<metadata key="extruder" value="{f}"/>'
                  f'<mesh_stat face_count="{len(m.faces)}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/></part>\n'
                  for i, (pn, m, f) in zip(pids, o["parts"]))
        + "</object>\n")
    plates[o["plate"]].append(oid)
    assemble.append(f'<assemble_item object_id="{oid}" instance_id="0" transform="{t}" offset="0 0 0"/>\n')
    size = hi - lo
    print(f"object {oid} {o['name']!r} plate {o['plate']}: {len(pids)} part(s), size {np.round(size, 2).tolist()}, "
          f"x {o['at'][0]-size[0]/2:.1f}..{o['at'][0]+size[0]/2:.1f}, y {o['at'][1]-size[1]/2:.1f}..{o['at'][1]+size[1]/2:.1f} on the plate")

objects_model = (f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" {CORE}>\n'
    '<metadata name="BambuStudio:3mfVersion">1</metadata>\n<resources>\n' + "".join(mesh_objs) + "</resources>\n<build/>\n</model>\n")
title = " + ".join(o["name"] for o in objects)
root_model = (f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" {CORE}>\n'
    f'<metadata name="Application">BambuStudio-{APP_VERSION}</metadata>\n<metadata name="BambuStudio:3mfVersion">1</metadata>\n'
    f'<metadata name="Title">{title}</metadata>\n<resources>\n' + "".join(root_objs)
    + f'</resources>\n<build p:UUID="{uid()}">\n' + "".join(items) + "</build>\n</model>\n")
inst = lambda oid, k: f'<model_instance><metadata key="object_id" value="{oid}"/><metadata key="instance_id" value="0"/><metadata key="identify_id" value="{k}"/></model_instance>\n'
plate_xml = "".join(f'<plate>\n<metadata key="plater_id" value="{p}"/>\n<metadata key="plater_name" value=""/>\n<metadata key="locked" value="false"/>\n'
    + "".join(inst(oid, oid) for oid in oids) + "</plate>\n" for p, oids in plates.items())
settings = '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + "".join(cfg_objs) + plate_xml + "<assemble>\n" + "".join(assemble) + "</assemble>\n</config>\n"

content_types = ('<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
    '<Default Extension="png" ContentType="image/png"/><Default Extension="gcode" ContentType="text/x.gcode"/></Types>\n')
rels = lambda target: (f'<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="{RELS}">'
    f'<Relationship Target="/{target}" Id="rel-1" Type="{MODEL_REL}"/></Relationships>\n')
n_fil = max(f for o in objects for _, _, f in o["parts"])
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml", content_types)
    z.writestr("_rels/.rels", rels("3D/3dmodel.model"))
    z.writestr("3D/3dmodel.model", root_model)
    z.writestr("3D/_rels/3dmodel.model.rels", rels(OBJECTS))
    z.writestr(OBJECTS, objects_model)
    z.writestr("Metadata/model_settings.config", settings)
    z.writestr("Metadata/project_settings.config", json.dumps(project_settings(n_fil), indent=4))
print(f"{len(objects)} objects on {n_plates} plates, {n_fil} filaments; wrote {out}")
