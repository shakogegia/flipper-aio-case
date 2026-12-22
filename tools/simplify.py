"""Merge slivers under 0.004 mm so float32 STLs stay watertight. usage: simplify.py in.off out.stl"""
import sys, numpy as np, trimesh, manifold3d as md
a = trimesh.load(sys.argv[1], process=False); a.merge_vertices(digits_vertex=9)
m = md.Manifold(md.Mesh64(vert_properties=np.asarray(a.vertices, np.float64), tri_verts=np.asarray(a.faces, np.uint64)))
assert m.status() == md.Error.NoError, m.status()
s = m.simplify(0.004).to_mesh64()
o = trimesh.Trimesh(s.vert_properties[:, :3], s.tri_verts); o.export(sys.argv[2])
r = trimesh.load(sys.argv[2])
assert r.is_watertight and abs(r.volume - m.volume()) < 0.5, (r.is_watertight, r.volume, m.volume())
print(f"{sys.argv[2].split('/')[-1]}: {len(a.faces)} -> {len(r.faces)} triangles, watertight")
