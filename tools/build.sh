#!/bin/sh
# Export every part from model/case.scad and pack them into one Bambu Studio project.
set -e
D=$(cd "$(dirname "$0")/.." && pwd); S="$D/print/stl"; T="$D/tools/out"; mkdir -p "$S" "$T"
O=$(command -v openscad || echo /Applications/OpenSCAD.app/Contents/MacOS/OpenSCAD)
PY="uv run -q --no-project --with trimesh --with numpy --with scipy --with networkx --with manifold3d python -I"
for p in bottom bottom_labels lid lid_labels rxtx_button slide_button; do
    "$O" -q --backend=manifold --export-format off -D "part=\"$p\"" -o "$T/$p.off" "$D/model/case.scad"
    $PY "$D/tools/simplify.py" "$T/$p.off" "$S/$p.stl"
done
$PY "$D/tools/make_project_3mf.py" "$D/print/flipper-aio-case.3mf" \
    "Bottom@1@128,128" bottom="$S/bottom.stl":1 bottom_labels="$S/bottom_labels.stl":2 \
    "Lid@2@128,128" lid="$S/lid.stl":1 lid_labels="$S/lid_labels.stl":2 \
    "RX-TX button+support@3@118,128" rxtx_button="$S/rxtx_button.stl":2 \
    "Slide switch button+support@3@138,128" slide_button="$S/slide_button.stl":2
