class_name Terrain
extends RefCounted
## Analytic canyon heightfield shared by mesh generation, gameplay and camera.

static var noise: FastNoiseLite
static var noise2: FastNoiseLite
const SIZE := 520.0
const RES := 260
const PAD := Vector3(0, 0, -72)

static func init_noise() -> void:
	if noise: return
	noise = FastNoiseLite.new()
	noise.seed = 1337
	noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise.frequency = 0.012
	noise.fractal_type = FastNoiseLite.FRACTAL_FBM
	noise.fractal_octaves = 5
	noise2 = FastNoiseLite.new()
	noise2.seed = 77
	noise2.noise_type = FastNoiseLite.TYPE_CELLULAR
	noise2.frequency = 0.02
	noise2.cellular_return_type = FastNoiseLite.RETURN_DISTANCE2_SUB

static func center_x(z: float) -> float:
	return sin(z * 0.011 + 0.4) * 9.0

static func height(x: float, z: float) -> float:
	var n := noise.get_noise_2d(x, z)
	var dx := absf(x - center_x(z)) + n * 9.0
	var wall := smoothstep(26.0, 50.0, dx) * 34.0 + smoothstep(70.0, 120.0, dx) * 40.0
	wall += smoothstep(40.0, 90.0, dx) * (noise.get_noise_2d(x * 0.5 + 300.0, z * 0.5) * 0.5 + 0.5) * 30.0
	var h := wall
	# terraces => mesa strata
	var s := 7.0
	var tq := h / s
	var fr := tq - floorf(tq)
	h = (floorf(tq) + pow(fr, 4.0)) * s * 0.75 + h * 0.25
	h += n * 2.5 + noise2.get_noise_2d(x, z) * 0.8
	# ridge across canyon (jump obstacle)
	var rz := (z - 8.0) / 4.5
	h += 6.5 * exp(-rz * rz) * (1.0 - smoothstep(18.0, 30.0, dx)) * (0.8 + 0.2 * sin(x * 0.3))
	# flatten landing pad
	var pd := Vector2(x - PAD.x, z - PAD.z).length()
	h = lerpf(0.3, h, smoothstep(13.0, 22.0, pd))
	return h

static func normal_at(x: float, z: float) -> Vector3:
	var e := 0.8
	var hx := height(x + e, z) - height(x - e, z)
	var hz := height(x, z + e) - height(x, z - e)
	return Vector3(-hx, 2.0 * e, -hz).normalized()

static func build_mesh() -> ArrayMesh:
	init_noise()
	var n := RES + 1
	var step := SIZE / RES
	var hs := PackedFloat32Array()
	hs.resize(n * n)
	for j in n:
		for i in n:
			var x := -SIZE * 0.5 + i * step
			var z := -SIZE * 0.5 + j * step - 40.0
			hs[j * n + i] = height(x, z)
	var verts := PackedVector3Array(); verts.resize(n * n)
	var norms := PackedVector3Array(); norms.resize(n * n)
	var uvs := PackedVector2Array(); uvs.resize(n * n)
	for j in n:
		for i in n:
			var x := -SIZE * 0.5 + i * step
			var z := -SIZE * 0.5 + j * step - 40.0
			var idx := j * n + i
			verts[idx] = Vector3(x, hs[idx], z)
			var hl := hs[j * n + maxi(i - 1, 0)]
			var hr := hs[j * n + mini(i + 1, n - 1)]
			var hd := hs[maxi(j - 1, 0) * n + i]
			var hu := hs[mini(j + 1, n - 1) * n + i]
			norms[idx] = Vector3(hl - hr, 2.0 * step, hd - hu).normalized()
			uvs[idx] = Vector2(i, j) / float(RES)
	var ind := PackedInt32Array(); ind.resize(RES * RES * 6)
	var k := 0
	for j in RES:
		for i in RES:
			var a := j * n + i
			ind[k] = a; ind[k + 1] = a + 1; ind[k + 2] = a + n
			ind[k + 3] = a + 1; ind[k + 4] = a + n + 1; ind[k + 5] = a + n
			k += 6
	var arr := []
	arr.resize(Mesh.ARRAY_MAX)
	arr[Mesh.ARRAY_VERTEX] = verts
	arr[Mesh.ARRAY_NORMAL] = norms
	arr[Mesh.ARRAY_TEX_UV] = uvs
	arr[Mesh.ARRAY_INDEX] = ind
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arr)
	return m

## March a ray against the heightfield; returns hit point or ray end.
static func raycast(from: Vector3, dir: Vector3, max_d: float) -> Vector3:
	var t := 0.0
	var stp := 1.5
	while t < max_d:
		var p := from + dir * t
		if p.y < height(p.x, p.z):
			# refine
			var lo := t - stp; var hi := t
			for _i in 6:
				var mid := (lo + hi) * 0.5
				var q := from + dir * mid
				if q.y < height(q.x, q.z): hi = mid
				else: lo = mid
			return from + dir * hi
		t += stp
	return from + dir * max_d
