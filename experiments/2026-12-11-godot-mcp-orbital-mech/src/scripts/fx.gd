class_name FX
extends Node3D
## Pooled visual effects: sparks, dust, beams, shockwave rings, flash lights, debris.

const ADD := preload("res://shaders/fx_add.gdshader")
const RING := preload("res://shaders/ring.gdshader")
const PART := preload("res://shaders/particle.gdshader")
const DUST := preload("res://shaders/dust.gdshader")

var pools := {}
var pool_idx := {}
var live: Array = []   # {node, t, dur, kind, data}
var shake := 0.0
var prof_us := 0
var light_pool: Array = []
var light_idx := 0

func _ready() -> void:
	_make_pool("spark", 10, _spark_proc(), _part_mat(Color(1.0, 0.55, 0.18), 9.0, 1.5), 0.18, 70)
	_make_pool("spark_cyan", 6, _spark_proc(), _part_mat(Color(0.45, 0.85, 1.0), 10.0, 1.5), 0.16, 60)
	_make_pool("fireball", 8, _fire_proc(), _part_mat(Color(1.0, 0.35, 0.08), 3.0, 1.2), 1.4, 24)
	_make_pool("dust", 12, _dust_proc(), _dust_mat(), 2.6, 26)
	_make_pool("debris", 6, _debris_proc(), null, 0.35, 26)
	_make_pool("smoke", 8, _smoke_proc(), _smoke_mat(), 1.0, 22)
	_make_pool("ember", 6, _ember_proc(), _part_mat(Color(1.0, 0.45, 0.12), 6.0, 2.0), 0.25, 80)
	for i in 6:
		var l := OmniLight3D.new()
		l.visible = false
		l.shadow_enabled = false
		add_child(l)
		light_pool.append(l)

func _part_mat(c: Color, inten: float, hard: float) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = PART
	m.set_shader_parameter("color", c)
	m.set_shader_parameter("intensity", inten)
	m.set_shader_parameter("hardness", hard)
	return m

func _dust_mat() -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = DUST
	m.set_shader_parameter("color", Color(0.62, 0.3, 0.17))
	m.set_shader_parameter("opacity", 0.55)
	return m

func _ramp(a: Color, b: Color) -> GradientTexture1D:
	var g := Gradient.new()
	g.set_color(0, a); g.set_color(1, b)
	var t := GradientTexture1D.new(); t.gradient = g
	return t

func _smoke_mat() -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = DUST
	m.set_shader_parameter("color", Color(0.16, 0.09, 0.08))
	m.set_shader_parameter("opacity", 0.85)
	return m

func _smoke_proc() -> ParticleProcessMaterial:
	var p := ParticleProcessMaterial.new()
	p.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE; p.emission_sphere_radius = 2.0
	p.direction = Vector3(0, 1, 0); p.spread = 35.0
	p.initial_velocity_min = 2.0; p.initial_velocity_max = 7.0
	p.gravity = Vector3(1.5, 1.2, 0.5); p.damping_min = 1.0; p.damping_max = 2.0
	p.scale_min = 3.0; p.scale_max = 6.0
	var c := Curve.new(); c.add_point(Vector2(0, 0.4)); c.add_point(Vector2(1, 2.2))
	var ct := CurveTexture.new(); ct.curve = c; p.scale_curve = ct
	var g := Gradient.new(); g.set_color(0, Color(1, 1, 1, 0)); g.add_point(0.15, Color(1, 1, 1, 0.9)); g.set_color(g.get_point_count() - 1, Color(1, 1, 1, 0))
	var gt := GradientTexture1D.new(); gt.gradient = g; p.color_ramp = gt
	return p

func _ember_proc() -> ParticleProcessMaterial:
	var p := ParticleProcessMaterial.new()
	p.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE; p.emission_sphere_radius = 3.0
	p.direction = Vector3(0, 1, 0); p.spread = 60.0
	p.initial_velocity_min = 6.0; p.initial_velocity_max = 20.0
	p.gravity = Vector3(0, -4, 0); p.damping_min = 0.5; p.damping_max = 1.5
	p.scale_min = 0.6; p.scale_max = 1.4
	p.color_ramp = _ramp(Color(1, 0.9, 0.6, 1), Color(1, 0.2, 0.05, 0))
	return p

func _spark_proc() -> ParticleProcessMaterial:
	var p := ParticleProcessMaterial.new()
	p.direction = Vector3(0, 1, 0); p.spread = 180.0
	p.initial_velocity_min = 8.0; p.initial_velocity_max = 30.0
	p.gravity = Vector3(0, -22, 0); p.damping_min = 2.0; p.damping_max = 6.0
	p.scale_min = 0.5; p.scale_max = 1.3
	p.color_ramp = _ramp(Color(1, 1, 1, 1), Color(1, 0.4, 0.1, 0))
	return p

func _fire_proc() -> ParticleProcessMaterial:
	var p := ParticleProcessMaterial.new()
	p.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_SPHERE; p.emission_sphere_radius = 1.0
	p.direction = Vector3(0, 1, 0); p.spread = 180.0
	p.initial_velocity_min = 2.0; p.initial_velocity_max = 9.0
	p.gravity = Vector3(0, 2.5, 0); p.damping_min = 3.0; p.damping_max = 5.0
	p.scale_min = 2.0; p.scale_max = 4.5
	var c := Curve.new(); c.add_point(Vector2(0, 0.4)); c.add_point(Vector2(0.3, 1.0)); c.add_point(Vector2(1, 1.3))
	var ct := CurveTexture.new(); ct.curve = c; p.scale_curve = ct
	p.color_ramp = _ramp(Color(1.0, 0.9, 0.6, 1), Color(0.3, 0.05, 0.02, 0))
	return p

func _dust_proc() -> ParticleProcessMaterial:
	var p := ParticleProcessMaterial.new()
	p.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_RING
	p.emission_ring_axis = Vector3(0, 1, 0); p.emission_ring_radius = 1.0; p.emission_ring_inner_radius = 0.3; p.emission_ring_height = 0.2
	p.direction = Vector3(0, 0.3, 0); p.spread = 180.0; p.flatness = 0.8
	p.initial_velocity_min = 3.0; p.initial_velocity_max = 9.0
	p.gravity = Vector3(0, 0.6, 0); p.damping_min = 4.0; p.damping_max = 7.0
	p.scale_min = 1.5; p.scale_max = 3.2
	var c := Curve.new(); c.add_point(Vector2(0, 0.5)); c.add_point(Vector2(1, 1.6))
	var ct := CurveTexture.new(); ct.curve = c; p.scale_curve = ct
	p.color_ramp = _ramp(Color(1, 0.9, 0.85, 0.9), Color(1, 0.8, 0.7, 0))
	return p

func _debris_proc() -> ParticleProcessMaterial:
	var p := ParticleProcessMaterial.new()
	p.direction = Vector3(0, 1, 0); p.spread = 70.0
	p.initial_velocity_min = 8.0; p.initial_velocity_max = 22.0
	p.gravity = Vector3(0, -25, 0)
	p.angular_velocity_min = -400; p.angular_velocity_max = 400
	p.scale_min = 0.25; p.scale_max = 0.9
	p.particle_flag_rotate_y = true
	return p

func _make_pool(name_: String, count: int, proc: ParticleProcessMaterial, mat: Material, size: float, amount: int) -> void:
	var arr := []
	for i in count:
		var g := GPUParticles3D.new()
		g.one_shot = true
		g.emitting = false
		g.amount = amount
		g.explosiveness = 0.95
		g.lifetime = 1.6 if name_ == "fireball" or name_ == "dust" else 1.1
		if name_ == "smoke": g.lifetime = 4.0; g.explosiveness = 0.7
		if name_ == "ember": g.lifetime = 2.6
		g.process_material = proc
		g.local_coords = false
		g.visibility_aabb = AABB(Vector3(-40, -40, -40), Vector3(80, 80, 80))
		g.set("use_fixed_seed", true)
		g.set("seed", 1000 + i * 7 + name_.length())
		if name_ == "debris":
			var bm := BoxMesh.new(); bm.size = Vector3(0.5, 0.25, 0.7)
			var dm := StandardMaterial3D.new()
			dm.albedo_color = Color(0.08, 0.08, 0.09); dm.metallic = 0.8; dm.roughness = 0.4
			dm.emission_enabled = true; dm.emission = Color(1, 0.3, 0.05); dm.emission_energy_multiplier = 0.6
			bm.material = dm
			g.draw_pass_1 = bm
		else:
			var q := QuadMesh.new(); q.size = Vector2(size, size)
			q.material = mat
			g.draw_pass_1 = q
			if name_.begins_with("spark"):
				g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if name_ != "debris": g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(g)
		arr.append(g)
	pools[name_] = arr
	pool_idx[name_] = 0

func emit(name_: String, pos: Vector3, scale_: float = 1.0) -> void:
	var arr: Array = pools[name_]
	var i: int = pool_idx[name_]
	pool_idx[name_] = (i + 1) % arr.size()
	var g: GPUParticles3D = arr[i]
	g.global_position = pos
	g.scale = Vector3.ONE * scale_
	g.restart()
	g.emitting = true

func flash(pos: Vector3, col: Color, energy: float, rng: float, dur: float) -> void:
	var l: OmniLight3D = light_pool[light_idx]
	light_idx = (light_idx + 1) % light_pool.size()
	l.global_position = pos
	l.light_color = col
	l.omni_range = rng
	l.light_energy = energy
	l.visible = true
	live.append({"node": l, "t": 0.0, "dur": dur, "kind": "light", "e": energy})

func _add_mat(c: Color, inten: float, core: float) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = ADD
	m.set_shader_parameter("color", c)
	m.set_shader_parameter("intensity", inten)
	m.set_shader_parameter("core_pow", core)
	return m

func beam(from: Vector3, to: Vector3, col: Color, width: float, dur: float, inten: float = 6.0, grow: float = 0.0, attack: float = 0.0) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var cm := CylinderMesh.new()
	var len_ := from.distance_to(to)
	cm.top_radius = 1.0; cm.bottom_radius = 1.0; cm.height = len_; cm.radial_segments = 16; cm.rings = 1
	cm.cap_top = false; cm.cap_bottom = false
	mi.mesh = cm
	mi.material_override = _add_mat(col, inten, 1.6)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	var dirv := (to - from).normalized()
	var up := Vector3.UP if absf(dirv.dot(Vector3.UP)) < 0.95 else Vector3.RIGHT
	var x := up.cross(dirv).normalized()
	var z := x.cross(dirv)
	mi.global_transform = Transform3D(Basis(x * width, dirv, z * width), (from + to) * 0.5)
	live.append({"node": mi, "t": 0.0, "dur": dur, "kind": "beam", "w": width, "x": x, "z": z, "y": dirv, "g": grow, "a": attack})
	return mi

func dome(pos: Vector3, radius: float, col: Color, dur: float, inten := 4.0) -> void:
	var mi := MeshInstance3D.new()
	var sm := SphereMesh.new(); sm.radius = 1.0; sm.height = 2.0; sm.radial_segments = 24; sm.rings = 12
	mi.mesh = sm
	mi.material_override = _add_mat(col, inten, 0.8)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	mi.global_position = pos
	mi.scale = Vector3.ONE * 0.1
	live.append({"node": mi, "t": 0.0, "dur": dur, "kind": "dome", "r": radius})

func decal(pos: Vector3, radius: float, col: Color, dur: float, inten := 2.0) -> void:
	var mi := MeshInstance3D.new()
	var pm := PlaneMesh.new(); pm.size = Vector2(2, 2)
	mi.mesh = pm
	var m := ShaderMaterial.new(); m.shader = RING
	m.set_shader_parameter("color", col); m.set_shader_parameter("intensity", inten)
	m.set_shader_parameter("width", 0.25); m.set_shader_parameter("fill", 0.9)
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	mi.global_transform = Transform3D(Basis().scaled(Vector3(radius, 1, radius)), pos)
	live.append({"node": mi, "t": 0.0, "dur": dur, "kind": "decal"})

func ring(pos: Vector3, normal: Vector3, radius: float, col: Color, dur: float, inten: float = 4.0, width: float = 0.06) -> void:
	var mi := MeshInstance3D.new()
	var pm := PlaneMesh.new(); pm.size = Vector2(2, 2)
	mi.mesh = pm
	var m := ShaderMaterial.new(); m.shader = RING
	m.set_shader_parameter("color", col)
	m.set_shader_parameter("intensity", inten)
	m.set_shader_parameter("width", width)
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	var y := normal.normalized()
	var up := Vector3.FORWARD if absf(y.dot(Vector3.FORWARD)) < 0.95 else Vector3.RIGHT
	var x := up.cross(y).normalized()
	var z := x.cross(y)
	mi.global_transform = Transform3D(Basis(x, y, z), pos)
	live.append({"node": mi, "t": 0.0, "dur": dur, "kind": "ring", "r": radius, "x": x, "y": y, "z": z})

func explosion(pos: Vector3, big: float = 1.0) -> void:
	emit("spark", pos, big)
	emit("fireball", pos, big)
	emit("debris", pos, big)
	emit("smoke", pos, big * 0.5)
	dome(pos, 3.5 * big, Color(1.0, 0.5, 0.2), 0.35, 5.0)
	flash(pos, Color(1.0, 0.45, 0.15), 14.0 * big, 18.0 * big, 0.5)
	ring(pos, Vector3.UP, 7.0 * big, Color(1.0, 0.5, 0.2), 0.5, 3.0)

func _process(delta: float) -> void:
	var _t0 := Time.get_ticks_usec()
	_tick(delta)
	prof_us += Time.get_ticks_usec() - _t0

func _tick(delta: float) -> void:
	shake = maxf(shake - delta * 2.2, 0.0)
	var i := live.size() - 1
	while i >= 0:
		var e: Dictionary = live[i]
		e.t += delta
		var k: float = clampf(e.t / e.dur, 0.0, 1.0)
		var n: Node3D = e.node
		match e.kind:
			"light":
				(n as OmniLight3D).light_energy = e.e * (1.0 - k) * (1.0 - k)
				if k >= 1.0: n.visible = false
			"beam":
				var att: float = 1.0 if e.a <= 0.0 else clampf(e.t / e.a, 0.0, 1.0)
				var w: float = e.w * (1.0 - k * k) * (1.0 + e.g * k) * att * (1.0 + (1.0 - k) * sin(e.t * 90.0) * 0.08)
				n.global_transform.basis = Basis(e.x * maxf(w, 0.001), e.y * n.global_transform.basis.y.length(), e.z * maxf(w, 0.001))
				(n as MeshInstance3D).material_override.set_shader_parameter("fade", 1.0 - k)
			"ring":
				var r: float = e.r * (1.0 - pow(1.0 - k, 3.0)) + 0.1
				n.global_transform.basis = Basis(e.x * r, e.y, e.z * r)
				(n as MeshInstance3D).material_override.set_shader_parameter("fade", (1.0 - k))
			"dome":
				var r2: float = e.r * (1.0 - pow(1.0 - k, 4.0)) + 0.1
				n.scale = Vector3(r2, r2 * 0.75, r2)
				(n as MeshInstance3D).material_override.set_shader_parameter("fade", pow(1.0 - k, 2.0))
			"decal":
				(n as MeshInstance3D).material_override.set_shader_parameter("fade", pow(1.0 - k, 1.5))
		if e.t >= e.dur:
			if e.kind != "light": n.queue_free()
			live.remove_at(i)
		i -= 1
