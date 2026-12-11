class_name Mech
extends Node3D
## Heavy bipedal mech: procedural chassis, reverse-joint IK legs with foot planting,
## railgun, jump-jets, orbital strike uplink.

signal footstep(pos: Vector3, strength: float)

var fx: FX
var audio: SynthAudio
var main: Node

# materials
var m_hull: StandardMaterial3D
var m_dark: StandardMaterial3D
var m_accent: StandardMaterial3D
var m_visor: StandardMaterial3D
var m_cyan: StandardMaterial3D
var m_jet: StandardMaterial3D

var hips: Node3D
var torso: Node3D
var gun: Node3D
var gun_muzzle: Node3D
var gun_coils: Array = []
var pod: Node3D
var jets: Array = []      # {flame: MeshInstance3D, parts: GPUParticles3D}
var jet_light: OmniLight3D
var cockpit_light: OmniLight3D
var legs: Array = []      # dicts

# state
var vel := Vector3.ZERO
var heading := 0.0         # body yaw
var aim_yaw := 0.0
var aim_pitch := 0.0
var move_input := Vector2.ZERO   # x = strafe, y = forward (in aim space)
var sprint := false
var grounded := true
var jet_time := 0.0
var jet_power := 0.0
var bob := 0.0
var bob_v := 0.0
var recoil := 0.0
var hull := 100.0
var heat := 0.0
var charge := -1.0
var orbital_cd := 0.0
const ORBITAL_CD := 14.0
var aim_target := Vector3.ZERO
var has_aim_target := false
var cam_kick := 0.0
var air_time := 0.0
var drop_mode := false
var anim_t := 0.0
var sway := 0.0

func _mat(c: Color, metal: float, rough: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c; m.metallic = metal; m.roughness = rough
	m.metallic_specular = 0.6
	return m

func _emat(c: Color, e: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c * 0.3
	m.emission_enabled = true; m.emission = c; m.emission_energy_multiplier = e
	return m

func _box(parent: Node3D, size: Vector3, pos: Vector3, mat: Material, rot := Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var b := BoxMesh.new(); b.size = size
	mi.mesh = b; mi.material_override = mat
	mi.position = pos; mi.rotation_degrees = rot
	parent.add_child(mi)
	return mi

func _cyl(parent: Node3D, r1: float, r2: float, h: float, pos: Vector3, mat: Material, rot := Vector3.ZERO, seg := 16) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var c := CylinderMesh.new(); c.top_radius = r1; c.bottom_radius = r2; c.height = h; c.radial_segments = seg; c.rings = 1
	mi.mesh = c; mi.material_override = mat
	mi.position = pos; mi.rotation_degrees = rot
	parent.add_child(mi)
	return mi

func _sph(parent: Node3D, r: float, pos: Vector3, mat: Material, sc := Vector3.ONE) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var s := SphereMesh.new(); s.radius = r; s.height = r * 2.0; s.radial_segments = 20; s.rings = 10
	mi.mesh = s; mi.material_override = mat
	mi.position = pos; mi.scale = sc
	parent.add_child(mi)
	return mi

func _prism(parent: Node3D, size: Vector3, pos: Vector3, mat: Material, rot := Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var p := PrismMesh.new(); p.size = size
	mi.mesh = p; mi.material_override = mat
	mi.position = pos; mi.rotation_degrees = rot
	parent.add_child(mi)
	return mi

const ARMOR := preload("res://shaders/armor.gdshader")

func _amat(c: Color, metal: float, rough: float, stripe := 0.0, pscale := 0.6) -> ShaderMaterial:
	var m := ShaderMaterial.new(); m.shader = ARMOR
	m.set_shader_parameter("base_color", c)
	m.set_shader_parameter("metallic", metal)
	m.set_shader_parameter("roughness", rough)
	m.set_shader_parameter("stripe", stripe)
	m.set_shader_parameter("panel_scale", pscale)
	return m

func _cb(parent: Node3D, size: Vector3, pos: Vector3, mat: Material, rot := Vector3.ZERO, bevel := 0.18, taper := Vector2(1, 1), skew := 0.0) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = MeshGen.chamfer_box(size, bevel, taper, skew)
	mi.material_override = mat
	mi.position = pos; mi.rotation_degrees = rot
	parent.add_child(mi)
	return mi

func _torus(parent: Node3D, r_in: float, r_out: float, pos: Vector3, mat: Material, rot := Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var t := TorusMesh.new(); t.inner_radius = r_in; t.outer_radius = r_out; t.rings = 24; t.ring_segments = 8
	mi.mesh = t; mi.material_override = mat
	mi.position = pos; mi.rotation_degrees = rot
	parent.add_child(mi)
	return mi

var m_frame: ShaderMaterial
var m_stripe: ShaderMaterial
var m_glow_orange: StandardMaterial3D

func build() -> void:
	var hull_m := _amat(Color(0.36, 0.37, 0.39), 0.78, 0.34)
	m_frame = _amat(Color(0.13, 0.135, 0.15), 0.85, 0.42, 0.0, 1.2)
	var accent := _amat(Color(0.72, 0.30, 0.07), 0.35, 0.5, 0.0, 0.5)
	m_stripe = _amat(Color(0.12, 0.12, 0.13), 0.4, 0.5, 1.0, 1.0)
	m_dark = StandardMaterial3D.new(); m_dark.albedo_color = Color(0.05, 0.05, 0.055); m_dark.metallic = 0.6; m_dark.roughness = 0.5
	m_visor = _emat(Color(1.0, 0.62, 0.2), 4.5)
	m_cyan = _emat(Color(0.3, 0.85, 1.0), 3.0)
	m_glow_orange = _emat(Color(1.0, 0.45, 0.1), 1.6)
	var red_light := _emat(Color(1.0, 0.1, 0.08), 12.0)
	var green_light := _emat(Color(0.2, 1.0, 0.4), 10.0)
	m_jet = _emat(Color(1.0, 0.55, 0.2), 14.0)

	hips = Node3D.new(); hips.position = Vector3(0, 5.0, 0); add_child(hips)
	# --- pelvis ---
	_cb(hips, Vector3(2.4, 0.9, 1.7), Vector3(0, 0, 0), m_frame, Vector3.ZERO, 0.25)
	_cb(hips, Vector3(1.3, 0.8, 2.1), Vector3(0, -0.35, 0.05), hull_m, Vector3.ZERO, 0.2, Vector2(1.0, 0.8))
	_cb(hips, Vector3(1.0, 0.18, 1.4), Vector3(0, -0.8, 0), m_stripe, Vector3.ZERO, 0.06)
	for sx in [-1, 1]:
		_cyl(hips, 0.72, 0.72, 0.8, Vector3(sx * 1.45, 0, 0), m_frame, Vector3(0, 0, 90), 20)
		_cyl(hips, 0.52, 0.52, 0.92, Vector3(sx * 1.45, 0, 0), m_dark, Vector3(0, 0, 90), 20)
		_torus(hips, 0.6, 0.74, Vector3(sx * 1.82, 0, 0), accent, Vector3(0, 0, 90))
		_cb(hips, Vector3(0.5, 1.2, 1.2), Vector3(sx * 1.95, -0.1, 0), hull_m, Vector3(0, 0, 0), 0.15, Vector2(0.8, 0.8))
	# waist ring
	_cyl(hips, 0.95, 1.05, 0.55, Vector3(0, 0.5, 0), m_frame, Vector3.ZERO, 24)
	for i in 8:
		var a := TAU * i / 8.0
		_cb(hips, Vector3(0.22, 0.4, 0.3), Vector3(sin(a) * 1.02, 0.5, cos(a) * 1.02), m_dark, Vector3(0, rad_to_deg(a), 0), 0.05)
	torso = Node3D.new(); torso.position = Vector3(0, 0.75, 0); hips.add_child(torso)
	# --- torso core: wedge hull wider at shoulders ---
	_cb(torso, Vector3(3.0, 1.9, 2.9), Vector3(0, 1.1, 0.15), hull_m, Vector3.ZERO, 0.35, Vector2(1.18, 0.92), -0.15)
	_cb(torso, Vector3(3.7, 0.55, 2.7), Vector3(0, 2.25, 0.2), hull_m, Vector3.ZERO, 0.22, Vector2(0.92, 0.9))
	# chest glacis plates (layered)
	_cb(torso, Vector3(2.9, 1.5, 0.45), Vector3(0, 1.05, -1.45), hull_m, Vector3(-28, 0, 0), 0.14, Vector2(0.85, 1.0))
	_cb(torso, Vector3(1.4, 1.1, 0.3), Vector3(-0.85, 0.75, -1.7), hull_m, Vector3(-28, 12, 0), 0.1, Vector2(0.8, 1.0))
	_cb(torso, Vector3(1.4, 1.1, 0.3), Vector3(0.85, 0.75, -1.7), hull_m, Vector3(-28, -12, 0), 0.1, Vector2(0.8, 1.0))
	_cb(torso, Vector3(0.12, 1.0, 0.32), Vector3(-0.2, 0.78, -1.74), accent, Vector3(-28, 12, 0), 0.03)
	_cb(torso, Vector3(0.12, 1.0, 0.32), Vector3(0.2, 0.78, -1.74), accent, Vector3(-28, -12, 0), 0.03)
	for sx in [-1, 1]:
		_cb(torso, Vector3(0.9, 0.06, 0.06), Vector3(sx * 1.2, 1.55, -1.42), m_visor, Vector3(-28, -sx * 12, 0), 0.02)
	for i in 4:
		_cb(torso, Vector3(1.6, 0.07, 0.25), Vector3(0, 0.3 + i * 0.13, -1.3), m_dark, Vector3(-28, 0, 0), 0.02)
	# --- cockpit head: forward-jutting pod with wraparound visor ---
	var head := Node3D.new(); head.position = Vector3(0, 1.95, -1.55); torso.add_child(head)
	_cb(head, Vector3(1.9, 1.05, 1.8), Vector3(0, 0, 0), hull_m, Vector3(8, 0, 0), 0.3, Vector2(0.78, 0.7), 0.15)
	_cb(head, Vector3(2.05, 0.22, 1.2), Vector3(0, 0.5, -0.25), m_frame, Vector3(8, 0, 0), 0.08, Vector2(0.9, 0.8))
	_cb(head, Vector3(1.6, 0.34, 0.42), Vector3(0, 0.12, -0.88), m_visor, Vector3(14, 0, 0), 0.08, Vector2(0.86, 0.6))
	for sx in [-1, 1]:
		_cb(head, Vector3(0.35, 0.2, 0.5), Vector3(sx * 0.86, 0.1, -0.62), m_visor, Vector3(14, sx * 40, 0), 0.05, Vector2(0.8, 0.6))
		_cb(head, Vector3(0.18, 0.55, 0.9), Vector3(sx * 1.0, -0.15, -0.2), m_frame, Vector3(0, 0, 0), 0.05)
	_cb(head, Vector3(1.2, 0.2, 0.5), Vector3(0, -0.38, -0.8), m_dark, Vector3(25, 0, 0), 0.06)
	cockpit_light = OmniLight3D.new(); cockpit_light.light_color = Color(1, 0.6, 0.25); cockpit_light.light_energy = 1.0
	cockpit_light.omni_range = 5.0; cockpit_light.position = Vector3(0, 0.1, -1.6); head.add_child(cockpit_light)
	# --- shoulder pauldrons ---
	for sx in [-1, 1]:
		_cb(torso, Vector3(1.3, 1.15, 2.5), Vector3(sx * 1.95, 2.0, 0.1), hull_m, Vector3(0, 0, -sx * 8), 0.3, Vector2(0.7, 0.85))
		_cb(torso, Vector3(1.0, 0.16, 1.9), Vector3(sx * 2.0, 2.62, 0.1), m_stripe, Vector3(0, 0, -sx * 8), 0.05)
		_sph(torso, 0.07, Vector3(sx * 2.55, 2.1, -1.15), red_light if sx < 0 else green_light)
	# --- reactor backpack + jets ---
	_cb(torso, Vector3(2.4, 1.9, 1.3), Vector3(0, 1.45, 1.95), m_frame, Vector3(-6, 0, 0), 0.25, Vector2(0.85, 0.9))
	for i in 5:
		_cb(torso, Vector3(1.5, 0.08, 0.1), Vector3(0, 0.95 + i * 0.2, 2.62), m_glow_orange, Vector3(-6, 0, 0), 0.02)
	_cyl(torso, 0.1, 0.1, 1.8, Vector3(-0.9, 2.5, 1.6), m_dark, Vector3(90, 0, 0), 8)
	_cyl(torso, 0.1, 0.1, 1.8, Vector3(0.9, 2.5, 1.6), m_dark, Vector3(90, 0, 0), 8)
	for sx in [-1, 1]:
		var j := Node3D.new(); j.position = Vector3(sx * 0.95, 0.9, 2.55); torso.add_child(j)
		j.rotation_degrees = Vector3(-25, 0, 0)
		_cyl(j, 0.42, 0.42, 0.9, Vector3(0, 0.15, 0), m_frame, Vector3.ZERO, 16)
		_cyl(j, 0.38, 0.62, 0.9, Vector3(0, -0.65, 0), m_dark, Vector3.ZERO, 16)
		_torus(j, 0.55, 0.66, Vector3(0, -1.08, 0), accent)
		_cyl(j, 0.5, 0.5, 0.04, Vector3(0, -1.0, 0), m_jet, Vector3.ZERO, 16)
		var fl := []
		for layer in 2:
			var flame := MeshInstance3D.new()
			var fc := CylinderMesh.new(); fc.top_radius = 0.55 if layer == 0 else 0.32; fc.bottom_radius = 0.03; fc.height = 1.0; fc.radial_segments = 16; fc.rings = 4
			fc.cap_top = false; fc.cap_bottom = false
			flame.mesh = fc
			var fm := ShaderMaterial.new(); fm.shader = FX.ADD
			fm.set_shader_parameter("color", Color(1.0, 0.42, 0.1) if layer == 0 else Color(1.0, 0.85, 0.6))
			fm.set_shader_parameter("intensity", 4.0 if layer == 0 else 7.0)
			fm.set_shader_parameter("core_pow", 1.2)
			fm.set_shader_parameter("scroll", 30.0)
			flame.material_override = fm
			flame.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			flame.set_meta("dynamic", true)
			j.add_child(flame)
			fl.append(flame)
		var parts := GPUParticles3D.new()
		var pp := ParticleProcessMaterial.new()
		pp.direction = Vector3(0, -1, 0); pp.spread = 7.0
		pp.initial_velocity_min = 18.0; pp.initial_velocity_max = 26.0
		pp.gravity = Vector3.ZERO; pp.scale_min = 0.7; pp.scale_max = 1.5
		var sc := Curve.new(); sc.add_point(Vector2(0, 0.5)); sc.add_point(Vector2(1, 2.0))
		var sct := CurveTexture.new(); sct.curve = sc; pp.scale_curve = sct
		pp.color_ramp = fx._ramp(Color(1, 0.85, 0.5, 1), Color(0.6, 0.1, 0.02, 0))
		parts.process_material = pp
		var q := QuadMesh.new(); q.size = Vector2(1.1, 1.1); q.material = fx._part_mat(Color(1.0, 0.45, 0.12), 4.0, 1.5)
		parts.draw_pass_1 = q
		parts.amount = 70; parts.lifetime = 0.4; parts.local_coords = false; parts.emitting = false
		parts.set("use_fixed_seed", true); parts.set("seed", 50 + sx)
		parts.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		parts.position = Vector3(0, -1.1, 0)
		j.add_child(parts)
		jets.append({"flame": fl[0], "core": fl[1], "parts": parts, "node": j})
	jet_light = OmniLight3D.new(); jet_light.light_color = Color(1, 0.5, 0.15); jet_light.omni_range = 16.0; jet_light.light_energy = 0.0
	jet_light.position = Vector3(0, -0.5, 3.2); torso.add_child(jet_light)
	# antenna + sensor
	_cyl(torso, 0.04, 0.07, 2.4, Vector3(-1.2, 3.4, 1.4), m_dark, Vector3(-8, 0, 0), 6)
	_sph(torso, 0.09, Vector3(-1.2, 4.6, 1.57), red_light)
	_cyl(torso, 0.3, 0.05, 0.25, Vector3(-0.6, 2.7, 1.2), m_frame, Vector3(-30, 0, 0), 12)
	# --- shoulder railgun (right) ---
	gun = Node3D.new(); gun.position = Vector3(2.55, 2.95, 0.05); torso.add_child(gun)
	_cyl(gun, 0.42, 0.42, 1.0, Vector3(-0.45, -0.35, 0.3), m_frame, Vector3(0, 0, 90), 16)
	_cb(gun, Vector3(1.05, 0.95, 2.8), Vector3(0, 0, 0.5), hull_m, Vector3.ZERO, 0.22, Vector2(0.85, 0.9))
	_cb(gun, Vector3(0.75, 0.35, 1.8), Vector3(0, 0.6, 0.6), m_frame, Vector3.ZERO, 0.1)
	for i in 3:
		_cb(gun, Vector3(0.6, 0.06, 0.08), Vector3(0, 0.79, 0.0 + i * 0.45), m_cyan, Vector3.ZERO, 0.02)
	_cb(gun, Vector3(1.08, 0.2, 2.2), Vector3(0, -0.1, 0.5), m_stripe, Vector3.ZERO, 0.05)
	for sx in [-1, 1]:
		_cb(gun, Vector3(0.2, 0.62, 5.4), Vector3(sx * 0.28, 0.0, -2.75), m_frame, Vector3.ZERO, 0.07)
	_cyl(gun, 0.12, 0.12, 5.0, Vector3(0, -0.36, -2.6), m_dark, Vector3(90, 0, 0), 10)
	for i in 6:
		_torus(gun, 0.3, 0.38, Vector3(0, 0, -1.1 - i * 0.72), m_cyan, Vector3(90, 0, 0))
	_cb(gun, Vector3(0.95, 0.85, 0.6), Vector3(0, 0, -5.55), m_frame, Vector3.ZERO, 0.14)
	_cb(gun, Vector3(1.15, 0.22, 0.35), Vector3(0, 0.0, -5.55), m_dark, Vector3.ZERO, 0.05)
	gun_muzzle = Node3D.new(); gun_muzzle.position = Vector3(0, 0, -6.0); gun.add_child(gun_muzzle)
	# --- missile pod (left) ---
	pod = Node3D.new(); pod.position = Vector3(-2.6, 3.0, 0.2); torso.add_child(pod)
	_cyl(pod, 0.38, 0.38, 0.9, Vector3(0.5, -0.35, 0), m_frame, Vector3(0, 0, 90), 16)
	_cb(pod, Vector3(1.5, 1.35, 2.0), Vector3.ZERO, hull_m, Vector3.ZERO, 0.22, Vector2(0.9, 0.95))
	_cb(pod, Vector3(1.55, 0.2, 1.6), Vector3(0, 0.62, 0.15), m_stripe, Vector3.ZERO, 0.06)
	_cb(pod, Vector3(1.3, 1.1, 0.2), Vector3(0, 0, -1.02), m_frame, Vector3.ZERO, 0.06)
	var tube_glow := _emat(Color(1, 0.22, 0.08), 3.0)
	for ix in 3:
		for iy in 3:
			var tp := Vector3(-0.4 + ix * 0.4, -0.36 + iy * 0.36, -1.12)
			_cyl(pod, 0.14, 0.14, 0.12, tp, m_dark, Vector3(90, 0, 0), 10)
			_cyl(pod, 0.08, 0.08, 0.13, tp, tube_glow, Vector3(90, 0, 0), 8)
	# --- legs ---
	for sx in [-1, 1]:
		var leg := {}
		leg.side = sx
		leg.thigh = _seg2(Vector3(1.0, 1.05, 3.0), hull_m, accent, true)
		leg.shin = _seg2(Vector3(0.8, 0.85, 3.2), hull_m, m_frame, false)
		leg.tarsus = _seg2(Vector3(0.55, 0.55, 1.7), m_frame, m_frame, false)
		leg.piston = _piston()
		leg.knee = Node3D.new(); add_child(leg.knee)
		_cyl(leg.knee, 0.6, 0.6, 1.15, Vector3.ZERO, m_frame, Vector3(0, 0, 90), 18)
		_cyl(leg.knee, 0.35, 0.35, 1.3, Vector3.ZERO, accent, Vector3(0, 0, 90), 12)
		leg.ankle = Node3D.new(); add_child(leg.ankle)
		_cyl(leg.ankle, 0.42, 0.42, 0.85, Vector3.ZERO, m_frame, Vector3(0, 0, 90), 14)
		var foot := Node3D.new(); add_child(foot)
		_cyl(foot, 0.55, 0.65, 0.4, Vector3(0, 0.25, 0), m_frame, Vector3.ZERO, 16)
		for t in 3:
			var ang := (t - 1) * 28.0
			var toe := Node3D.new(); toe.rotation_degrees = Vector3(0, -ang, 0); foot.add_child(toe)
			_cb(toe, Vector3(0.48, 0.38, 1.7), Vector3(0, 0.2, -0.95), hull_m, Vector3(-4, 0, 0), 0.12, Vector2(0.7, 0.8))
			_cb(toe, Vector3(0.5, 0.14, 0.5), Vector3(0, 0.08, -1.75), m_dark, Vector3(0, 0, 0), 0.05)
		_cb(foot, Vector3(0.45, 0.35, 1.1), Vector3(0, 0.2, 0.75), m_frame, Vector3(6, 0, 0), 0.1)
		leg.foot = foot
		leg.plant = Vector3.ZERO
		leg.from = Vector3.ZERO
		leg.to = Vector3.ZERO
		leg.stepping = false
		leg.st = 0.0
		legs.append(leg)
	# collapse rigid part groups into single multi-surface meshes (far fewer render instances)
	for n in [hips, torso, head, gun, pod]:
		MeshGen.merge_static(n)
	for j in jets:
		MeshGen.merge_static(j.node)
	for leg in legs:
		for key in ["thigh", "shin", "tarsus", "piston", "knee", "ankle"]:
			MeshGen.merge_static(leg[key])
		MeshGen.merge_static(leg.foot, true)

func _seg2(size: Vector3, mat: Material, mat2: Material, armored: bool) -> Node3D:
	var n := Node3D.new(); add_child(n)
	_cb(n, size, Vector3.ZERO, mat, Vector3.ZERO, minf(size.x, size.y) * 0.22)
	if armored:
		_cb(n, Vector3(size.x * 1.15, size.y * 0.35, size.z * 0.75), Vector3(0, size.y * 0.55, -size.z * 0.05), mat, Vector3.ZERO, 0.1)
		_cb(n, Vector3(size.x * 0.4, size.y * 0.12, size.z * 0.6), Vector3(0, size.y * 0.75, -size.z * 0.05), mat2, Vector3.ZERO, 0.03)
		_cb(n, Vector3(size.x * 1.25, size.y * 0.5, size.z * 0.35), Vector3(0, size.y * 0.25, size.z * 0.3), mat, Vector3.ZERO, 0.12)
	else:
		_cb(n, Vector3(size.x * 1.12, size.y * 0.3, size.z * 0.55), Vector3(0, -size.y * 0.5, size.z * 0.1), mat2, Vector3.ZERO, 0.08)
	return n

func _piston() -> Node3D:
	var n := Node3D.new(); add_child(n)
	_cyl(n, 0.16, 0.16, 1.0, Vector3.ZERO, m_dark, Vector3(90, 0, 0), 8)
	_cyl(n, 0.09, 0.09, 1.0, Vector3(0, 0, -0.5), _mat(Color(0.75, 0.75, 0.78), 1.0, 0.2), Vector3(90, 0, 0), 8)
	return n

func place_feet_initial() -> void:
	for leg in legs:
		var p := _foot_rest(leg)
		leg.plant = p; leg.from = p; leg.to = p; leg.stepping = false

func _foot_rest(leg: Dictionary) -> Vector3:
	var b := Basis(Vector3.UP, heading)
	var p := global_position + b * Vector3(leg.side * 1.7, 0, 0.2)
	p.y = Terrain.height(p.x, p.z)
	return p

func _place_seg(n: Node3D, a: Vector3, b: Vector3, up_hint: Vector3) -> void:
	var z := (a - b).normalized()
	var x := (up_hint - z * up_hint.dot(z))
	if x.length() < 0.05: x = Vector3.RIGHT
	x = x.normalized()
	var y := z.cross(x)
	n.global_transform = Transform3D(Basis(x, y, z), (a + b) * 0.5)

func fwd() -> Vector3:
	return Basis(Vector3.UP, heading) * Vector3.FORWARD

func aim_dir() -> Vector3:
	return Vector3(-sin(aim_yaw) * cos(aim_pitch), sin(aim_pitch), -cos(aim_yaw) * cos(aim_pitch)).normalized()

func update_mech(dt: float) -> void:
	anim_t += dt
	# --- locomotion ---
	var ab := Basis(Vector3.UP, aim_yaw)
	var want := ab * Vector3(move_input.x, 0, -move_input.y)
	if want.length() > 1.0: want = want.normalized()
	var spd := 13.0 if sprint else 7.5
	var target_v := want * spd
	var accel := 6.0 if grounded else 2.0
	vel.x = lerpf(vel.x, target_v.x, 1.0 - exp(-accel * dt))
	vel.z = lerpf(vel.z, target_v.z, 1.0 - exp(-accel * dt))
	var hv := Vector2(vel.x, vel.z)
	if hv.length() > 0.8:
		var want_heading := atan2(-vel.x, -vel.z)
		heading = lerp_angle(heading, want_heading, 1.0 - exp(-3.0 * dt))
	# jets / gravity
	if jet_time > 0.0:
		jet_time -= dt
		vel.y += 30.0 * dt
		jet_power = lerpf(jet_power, 1.0, 1.0 - exp(-14.0 * dt))
	else:
		jet_power = lerpf(jet_power, 0.0, 1.0 - exp(-6.0 * dt))
	if drop_mode:
		jet_power = maxf(jet_power, 0.85)
		vel.y = maxf(vel.y - 24.0 * dt, -16.0)
	else:
		vel.y -= 26.0 * dt
	var pos := global_position + vel * dt
	var gh := Terrain.height(pos.x, pos.z)
	# soft-block steep walls
	var cur_h := Terrain.height(global_position.x, global_position.z)
	if grounded and gh - cur_h > 1.6 * maxf(dt * 60.0, 1.0) and jet_time <= 0.0:
		pos.x = global_position.x; pos.z = global_position.z
		vel.x *= 0.2; vel.z *= 0.2; gh = cur_h
	var was_grounded := grounded
	if pos.y <= gh:
		pos.y = gh
		if not was_grounded and air_time > 0.25:
			_land(vel.y)
		vel.y = 0.0
		grounded = true
		air_time = 0.0
		drop_mode = false
	else:
		if grounded and pos.y - gh < 0.6 and vel.y <= 0.0:
			pos.y = gh  # stick to slopes
		else:
			grounded = false
			air_time += dt
	global_position = pos
	rotation.y = heading
	# torso aim
	var rel := wrapf(aim_yaw - heading, -PI, PI)
	rel = clampf(rel, -1.9, 1.9)
	torso.rotation.y = lerp_angle(torso.rotation.y, rel, 1.0 - exp(-10.0 * dt))
	gun.rotation.x = lerpf(gun.rotation.x, clampf(aim_pitch, -0.4, 0.5), 1.0 - exp(-10.0 * dt))
	pod.rotation.x = gun.rotation.x * 0.5
	# body bob spring
	bob_v += (-bob * 60.0 - bob_v * 9.0) * dt
	bob += bob_v * dt
	recoil = lerpf(recoil, 0.0, 1.0 - exp(-7.0 * dt))
	hips.position = Vector3(0, 5.0 + bob - (0.25 if grounded else -0.1) * clampf(hv.length() / 10.0, 0, 1), recoil * 0.8)
	hips.rotation.x = -recoil * 0.12 + clampf(hv.length() / 14.0, 0, 1) * -0.08
	var sway_t := 0.0
	for leg in legs:
		if leg.stepping: sway_t = -float(leg.side) * 0.06 * clampf(hv.length() / 7.0, 0.3, 1.0)
	sway = lerpf(sway, sway_t, 1.0 - exp(-6.0 * dt))
	hips.rotation.z = sway
	torso.rotation.z = -sway * 0.6
	torso.position.z = recoil * 0.6
	# --- legs ---
	_update_legs(dt, hv.length())
	# --- jets fx ---
	for j in jets:
		var L := 0.3 + jet_power * 5.5
		var flick := 1.0 + sin(anim_t * 61.0 + (j.node as Node3D).position.x) * 0.06
		var f: MeshInstance3D = j.flame
		f.scale = Vector3(1.0 + jet_power * 0.35, L * flick, 1.0 + jet_power * 0.35)
		f.position = Vector3(0, -1.05 - L * flick * 0.5, 0)
		f.visible = jet_power > 0.03
		var c: MeshInstance3D = j.core
		c.scale = Vector3(1.0, L * 0.55, 1.0)
		c.position = Vector3(0, -1.05 - L * 0.55 * 0.5, 0)
		c.visible = jet_power > 0.03
		(j.parts as GPUParticles3D).emitting = jet_power > 0.3
	m_jet.emission_energy_multiplier = 4.0 + jet_power * 16.0
	jet_light.light_energy = jet_power * 12.0
	if audio: audio.jet_level = jet_power * 0.9
	# --- weapons ---
	heat = maxf(heat - 20.0 * dt, 0.0)
	orbital_cd = maxf(orbital_cd - dt, 0.0)
	var ch := 0.0
	if charge >= 0.0:
		charge += dt
		ch = clampf(charge / 0.45, 0.0, 1.0)
		if charge >= 0.45:
			charge = -1.0
			_fire_rail()
	m_cyan.emission_energy_multiplier = 3.0 + ch * 22.0 + heat * 0.06 + sin(anim_t * 3.0) * 0.6
	m_cyan.emission = Color(0.3, 0.85, 1.0).lerp(Color(1, 1, 1), ch * 0.6)

func _update_legs(dt: float, speed: float) -> void:
	var b := Basis(Vector3.UP, heading)
	var any_step := false
	for leg in legs:
		if leg.stepping: any_step = true
	for li in legs.size():
		var leg: Dictionary = legs[li]
		var rest := global_position + b * Vector3(leg.side * 1.7, 0, 0.2)
		if not grounded:
			var tuck := global_position + b * Vector3(leg.side * 1.6, 1.4, -0.6)
			leg.plant = leg.plant.lerp(tuck, 1.0 - exp(-8.0 * dt))
			leg.stepping = false
		else:
			var lead := Vector3(vel.x, 0, vel.z) * 0.32
			var desired := rest + lead
			desired.y = Terrain.height(desired.x, desired.z)
			if leg.stepping:
				leg.st += dt / clampf(0.42 - speed * 0.012, 0.24, 0.42)
				var k := clampf(leg.st, 0.0, 1.0)
				leg.to = leg.to.lerp(desired, 0.15)
				var e := k * k * (3.0 - 2.0 * k)
				var p: Vector3 = (leg.from as Vector3).lerp(leg.to, e)
				p.y += sin(k * PI) * (0.7 + speed * 0.05)
				leg.plant = p
				if k >= 1.0:
					leg.stepping = false
					leg.plant = leg.to
					var s := clampf(speed / 8.0, 0.35, 1.3)
					bob_v -= 2.2 * s
					footstep.emit(leg.to, s)
			else:
				var gdist := Vector2(leg.plant.x - desired.x, leg.plant.z - desired.z).length()
				var thresh := 1.1 if speed > 0.5 else 0.6
				var other: Dictionary = legs[1 - li]
				if gdist > thresh and not other.stepping and not any_step:
					leg.stepping = true; leg.st = 0.0; leg.from = leg.plant; leg.to = desired
					any_step = true
				elif leg.plant.y < Terrain.height(leg.plant.x, leg.plant.z) - 0.5 or leg.plant.distance_to(rest) > 6.0:
					leg.plant = desired
		# IK
		var hip: Vector3 = hips.global_transform * Vector3(leg.side * 1.5, 0, 0)
		var foot: Vector3 = leg.plant
		var fb := b
		var ankle := foot + Vector3.UP * 1.5 + fb * Vector3(0, 0, 0.55)
		var l1 := 3.0; var l2 := 3.2
		var d := hip.distance_to(ankle)
		var dc := clampf(d, 0.5, l1 + l2 - 0.05)
		var dirv := (ankle - hip) / maxf(d, 0.001)
		var a := (l1 * l1 - l2 * l2 + dc * dc) / (2.0 * dc)
		var h := sqrt(maxf(l1 * l1 - a * a, 0.0))
		var pole := fb * Vector3(0, 0, -1)  # knee forward, ankle back => reverse joint silhouette
		var bend := (pole - dirv * pole.dot(dirv)).normalized()
		var knee := hip + dirv * a + bend * h
		var ank2 := hip + dirv * dc
		var side_v := fb * Vector3(1, 0, 0)
		_place_seg(leg.thigh, hip, knee, side_v)
		_place_seg(leg.shin, knee, ank2, side_v)
		_place_seg(leg.tarsus, ank2, foot + Vector3.UP * 0.45, side_v)
		var kb: Basis = (leg.thigh as Node3D).global_transform.basis
		(leg.knee as Node3D).global_transform = Transform3D(kb, knee)
		(leg.ankle as Node3D).global_transform = Transform3D((leg.shin as Node3D).global_transform.basis, ank2)
		# hydraulic piston: thigh rear -> shin mid
		var pa: Vector3 = hip.lerp(knee, 0.35) - kb.y * 0.75
		var pb: Vector3 = knee.lerp(ank2, 0.55) - (leg.shin as Node3D).global_transform.basis.y * 0.6
		_place_seg(leg.piston, pa, pb, side_v)
		var pn: Node3D = leg.piston
		pn.global_transform.basis = pn.global_transform.basis.scaled(Vector3(1, 1, pa.distance_to(pb)))
		var fnode: Node3D = leg.foot
		var n := Terrain.normal_at(foot.x, foot.z) if grounded else Vector3.UP
		var fz := (fb * Vector3(0, 0, 1))
		var fx_ := n.cross(fz).normalized()
		fz = fx_.cross(n)
		var fbasis := Basis(fx_, n, fz)
		if leg.stepping:
			var k := clampf(leg.st, 0.0, 1.0)
			fbasis = fbasis * Basis(Vector3.RIGHT, -sin(k * PI) * 0.35 + sin(k * TAU) * 0.12)
		elif not grounded:
			fbasis = fbasis * Basis(Vector3.RIGHT, -0.45)
		fnode.global_transform = Transform3D(fbasis, foot)

func _land(vy: float) -> void:
	var s := clampf(-vy / 15.0, 0.5, 1.6)
	bob_v -= 7.0 * s
	cam_kick = 0.8 * s
	if fx:
		fx.emit("dust", global_position + Vector3.UP * 0.3, 2.2 * s)
		fx.ring(global_position + Vector3.UP * 0.4, Vector3.UP, 16.0 * s, Color(1.0, 0.55, 0.25), 0.7, 1.5, 0.05)
		fx.shake = maxf(fx.shake, 0.7 * s)
	if audio: audio.play_sfx("land", 1.0 * s)
	for leg in legs:
		var p := _foot_rest(leg)
		leg.plant = p; leg.stepping = false

func jump() -> void:
	if grounded or jet_time > 0.0:
		if grounded:
			vel.y = 9.0
			grounded = false
			if fx: fx.emit("dust", global_position + Vector3.UP * 0.3, 1.8)
		jet_time = 1.0

func fire_rail() -> bool:
	if charge >= 0.0 or heat > 70.0: return false
	charge = 0.0
	if audio: audio.play_sfx("charge", 0.9)
	return true

func _fire_rail() -> void:
	var from := gun_muzzle.global_position
	var dir: Vector3
	if has_aim_target:
		dir = (aim_target - from).normalized()
	else:
		dir = aim_dir()
	var max_d := 260.0
	var hit := Terrain.raycast(from, dir, max_d)
	var d := from.distance_to(hit)
	# drones along the ray (piercing)
	var _killed := 0
	if main:
		for dr in main.drones.duplicate():
			if not is_instance_valid(dr) or dr.dead: continue
			var rel: Vector3 = dr.global_position - from
			var t := rel.dot(dir)
			if t < 0.0 or t > d: continue
			if (rel - dir * t).length() < 2.6:
				dr.kill()
				_killed += 1
	# layered beam: white-hot core, cyan sheath, wide ionized afterglow that lingers and expands
	fx.beam(from, hit, Color(0.85, 0.97, 1.0), 0.18, 0.35, 12.0)
	fx.beam(from, hit, Color(0.35, 0.8, 1.0), 0.55, 0.55, 5.0, 0.6)
	fx.beam(from, hit, Color(0.3, 0.6, 1.0), 1.1, 0.9, 1.2, 1.5)
	fx.ring(from + dir * 0.5, dir, 3.0, Color(0.6, 0.92, 1.0), 0.3, 7.0, 0.1)
	fx.ring(from + dir * 4.0, dir, 2.0, Color(0.6, 0.92, 1.0), 0.35, 5.0, 0.08)
	fx.ring(from + dir * 9.0, dir, 1.4, Color(0.6, 0.92, 1.0), 0.4, 4.0, 0.08)
	fx.dome(from, 1.6, Color(0.6, 0.9, 1.0), 0.14, 3.0)
	fx.flash(from, Color(0.6, 0.9, 1.0), 10.0, 24.0, 0.2)
	fx.flash(hit, Color(0.6, 0.9, 1.0), 26.0, 30.0, 0.45)
	var segs := mini(int(d / 18.0), 6)
	for i in segs:
		fx.emit("spark_cyan", from + dir * (12.0 + i * 18.0), 0.45)
	fx.emit("spark_cyan", hit, 1.6)
	fx.emit("spark", hit, 1.2)
	fx.emit("debris", hit, 0.8)
	fx.emit("smoke", hit, 0.4)
	fx.dome(hit, 5.0, Color(0.5, 0.85, 1.0), 0.35, 6.0)
	fx.ring(hit + Vector3.UP * 0.3, Vector3.UP, 12.0, Color(0.5, 0.85, 1.0), 0.6, 4.0, 0.07)
	fx.emit("dust", hit, 1.4)
	fx.shake = maxf(fx.shake, 0.55)
	recoil = 1.0
	cam_kick = 0.5
	vel -= Vector3(dir.x, 0, dir.z) * 3.0
	heat += 34.0
	if audio: audio.play_sfx("rail", 1.0)
