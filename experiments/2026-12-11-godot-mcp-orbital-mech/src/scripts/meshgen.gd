class_name MeshGen
extends RefCounted
## Procedural geometry: chamfered (beveled) armor plates, sculpted rocks, terraced mesas.

static var _cache := {}

static func _poly(st: SurfaceTool, pts: Array) -> void:
	var c := Vector3.ZERO
	for p in pts: c += p
	c /= pts.size()
	var p0: Vector3 = pts[0]; var p1: Vector3 = pts[1]; var p2: Vector3 = pts[2]
	var n: Vector3 = (p1 - p0).cross(p2 - p0)
	if n.length() < 1e-6:
		var p3: Vector3 = pts[3 % pts.size()]
		n = (p2 - p1).cross(p3 - p1)
	n = n.normalized()
	var flip: bool = n.dot(c) < 0.0
	if flip: n = -n
	for i in range(1, pts.size() - 1):
		var a: Vector3 = pts[0]
		var b: Vector3 = pts[i]
		var d: Vector3 = pts[i + 1]
		if flip:
			var t: Vector3 = b; b = d; d = t
		for v in [a, d, b]:
			st.set_normal(n)
			st.set_uv(Vector2(v.x + v.z, v.y))
			st.add_vertex(v)

static func _tri(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, ref: Vector3) -> void:
	var raw := (b - a).cross(c - a)
	if raw.length() < 1e-7: return
	var out := raw.dot(ref) > 0.0
	var nn := raw.normalized() * (1.0 if out else -1.0)
	var order := [a, c, b] if out else [a, b, c]
	for v in order:
		st.set_normal(nn); st.set_uv(Vector2(v.x + v.z, v.y)); st.add_vertex(v)

## Box with all 12 edges chamfered. taper scales the +Y face (x,z). skew shifts +Y face along z.
static func chamfer_box(size: Vector3, bevel: float, taper := Vector2(1, 1), skew := 0.0) -> ArrayMesh:
	var key := "cb%s%s%s%s" % [size, bevel, taper, skew]
	if _cache.has(key): return _cache[key]
	var a := size.x * 0.5; var b := size.y * 0.5; var c := size.z * 0.5
	var r := minf(bevel, minf(a, minf(b, c)) * 0.9)
	var P := func(sx: int, sy: int, sz: int, axis: int) -> Vector3:
		var v: Vector3
		if axis == 0: v = Vector3(sx * a, sy * (b - r), sz * (c - r))
		elif axis == 1: v = Vector3(sx * (a - r), sy * b, sz * (c - r))
		else: v = Vector3(sx * (a - r), sy * (b - r), sz * c)
		var k := (v.y / b) * 0.5 + 0.5
		v.x *= lerpf(1.0, taper.x, k)
		v.z *= lerpf(1.0, taper.y, k)
		v.z += skew * k
		return v
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var S := [-1, 1]
	# main faces
	for s in S:
		_poly(st, [P.call(s, -1, -1, 0), P.call(s, 1, -1, 0), P.call(s, 1, 1, 0), P.call(s, -1, 1, 0)])
		_poly(st, [P.call(-1, s, -1, 1), P.call(1, s, -1, 1), P.call(1, s, 1, 1), P.call(-1, s, 1, 1)])
		_poly(st, [P.call(-1, -1, s, 2), P.call(1, -1, s, 2), P.call(1, 1, s, 2), P.call(-1, 1, s, 2)])
	# edge faces
	for s1 in S:
		for s2 in S:
			# edges along z (x=s1, y=s2): between X-face and Y-face pts
			_poly(st, [P.call(s1, s2, -1, 0), P.call(s1, s2, 1, 0), P.call(s1, s2, 1, 1), P.call(s1, s2, -1, 1)])
			# edges along x (y=s1, z=s2): Y-face and Z-face
			_poly(st, [P.call(-1, s1, s2, 1), P.call(1, s1, s2, 1), P.call(1, s1, s2, 2), P.call(-1, s1, s2, 2)])
			# edges along y (x=s1, z=s2): X-face and Z-face
			_poly(st, [P.call(s1, -1, s2, 0), P.call(s1, 1, s2, 0), P.call(s1, 1, s2, 2), P.call(s1, -1, s2, 2)])
	# corners
	for sx in S:
		for sy in S:
			for sz in S:
				_poly(st, [P.call(sx, sy, sz, 0), P.call(sx, sy, sz, 1), P.call(sx, sy, sz, 2)])
	var m := st.commit()
	_cache[key] = m
	return m

## Noise-displaced low-poly boulder with flat facets.
static func rock(seed_: int, detail := 2) -> ArrayMesh:
	var key := "rock%d" % seed_
	if _cache.has(key): return _cache[key]
	var n := FastNoiseLite.new(); n.seed = seed_; n.frequency = 1.3; n.fractal_octaves = 3
	var sm := SphereMesh.new(); sm.radius = 1.0; sm.height = 2.0; sm.radial_segments = 8 + detail * 2; sm.rings = 5 + detail
	var arr := sm.get_mesh_arrays()
	var verts: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var idx: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var disp := PackedVector3Array(); disp.resize(verts.size())
	for i in verts.size():
		var v := verts[i]
		var d := 1.0 + n.get_noise_3dv(v * 1.0) * 0.45
		var w := v * d
		w.y = w.y * 0.75 if w.y > 0 else w.y * 0.35   # flat bottom, squat
		# crisp planar cuts
		w.y = minf(w.y, 0.55 + n.get_noise_2d(v.x * 3.0, v.z * 3.0) * 0.1)
		disp[i] = w
	st.set_smooth_group(-1)
	for t in range(0, idx.size(), 3):
		var a := disp[idx[t]]; var b := disp[idx[t + 1]]; var c := disp[idx[t + 2]]
		_tri(st, a, b, c, (a + b + c) / 3.0)
	var m := st.commit()
	_cache[key] = m
	return m

## Terraced mesa / butte: stacked ledges with eroded noisy outline.
static func mesa(seed_: int, radius: float, height: float, tiers: int, segs := 28) -> ArrayMesh:
	var n := FastNoiseLite.new(); n.seed = seed_; n.frequency = 0.9; n.fractal_octaves = 3
	var rings := []
	var steps := tiers * 4 + 1
	for j in steps + 1:
		var k := float(j) / steps
		var tier := floori(k * tiers)
		var fr := k * tiers - tier
		# each tier: vertical cliff then a ledge step inward
		var rr := radius * (1.0 - tier * 0.2) * (1.0 - smoothstep(0.75, 1.0, fr) * 0.18)
		var y := (tier + minf(fr / 0.8, 1.0)) / tiers * height
		if j == steps: y = height; rr = radius * (1.0 - (tiers - 1) * 0.2) * 0.82
		var ring := []
		for i in segs:
			var ang := TAU * i / segs
			var e := 1.0 + n.get_noise_3d(cos(ang) * 1.5, sin(ang) * 1.5, y / radius * 1.5) * 0.35
			e *= 1.0 + n.get_noise_2d(ang * 6.0, tier * 3.0) * 0.08
			ring.append(Vector3(cos(ang) * rr * e, y, sin(ang) * rr * e))
		rings.append(ring)
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j in rings.size() - 1:
		var r0: Array = rings[j]; var r1: Array = rings[j + 1]
		for i in segs:
			var i2 := (i + 1) % segs
			for tri in [[r0[i], r1[i], r1[i2]], [r0[i], r1[i2], r0[i2]]]:
				var mid: Vector3 = (tri[0] + tri[1] + tri[2]) / 3.0
				_tri(st, tri[0], tri[1], tri[2], Vector3(mid.x, 0, mid.z).normalized() + Vector3.UP * 0.6)
	# cap
	var top: Array = rings[rings.size() - 1]
	var cc := Vector3(0, height, 0)
	for i in segs:
		var a: Vector3 = top[i]; var b: Vector3 = top[(i + 1) % segs]
		_tri(st, cc, a, b, Vector3.UP)
	return st.commit()

## Merge the static MeshInstance3D children of `root` (optionally descending through plain Node3D
## children) into one MeshInstance3D with one surface per material. Nodes with meta "dynamic" are kept.
static func merge_static(root: Node3D, recurse_plain := false) -> void:
	var groups := {}   # material -> Array[[mesh, xform]]
	var order: Array = []
	var victims: Array = []
	_gather(root, Transform3D.IDENTITY, recurse_plain, groups, order, victims, true)
	if victims.size() < 2: return
	var am := ArrayMesh.new()
	for mat in order:
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for e in groups[mat]:
			var m: Mesh = e[0]
			for si in m.get_surface_count():
				st.append_from(m, si, e[1])
		st.commit(am)
		am.surface_set_material(am.get_surface_count() - 1, mat)
	for v in victims:
		v.get_parent().remove_child(v)
		v.free()
	var mi := MeshInstance3D.new()
	mi.mesh = am
	mi.name = "Merged"
	root.add_child(mi)

static func _gather(n: Node3D, xf: Transform3D, recurse_plain: bool, groups: Dictionary, order: Array, victims: Array, _is_root: bool) -> void:
	for c in n.get_children():
		if c.has_meta("dynamic"): continue
		if c is MeshInstance3D and (c as MeshInstance3D).mesh != null and (c as MeshInstance3D).material_override != null:
			var mi := c as MeshInstance3D
			var mat: Material = mi.material_override
			if not groups.has(mat):
				groups[mat] = []; order.append(mat)
			groups[mat].append([mi.mesh, xf * mi.transform])
			victims.append(mi)
		elif recurse_plain and c.get_class() == "Node3D" and c.get_child_count() > 0 and c.get_script() == null:
			var all_static := true
			for cc in c.get_children():
				if not (cc is MeshInstance3D) or cc.has_meta("dynamic"): all_static = false
			if all_static:
				_gather(c, xf * (c as Node3D).transform, recurse_plain, groups, order, victims, false)
				victims.append(c)
