"""Slice a multi-part, multi-plate Bambu 3MF on the A1 and report, per plate, time, grams per filament, support, and tool changes per layer.
usage: slice_mc.py file.3mf [out.3mf]                        # slice every plate with the 3MF's embedded project settings
       slice_mc.py file.3mf out.3mf "<process name>" N      # override: BBL A1 machine + process + N x Bambu PLA Basic
out.3mf defaults to tools/out/<name>_sliced.3mf. Exits non-zero if the slice fails or a plate other than 3 (the buttons) has support."""
import json, sys, os, subprocess, zipfile, re, collections
from pathlib import Path
SYS = os.path.expanduser("~/Library/Application Support/BambuStudio/system/BBL")
BAMBU = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
OUT = Path(__file__).resolve().parent / "out"
src = os.path.abspath(sys.argv[1])
out = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else str(OUT / (Path(src).stem + "_sliced.3mf"))
OUT.mkdir(exist_ok=True)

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
    merged.pop("inherits", None)
    return merged

override = []
if len(sys.argv) > 3:
    proc, n, t = sys.argv[3], int(sys.argv[4]), OUT / "slice_mc_profiles"
    t.mkdir(exist_ok=True)
    p = chain("process", proc); p["enable_support"] = "0"
    for k, v in (("m", chain("machine", "Bambu Lab A1 0.4 nozzle")), ("p", p), ("f", chain("filament", "Bambu PLA Basic @BBL A1"))):
        json.dump(v, open(f"{t}/{k}.json", "w"))
    override = ["--load-settings", f"{t}/m.json;{t}/p.json", "--load-filaments", ";".join([f"{t}/f.json"] * n)]
if os.path.exists(out):
    os.remove(out)
try:
    r = subprocess.run([BAMBU, "--slice", "0", *override, "--export-3mf", out, src], capture_output=True, text=True, timeout=300)
    tail = "\n".join(l for l in (r.stdout + r.stderr).splitlines() if "[trace]" not in l)[-1500:]
    rc = r.returncode
except subprocess.TimeoutExpired:
    subprocess.run(["pkill", "-f", src]); tail, rc = "no output for 300 s; killed", "timeout"
if not os.path.exists(out):
    print(f"SLICE FAILED (rc {rc}):\n{tail}")
    sys.exit(1)

z = zipfile.ZipFile(out)
plates = sorted(int(m.group(1)) for n in z.namelist() if (m := re.fullmatch(r"Metadata/plate_(\d+)\.gcode", n)))
supported = []
for pl in plates:
    print(f"=== plate {pl}")
    g = z.read(f"Metadata/plate_{pl}.gcode").decode(errors="ignore")
    head = g[:10000]
    for k in ["model printing time", "total estimated time", "total filament weight", "total filament length", "total layer number", "filament: "]:
        mm = re.search(r";\s*" + k + r"[^\n]*", head, re.I); print(mm.group(0).strip("; ") if mm else f"{k}: n/a")
    for k in ["filament used [g]", "filament used [mm]", "total filament change", "filament change times", "total filament used [g]"]:
        for mm in re.finditer(r"^;\s*" + re.escape(k) + r"[^\n]*", g, re.I | re.M): print(mm.group(0).strip("; "))
    cfg = g[g.find("CONFIG_BLOCK_START"):]
    for k in ["printer_settings_id", "print_settings_id", "filament_settings_id", "layer_height", "initial_layer_print_height", "enable_support", "enable_prime_tower", "filament_colour"]:
        mm = re.search(r"; " + k + r" = [^\n]*", cfg); print(mm.group(0) if mm else k + " n/a")
    n_support = len(re.findall(r";\s*FEATURE: Support\b", g))
    print("support features:", n_support, "| prime tower features:", len(re.findall(r";\s*FEATURE: Prime tower", g)))
    if n_support: supported.append(pl)

    layer, z_of, per_layer = 0, {0: "start"}, collections.defaultdict(collections.Counter)
    for line in g.splitlines():
        if line.startswith("; CHANGE_LAYER"):
            layer += 1
        elif line.startswith("; Z_HEIGHT:") and layer not in z_of:
            z_of[layer] = line.split(":", 1)[1].strip()
        elif line.startswith("M620 S"):
            per_layer[layer]["M620 S" + line[6:].split()[0]] += 1
        elif re.match(r"^T\d+\b", line):
            per_layer[layer][line.split()[0]] += 1
    print("tool-change commands per layer (layer 0 = start gcode before layer 1):")
    for L in sorted(per_layer):
        print(f"  layer {L} (z {z_of.get(L, '?')}): {dict(per_layer[L])}")
    real = sorted(L for L in per_layer if L > 0 and any(k.startswith("T") and k != "T255" for k in per_layer[L]))
    print("layers total:", layer, "| layers >= 1 with T<n> commands:", real)
ms = z.read("Metadata/model_settings.config").decode()
print("sliced 3MF parts:", re.findall(r'<part id="(\d+)"[^>]*>\s*<metadata key="name" value="([^"]*)"/>', ms),
      "extruder metadata:", re.findall(r'key="extruder" value="(\d+)"', ms))
print("plates sliced:", plates, "| plates with support:", supported)
print("output:", out)
sys.exit(1 if set(supported) - {3} or not plates else 0)
