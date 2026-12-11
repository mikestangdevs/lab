class_name Drone
extends Node3D
## Spider/skimmer drone: dark metal body, crimson eye + thrusters, swarms and fires plasma.

static var m_body: ShaderMaterial
static var m_plate: ShaderMaterial
static var m_flame: ShaderMaterial
static var mesh_flame: CylinderMesh
static var m_eye: StandardMaterial3D
static var mesh_body: SphereMesh
static var mesh_eye: SphereMesh

var main: Node
static var prof_us := 0
static var _proto := {}   # spider(bool) -> {"body": Mesh, "legs": [[Transform3D, Mesh]]}
var dead := false
var t := 0.0
var anchor := Vector3.ZERO
var orbit_r := 12.0
var orbit_phase := 0.0
var orbit_speed := 0.4
var height_off := 6.0
var fire_timer := 2.0
var arrive := 0.0
var start := Vector3.ZERO
var legs: Array = []
var spider := true
var rng_v := 0.0

static func _init_assets() -> void:
	if m_body: return
	m_body = ShaderMaterial.new(); m_body.shader = load("res://shaders/armor.gdshader")
	m_body.set_shader_parameter("base_color", Color(0.07, 0.065, 0.07)); m_body.set_shader_parameter("metallic", 0.9)
	m_body.set_shader_parameter("roughness", 0.28); m_body.set_shader_parameter("panel_scale", 2.2)
	m_plate = ShaderMaterial.new(); m_plate.shader = m_body.shader
	m_plate.set_shader_parameter("base_color", Color(0.17, 0.15, 0.16)); m_plate.set_shader_parameter("metallic", 0.85)
	m_plate.set_shader_parameter("roughness", 0.32); m_plate.set_shader_parameter("panel_scale", 1.8)
	m_plate.set_shader_parameter("emit_color", Color(1.0, 0.08, 0.05)); m_plate.set_shader_parameter("emit_lines", 1.0)
	m_eye = StandardMaterial3D.new(); m_eye.albedo_color = Color(0.3, 0.0, 0.0)
	m_eye.emission_enabled = true; m_eye.emission = Color(1.0, 0.06, 0.04); m_eye.emission_energy_multiplier = 16.0
	mesh_body = SphereMesh.new(); mesh_body.radius = 1.0; mesh_body.height = 2.0; mesh_body.radial_segments = 16; mesh_body.rings = 8
	mesh_eye = SphereMesh.new(); mesh_eye.radius = 1.0; mesh_eye.height = 2.0; mesh_eye.radial_segments = 10; mesh_eye.rings = 5
	m_flame = ShaderMaterial.new(); m_flame.shader = load("res://shaders/fx_add.gdshader")
	m_flame.set_shader_parameter("color", Color(1.0, 0.1, 0.05)); m_flame.set_shader_parameter("intensity", 6.0)
	m_flame.set_shader_parameter("core_pow", 1.0); m_flame.set_shader_parameter("scroll", 40.0)
	mesh_flame = CylinderMesh.new(); mesh_flame.top_radius = 0.22; mesh_flame.bottom_radius = 0.02; mesh_flame.height = 1.2
	mesh_flame.cap_top = false; mesh_flame.cap_bottom = false; mesh_flame.radial_segments = 10

func _cbm(size: Vector3, mat: Material, pos: Vector3, rot := Vector3.ZERO, bevel := 0.1, taper := Vector2(1, 1), parent: Node3D = null) -> MeshInstance3D:
	var m := MeshInstance3D.new(); m.mesh = MeshGen.chamfer_box(size, bevel, taper); m.material_override = mat
	m.position = pos; m.rotation_degrees = rot
	(parent if parent else self).add_child(m)
	return m

func _mi(mesh: Mesh, mat: Material, pos: Vector3, sc: Vector3, rot := Vector3.ZERO, parent: Node3D = null) -> MeshInstance3D:
	var m := MeshInstance3D.new(); m.mesh = mesh; m.material_override = mat
	m.position = pos; m.scale = sc; m.rotation_degrees = rot
	(parent if parent else self).add_child(m)
	return m

func build(is_spider: bool) -> void:
	_init_assets()
	spider = is_spider
	scale = Vector3.ONE * (1.55 if spider else 1.35)
	if _proto.has(spider):
		# fast path: reuse the merged prototype meshes (spawning a 14-drone swarm in one frame stays cheap)
		var pr: Dictionary = _proto[spider]
		var body := MeshInstance3D.new(); body.mesh = pr.body; add_child(body)
		for lg in pr.legs:
			var pivot := Node3D.new(); pivot.transform = lg[0]; add_child(pivot)
			var lm := MeshInstance3D.new(); lm.mesh = lg[1]; pivot.add_child(lm)
			legs.append(pivot)
		return
	_build_full()
	var rec := {"body": null, "legs": []}
	for c in get_children():
		if c is MeshInstance3D: rec.body = (c as MeshInstance3D).mesh
	for pv in legs:
		var pn := pv as Node3D
		for c in pn.get_children():
			if c is MeshInstance3D: rec.legs.append([pn.transform, (c as MeshInstance3D).mesh])
	_proto[spider] = rec

func _build_full() -> void:
	# armored wedge carapace
	_cbm(Vector3(1.7, 0.6, 2.4), m_body, Vector3(0, 0, 0.1), Vector3.ZERO, 0.22, Vector2(0.55, 0.75))
	_cbm(Vector3(1.3, 0.3, 1.9), m_plate, Vector3(0, 0.38, 0.25), Vector3(-4, 0, 0), 0.1, Vector2(0.5, 0.8))
	# dorsal spine plates
	for i in 3:
		_cbm(Vector3(0.18, 0.35, 0.5), m_plate, Vector3(0, 0.55, 0.9 - i * 0.55), Vector3(-20, 0, 0), 0.05, Vector2(0.3, 0.6))
	# head + mandibles
	_cbm(Vector3(0.9, 0.5, 0.8), m_body, Vector3(0, 0.0, -1.25), Vector3(8, 0, 0), 0.15, Vector2(0.7, 0.6))
	for sx in [-1, 1]:
		_cbm(Vector3(0.14, 0.18, 1.0), m_plate, Vector3(sx * 0.3, -0.25, -1.8), Vector3(18, -sx * 14, 0), 0.04, Vector2(0.4, 0.4))
	# eye cluster
	_mi(mesh_eye, m_eye, Vector3(0, 0.08, -1.66), Vector3(0.2, 0.12, 0.08))
	for e in [Vector2(-0.24, 0.12), Vector2(0.24, 0.12), Vector2(-0.34, -0.02), Vector2(0.34, -0.02)]:
		_mi(mesh_eye, m_eye, Vector3(e.x, e.y, -1.55), Vector3(0.07, 0.07, 0.05))
	# abdomen (glossy bulb with glowing seam)
	_mi(mesh_body, m_body, Vector3(0, 0.05, 1.35), Vector3(0.7, 0.5, 0.8))
	_mi(mesh_eye, m_eye, Vector3(0, 0.05, 1.35), Vector3(0.72, 0.06, 0.82))
	# thrusters with flame
	for sx in [-1, 1]:
		_cbm(Vector3(0.38, 0.38, 1.0), m_plate, Vector3(sx * 0.95, 0.05, 0.75), Vector3.ZERO, 0.1)
		_mi(mesh_eye, m_eye, Vector3(sx * 0.95, 0.05, 1.27), Vector3(0.15, 0.15, 0.05))
		var fl := _mi(mesh_flame, m_flame, Vector3(sx * 0.95, 0.05, 1.9), Vector3.ONE, Vector3(-90, 0, 0))
		fl.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		# swept fins
		_cbm(Vector3(1.0, 0.06, 0.7), m_plate, Vector3(sx * 1.35, 0.1, 0.4), Vector3(0, sx * 25, sx * -14), 0.02, Vector2(0.6, 0.5))
	# legs: 3 pairs, two segments each
	var leg_n := 3 if spider else 2
	for i in leg_n:
		for sx in [-1, 1]:
			var pivot := Node3D.new()
			pivot.position = Vector3(sx * 0.6, -0.15, -0.6 + i * 0.6)
			pivot.rotation_degrees = Vector3(0, sx * (-60 + i * 35) + (90 if sx > 0 else -90), 0)
			add_child(pivot)
			_cbm(Vector3(0.12, 0.14, 1.3), m_plate, Vector3(0, 0.25, -0.6), Vector3(28, 0, 0), 0.04, Vector2(1, 1), pivot)
			_cbm(Vector3(0.08, 0.1, 1.6), m_body, Vector3(0, -0.35, -1.45), Vector3(-58, 0, 0), 0.03, Vector2(0.4, 0.4), pivot)
			legs.append(pivot)
			MeshGen.merge_static(pivot)
	MeshGen.merge_static(self)

func _process(dt: float) -> void:
	if dead or main == null: return
	var _t0 := Time.get_ticks_usec()
	_tick(dt)
	prof_us += Time.get_ticks_usec() - _t0

func _tick(dt: float) -> void:
	t += dt
	var target: Vector3 = main.mech.global_position
	var center := anchor
	orbit_phase += orbit_speed * dt
	var goal := center + Vector3(cos(orbit_phase) * orbit_r, 0, sin(orbit_phase) * orbit_r)
	goal.y = maxf(Terrain.height(goal.x, goal.z), Terrain.height(center.x, center.z)) + height_off + sin(t * 1.3 + rng_v * 6.0) * 1.2
	var pos: Vector3
	if arrive < 1.0:
		arrive = minf(arrive + dt / 3.2, 1.0)
		var k := arrive * arrive * (3.0 - 2.0 * arrive)
		var mid := start.lerp(goal, 0.5) + Vector3.UP * 12.0
		pos = start.lerp(mid, k).lerp(mid.lerp(goal, k), k)
	else:
		pos = global_position.lerp(goal, 1.0 - exp(-2.5 * dt))
	var v := (pos - global_position) / maxf(dt, 0.0001)
	global_position = pos
	# face player, bank with velocity
	var to_p := target + Vector3.UP * 4.0 - pos
	var yaw := atan2(-to_p.x, -to_p.z)
	rotation.y = lerp_angle(rotation.y, yaw, 1.0 - exp(-5.0 * dt))
	rotation.z = clampf(-v.x * 0.02, -0.5, 0.5)
	rotation.x = clampf(-v.length() * 0.01, -0.4, 0.0)
	for i in legs.size():
		(legs[i] as Node3D).rotation.x = sin(t * 9.0 + i * 1.7) * 0.22
	# fire
	if arrive >= 1.0:
		fire_timer -= dt
		if fire_timer <= 0.0:
			fire_timer = 1.8 + fmod(rng_v * 7.31 + t * 0.37, 1.0) * 2.4
			main.spawn_bolt(pos + global_transform.basis * Vector3(0, 0, -1.6), target + Vector3.UP * 5.0)

func kill() -> void:
	if dead: return
	dead = true
	main.on_drone_killed(self)
	queue_free()
