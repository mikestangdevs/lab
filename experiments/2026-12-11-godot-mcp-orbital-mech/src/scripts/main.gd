extends Node3D
## Orbital Mech Extraction — world builder, game loop, cinematic demo director, bench.

const SKY := preload("res://shaders/sky.gdshader")
const TERRAIN := preload("res://shaders/terrain.gdshader")
const DEMO_FRAMES := 1500
const DEMO_LEN := 25.0

@onready var cam: Camera3D = $Camera
@onready var sun: DirectionalLight3D = $Sun
@onready var world_env: WorldEnvironment = $WorldEnvironment
@onready var audio: SynthAudio = $Audio
@onready var ui: CanvasLayer = $UI

var fx: FX
var mech: Mech
var hud: HUD
var drones: Array = []
var bolts: Array = []
var demo := false
var bench := false
var compat := false
var time := 0.0
var frame := 0
var wave := 1
var extract_time := 180.0
var letterbox := 0.0
var title_a := 0.0
var message := ""
var message_t := 0.0
var crosshair_pos := Vector2(960, 540)
var lock_t := 0.0
var lock_pos := Vector2.ZERO
var lock_target: Node3D
var orb_marker_t := 0.0
var orb_marker_pos := Vector2.ZERO
var orb_charge_left := 0.0
var orb_target := Vector3.ZERO
var orb_state := 0     # 0 idle, 1 targeting, 2 beam
var orb_t := 0.0
var orb_laser: MeshInstance3D
var orb_ring: MeshInstance3D
var orb_light: OmniLight3D
var beacon_beam: MeshInstance3D
var beacon_light: OmniLight3D
var rng := RandomNumberGenerator.new()
var cam_pos := Vector3.ZERO
var cam_look := Vector3.ZERO
var cam_shot := -1
var cam_yaw := 0.0
var cam_pitch := -0.12
var wave_timer := 6.0
var dust_storm: GPUParticles3D
var dust_streaks: GPUParticles3D
var fps_samples: Array = []
var bench_min := 1e9
var swarm_point := Vector3.ZERO
var dead_t := -1.0
var touch: Control
var mouse_captured := false
var terr_mat: ShaderMaterial
var movie := false
var playtest := false
var _pt_log := 0.0
var extracted := false
var kills := 0
var cam_heading := 0.0
var worst_dt := 0.0
var _sec := [0, 0, 0, 0, 0]
var _dbg_acc := [0.0, 0.0, 0.0, 0.0, 0, 0.0]
var worst_t := 0.0

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	demo = args.has("--demo") or args.has("--bench")
	bench = args.has("--bench")
	playtest = args.has("--playtest")
	movie = OS.get_cmdline_args().has("--write-movie") or Engine.get_write_movie_path() != ""
	compat = RenderingServer.get_current_rendering_method() != "forward_plus" or OS.has_feature("web")
	rng.seed = 4242
	if bench:
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		Engine.max_fps = 0
	_setup_input()
	Terrain.init_noise()
	fx = FX.new(); add_child(fx)
	_build_environment()
	_build_world()
	mech = Mech.new(); mech.fx = fx; mech.audio = audio; mech.main = self
	add_child(mech)
	mech.build()
	mech.footstep.connect(_on_footstep)
	hud = HUD.new(); hud.main = self; ui.add_child(hud)
	swarm_point = Vector3(Terrain.center_x(-40.0), 0, -40.0)
	swarm_point.y = Terrain.height(swarm_point.x, swarm_point.z)
	if demo:
		var z0 := 50.0
		var x0 := Terrain.center_x(z0)
		mech.global_position = Vector3(x0, Terrain.height(x0, z0) + 24.0, z0)
		mech.vel = Vector3(0, -4, 0)
		mech.grounded = false
		mech.drop_mode = true
		mech.heading = 0.0; mech.aim_yaw = 0.0
		mech.place_feet_initial()
		letterbox = 1.0
	else:
		var z0 := 50.0
		var x0 := Terrain.center_x(z0)
		mech.global_position = Vector3(x0, Terrain.height(x0, z0), z0)
		mech.place_feet_initial()
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
		mouse_captured = true
		if OS.has_feature("web") and DisplayServer.is_touchscreen_available():
			var ts := load("res://scripts/touch.gd")
			touch = ts.new(); touch.main = self; ui.add_child(touch)
		message = "REACH THE EXTRACTION BEACON — HOLD THE LZ"; message_t = 4.0
	cam_pos = mech.global_position + Vector3(0, 12, 20)
	cam_look = mech.global_position

func _setup_input() -> void:
	var keys := {"fwd": KEY_W, "back": KEY_S, "left": KEY_A, "right": KEY_D, "jump": KEY_SPACE, "sprint": KEY_SHIFT, "strike": KEY_Q}
	for a in keys:
		if not InputMap.has_action(a):
			InputMap.add_action(a)
			var e := InputEventKey.new(); e.physical_keycode = keys[a]
			InputMap.action_add_event(a, e)
	if not InputMap.has_action("fire"):
		InputMap.add_action("fire")
		var mb := InputEventMouseButton.new(); mb.button_index = MOUSE_BUTTON_LEFT
		InputMap.action_add_event("fire", mb)
		var mb2 := InputEventMouseButton.new(); mb2.button_index = MOUSE_BUTTON_RIGHT
		InputMap.action_add_event("strike", mb2)

# ---------------------------------------------------------------- world
func _build_environment() -> void:
	var env := Environment.new()
	var sm := ShaderMaterial.new(); sm.shader = SKY
	var sky := Sky.new(); sky.sky_material = sm
	sky.radiance_size = Sky.RADIANCE_SIZE_256
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_color = Color(0.36, 0.34, 0.62)
	env.ambient_light_sky_contribution = 0.45
	env.ambient_light_energy = 0.42
	env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 0.9
	env.tonemap_white = 6.0
	env.glow_enabled = true
	env.glow_intensity = 0.7
	env.glow_strength = 1.1
	env.glow_bloom = 0.08
	env.glow_hdr_threshold = 1.3
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SOFTLIGHT if compat else Environment.GLOW_BLEND_MODE_ADDITIVE
	env.set_glow_level(0, 0.0); env.set_glow_level(1, 1.0); env.set_glow_level(2, 1.0); env.set_glow_level(3, 0.8); env.set_glow_level(4, 0.45); env.set_glow_level(5, 0.2)
	env.fog_enabled = true
	env.fog_light_color = Color(0.50, 0.30, 0.42)
	env.fog_light_energy = 1.0
	env.fog_sun_scatter = 0.12
	env.fog_density = 0.0028 if not compat else 0.0065
	env.fog_aerial_perspective = 0.5
	env.fog_sky_affect = 0.25
	env.fog_height = 6.0
	env.fog_height_density = 0.02
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.15
	env.adjustment_saturation = 1.05
	if not compat:
		env.volumetric_fog_enabled = true
		env.volumetric_fog_density = 0.003
		env.volumetric_fog_albedo = Color(0.85, 0.55, 0.5)
		env.volumetric_fog_emission = Color(0.06, 0.02, 0.02)
		env.volumetric_fog_anisotropy = 0.1
		env.volumetric_fog_length = 180.0
		env.volumetric_fog_sky_affect = 0.0
		env.ssao_enabled = true
		env.ssao_radius = 2.0
		env.ssao_intensity = 1.6
	var dbg := OS.get_cmdline_user_args()
	if dbg.has("--x-novol"): env.volumetric_fog_enabled = false
	if dbg.has("--x-nossao"): env.ssao_enabled = false
	if dbg.has("--x-noglow"): env.glow_enabled = false
	world_env.environment = env
	var sun_dir := Vector3(0.52, 0.11, -0.85).normalized()
	sun.global_transform = Transform3D(Basis.looking_at(-sun_dir, Vector3.UP), Vector3(0, 100, 0))
	sun.light_color = Color(1.0, 0.62, 0.36)
	sun.light_energy = 2.3
	sun.shadow_enabled = true
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	sun.directional_shadow_max_distance = 260.0
	sun.shadow_blur = 1.2
	if OS.get_cmdline_user_args().has("--x-noshadow"): sun.shadow_enabled = false
	sun.light_volumetric_fog_energy = 0.3
	var fill := DirectionalLight3D.new()
	var fdir := Vector3(-0.6, 0.5, 0.6).normalized()
	fill.global_transform = Transform3D(Basis.looking_at(-fdir, Vector3.UP), Vector3.ZERO)
	fill.light_color = Color(0.45, 0.55, 0.9)
	fill.light_energy = 0.42
	fill.light_volumetric_fog_energy = 0.0
	add_child(fill)

func _outer_terrain(mat: Material) -> MeshInstance3D:
	var nz := FastNoiseLite.new(); nz.seed = 4040; nz.frequency = 0.004; nz.fractal_octaves = 4
	var N := 90
	var span := 3200.0
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var pts := PackedVector3Array(); pts.resize((N + 1) * (N + 1))
	for j in N + 1:
		for i in N + 1:
			var x := -span * 0.5 + span * i / N
			var z := -span * 0.5 + span * j / N - 40.0
			# outside the playable terrain rectangle rise into ridges; inside sink away
			var ox := maxf(absf(x) - 240.0, 0.0); var oz := maxf(absf(z + 40.0) - 250.0, 0.0)
			var o := sqrt(ox * ox + oz * oz)
			var h := 40.0 + nz.get_noise_2d(x, z) * 70.0 + smoothstep(0.0, 600.0, o) * 60.0
			h = lerpf(-60.0, h, smoothstep(0.0, 40.0, o))
			pts[j * (N + 1) + i] = Vector3(x, h, z)
	for j in N:
		for i in N:
			var a := pts[j * (N + 1) + i]; var b := pts[j * (N + 1) + i + 1]
			var c := pts[(j + 1) * (N + 1) + i]; var d := pts[(j + 1) * (N + 1) + i + 1]
			for tri in [[a, b, c], [b, d, c]]:
				var nn: Vector3 = (tri[1] - tri[0]).cross(tri[2] - tri[0]).normalized()
				if nn.y < 0: nn = -nn
				for v in [tri[0], tri[2], tri[1]] if ((tri[1] - tri[0]).cross(tri[2] - tri[0])).y > 0 else tri:
					st.set_normal(nn); st.add_vertex(v)
	var mi := MeshInstance3D.new(); mi.mesh = st.commit(); mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi

func _mat(c: Color, metal := 0.0, rough := 0.8) -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); m.albedo_color = c; m.metallic = metal; m.roughness = rough
	return m

func _emat(c: Color, e: float) -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); m.albedo_color = c * 0.2
	m.emission_enabled = true; m.emission = c; m.emission_energy_multiplier = e
	return m

func _mesh(mesh: Mesh, mat: Material, pos: Vector3, rot := Vector3.ZERO, sc := Vector3.ONE, parent: Node3D = null) -> MeshInstance3D:
	var mi := MeshInstance3D.new(); mi.mesh = mesh; mi.material_override = mat
	(parent if parent else self).add_child(mi)
	mi.position = pos; mi.rotation_degrees = rot; mi.scale = sc
	return mi

func _build_world() -> void:
	# terrain
	var tm := ShaderMaterial.new(); tm.shader = TERRAIN
	var nz := FastNoiseLite.new(); nz.seed = 9; nz.frequency = 0.02; nz.fractal_octaves = 4
	var img := nz.get_seamless_image(512, 512)
	img.generate_mipmaps()
	tm.set_shader_parameter("noise_tex", ImageTexture.create_from_image(img))
	var terr := MeshInstance3D.new(); terr.mesh = Terrain.build_mesh(); terr.material_override = tm
	add_child(terr)
	# distant ridge ring (coarse outer terrain so the canyon never ends in void)
	terr_mat = tm
	add_child(_outer_terrain(tm))
	# terraced mesas / buttes: near rim giants + far silhouettes
	var r2 := RandomNumberGenerator.new(); r2.seed = 99
	var mesa_spots := []
	for i in 34:
		var ang := r2.randf_range(-PI, PI)
		var dist := r2.randf_range(230.0, 650.0)
		mesa_spots.append([Vector3(sin(ang) * dist, 0, -cos(ang) * dist - 40.0), r2.randf_range(30, 85), r2.randf_range(60, 170), r2.randi_range(2, 4)])
	# hand-placed hero mesas framing the canyon axis (visible from the demo shots)
	mesa_spots.append([Vector3(-70, 0, -330), 70, 150, 3])
	mesa_spots.append([Vector3(85, 0, -380), 60, 120, 3])
	mesa_spots.append([Vector3(-20, 0, -520), 110, 190, 4])
	mesa_spots.append([Vector3(-150, 0, -240), 55, 130, 2])
	mesa_spots.append([Vector3(130, 0, -200), 50, 110, 3])
	mesa_spots.append([Vector3(10, 0, 300), 80, 120, 3])
	for k in mesa_spots.size():
		var ms: Array = mesa_spots[k]
		var base: Vector3 = ms[0]
		base.y = -8.0
		var mi := _mesh(MeshGen.mesa(500 + k, ms[1], ms[2], ms[3]), tm, base, Vector3(0, r2.randf() * 360.0, 0), Vector3(1, 1, r2.randf_range(0.75, 1.3)))
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# hoodoo spires on the canyon shoulders
	for i in 22:
		var z := r2.randf_range(-170, 130)
		var side := -1.0 if i % 2 == 0 else 1.0
		if z > 15.0: z -= 160.0
		var x := Terrain.center_x(z) + side * r2.randf_range(30, 62)
		var h := Terrain.height(x, z)
		var spire := _mesh(MeshGen.mesa(900 + i, r2.randf_range(3.5, 7.5), r2.randf_range(18, 46), r2.randi_range(2, 3), 14), tm, Vector3(x, h - 2.0, z), Vector3(r2.randf_range(-4, 4), r2.randf() * 360, r2.randf_range(-4, 4)))
		spire.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	# sculpted boulders: 3 MultiMesh variants
	for v in 3:
		var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.mesh = MeshGen.rock(31 + v * 17)
		mm.instance_count = 220
		for i in mm.instance_count:
			var z := r2.randf_range(-210, 150)
			var x := Terrain.center_x(z) + r2.randf_range(-52, 52)
			if Vector2(x - Terrain.PAD.x, z - Terrain.PAD.z).length() < 22: x += 44
			if absf(x - Terrain.center_x(z)) < 7 and z > -64: x += 15 * signf(x - Terrain.center_x(z) + 0.01)
			var s := r2.randf_range(0.35, 2.0) * (2.6 if r2.randf() < 0.07 else 1.0)
			var b := Basis.from_euler(Vector3(r2.randf_range(-0.3, 0.3), r2.randf() * TAU, r2.randf_range(-0.3, 0.3))).scaled(Vector3(s * r2.randf_range(0.9, 1.6), s * r2.randf_range(0.6, 1.1), s))
			mm.set_instance_transform(i, Transform3D(b, Vector3(x, Terrain.height(x, z) - s * 0.15, z)))
		var mmi := MultiMeshInstance3D.new(); mmi.multimesh = mm
		mmi.material_override = tm
		add_child(mmi)
	# drifting dust banks (volumetric, Forward+ only)
	if not compat:
		var fsh := load("res://shaders/dustfog.gdshader")
		for f in 2:
			var fv := FogVolume.new()
			fv.shape = RenderingServer.FOG_VOLUME_SHAPE_BOX
			fv.size = Vector3(260, 26, 300)
			var fm := ShaderMaterial.new(); fm.shader = fsh
			fm.set_shader_parameter("density", 0.03 if f == 0 else 0.02)
			fm.set_shader_parameter("wind", Vector3(5.0, 0.0, 1.8) * (1.0 if f == 0 else 1.6))
			fv.material = fm
			add_child(fv)
			fv.position = Vector3(0, 9.0 + f * 6.0, -20.0 - f * 150.0)
	# crashed supply pods
	var podm := _mat(Color(0.55, 0.56, 0.58), 0.7, 0.4)
	var pods := [Vector3(12, 0, 30), Vector3(-14, 0, -8), Vector3(16, 0, -50)]
	for i in pods.size():
		var p: Vector3 = pods[i]
		p.x += Terrain.center_x(p.z)
		p.y = Terrain.height(p.x, p.z)
		var root := Node3D.new(); add_child(root)
		root.position = p + Vector3(0, 0.6, 0); root.rotation_degrees = Vector3(70 + i * 5, i * 70.0, 10)
		var c := CylinderMesh.new(); c.top_radius = 1.0; c.bottom_radius = 1.4; c.height = 4.0
		_mesh(c, podm, Vector3.ZERO, Vector3.ZERO, Vector3.ONE, root)
		var cone := CylinderMesh.new(); cone.top_radius = 0.2; cone.bottom_radius = 1.0; cone.height = 1.4
		_mesh(cone, podm, Vector3(0, 2.7, 0), Vector3.ZERO, Vector3.ONE, root)
		var ring_m := CylinderMesh.new(); ring_m.top_radius = 1.45; ring_m.bottom_radius = 1.45; ring_m.height = 0.3
		_mesh(ring_m, _emat(Color(1.0, 0.5, 0.1), 5.0), Vector3(0, -0.8, 0), Vector3.ZERO, Vector3.ONE, root)
		_mesh(ring_m, _mat(Color(0.9, 0.4, 0.08), 0.3, 0.5), Vector3(0, 0.9, 0), Vector3.ZERO, Vector3(0.85, 1, 0.85), root)
		var l := OmniLight3D.new(); l.light_color = Color(1, 0.5, 0.15); l.light_energy = 3.0; l.omni_range = 12.0
		l.position = p + Vector3(0, 2.5, 0); add_child(l)
	# extraction pad
	var pad := Terrain.PAD; pad.y = Terrain.height(pad.x, pad.z)
	var hexm := CylinderMesh.new(); hexm.top_radius = 12.0; hexm.bottom_radius = 13.0; hexm.height = 1.2; hexm.radial_segments = 6
	_mesh(hexm, _mat(Color(0.18, 0.19, 0.21), 0.7, 0.45), pad + Vector3(0, 0.3, 0))
	var ringm := TorusMesh.new(); ringm.inner_radius = 10.6; ringm.outer_radius = 11.0; ringm.rings = 48; ringm.ring_segments = 6
	_mesh(ringm, _emat(Color(1.0, 0.6, 0.15), 8.0), pad + Vector3(0, 0.95, 0))
	var ringm2 := TorusMesh.new(); ringm2.inner_radius = 5.0; ringm2.outer_radius = 5.3; ringm2.rings = 48; ringm2.ring_segments = 6
	_mesh(ringm2, _emat(Color(0.3, 0.85, 1.0), 8.0), pad + Vector3(0, 0.95, 0))
	for i in 6:
		var a := i * TAU / 6.0
		var bm := BoxMesh.new(); bm.size = Vector3(0.5, 0.15, 3.0)
		_mesh(bm, _emat(Color(1.0, 0.6, 0.15), 6.0), pad + Vector3(sin(a) * 8.0, 0.95, cos(a) * 8.0), Vector3(0, rad_to_deg(a), 0))
		# floodlight towers
		var tp := pad + Vector3(sin(a + 0.5) * 16.0, 0, cos(a + 0.5) * 16.0)
		tp.y = Terrain.height(tp.x, tp.z)
		var pole := CylinderMesh.new(); pole.top_radius = 0.15; pole.bottom_radius = 0.3; pole.height = 9.0; pole.radial_segments = 6
		_mesh(pole, _mat(Color(0.15, 0.15, 0.16), 0.8, 0.4), tp + Vector3(0, 4.5, 0))
		var lamp := BoxMesh.new(); lamp.size = Vector3(1.2, 0.4, 0.6)
		_mesh(lamp, _emat(Color(1.0, 0.85, 0.6), 10.0), tp + Vector3(0, 9.0, 0))
		if i % 2 == 0:
			var sl := SpotLight3D.new(); sl.light_color = Color(1.0, 0.8, 0.55); sl.light_energy = 12.0
			sl.spot_range = 40.0; sl.spot_angle = 40.0; sl.light_volumetric_fog_energy = 1.5
			add_child(sl)
			sl.global_transform = Transform3D(Basis.looking_at((pad - tp - Vector3(0, 9, 0)).normalized(), Vector3.UP), tp + Vector3(0, 9.2, 0))
	# beacon
	var bc := CylinderMesh.new(); bc.top_radius = 1.0; bc.bottom_radius = 1.0; bc.height = 600.0; bc.radial_segments = 16; bc.cap_top = false; bc.cap_bottom = false
	beacon_beam = MeshInstance3D.new(); beacon_beam.mesh = bc
	var bmat := ShaderMaterial.new(); bmat.shader = FX.ADD
	bmat.set_shader_parameter("color", Color(0.35, 0.85, 1.0)); bmat.set_shader_parameter("intensity", 1.6); bmat.set_shader_parameter("core_pow", 1.4); bmat.set_shader_parameter("scroll", 4.0)
	beacon_beam.material_override = bmat
	beacon_beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(beacon_beam)
	beacon_beam.position = pad + Vector3(0, 300, 0)
	beacon_beam.scale = Vector3(1.6, 1, 1.6)
	var core := CylinderMesh.new(); core.top_radius = 0.8; core.bottom_radius = 1.4; core.height = 3.0
	_mesh(core, _emat(Color(0.4, 0.9, 1.0), 10.0), pad + Vector3(0, 2.2, 0))
	beacon_light = OmniLight3D.new(); beacon_light.light_color = Color(0.35, 0.85, 1.0); beacon_light.omni_range = 45.0; beacon_light.light_energy = 6.0
	beacon_light.light_volumetric_fog_energy = 2.0
	beacon_light.position = pad + Vector3(0, 6, 0); add_child(beacon_light)
	# dust storm particles
	dust_storm = GPUParticles3D.new()
	var dp := ParticleProcessMaterial.new()
	dp.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX; dp.emission_box_extents = Vector3(70, 18, 70)
	dp.direction = Vector3(1, 0.05, 0.4); dp.spread = 12.0
	dp.initial_velocity_min = 6.0; dp.initial_velocity_max = 12.0; dp.gravity = Vector3.ZERO
	dp.scale_min = 3.0; dp.scale_max = 9.0
	var g := Gradient.new(); g.set_color(0, Color(1, 1, 1, 0)); g.add_point(0.3, Color(1, 1, 1, 1)); g.set_color(g.get_point_count() - 1, Color(1, 1, 1, 0))
	var gt := GradientTexture1D.new(); gt.gradient = g; dp.color_ramp = gt
	dust_storm.process_material = dp
	var dq := QuadMesh.new(); dq.size = Vector2(1, 1)
	var dm := ShaderMaterial.new(); dm.shader = FX.DUST; dm.set_shader_parameter("color", Color(0.85, 0.42, 0.25)); dm.set_shader_parameter("opacity", 0.16)
	dq.material = dm
	dust_storm.draw_pass_1 = dq
	dust_storm.amount = 500; dust_storm.lifetime = 8.0; dust_storm.preprocess = 8.0; dust_storm.local_coords = false
	dust_storm.visibility_aabb = AABB(Vector3(-100, -40, -100), Vector3(200, 80, 200))
	dust_storm.set("use_fixed_seed", true); dust_storm.set("seed", 7)
	dust_storm.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(dust_storm)
	dust_streaks = GPUParticles3D.new()
	var sp := ParticleProcessMaterial.new()
	sp.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX; sp.emission_box_extents = Vector3(40, 12, 40)
	sp.direction = Vector3(1, 0.0, 0.4); sp.spread = 4.0
	sp.initial_velocity_min = 22.0; sp.initial_velocity_max = 34.0; sp.gravity = Vector3.ZERO
	sp.scale_min = 0.05; sp.scale_max = 0.14
	sp.color_ramp = gt
	sp.particle_flag_align_y = true
	dust_streaks.process_material = sp
	var sq := BoxMesh.new(); sq.size = Vector3(0.6, 6.0, 0.6)
	var smt := _mat(Color(0.9, 0.55, 0.35)); smt.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED; smt.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	smt.vertex_color_use_as_albedo = true; smt.albedo_color = Color(1.0, 0.6, 0.4, 0.35)
	sq.material = smt
	dust_streaks.draw_pass_1 = sq
	dust_streaks.amount = 300; dust_streaks.lifetime = 2.5; dust_streaks.preprocess = 3.0; dust_streaks.local_coords = false
	dust_streaks.visibility_aabb = AABB(Vector3(-60, -30, -60), Vector3(120, 60, 120))
	dust_streaks.set("use_fixed_seed", true); dust_streaks.set("seed", 8)
	dust_streaks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(dust_streaks)
	# orbital strike visuals
	orb_light = OmniLight3D.new(); orb_light.light_color = Color(0.6, 0.85, 1.0); orb_light.omni_range = 120.0; orb_light.light_energy = 0.0
	orb_light.shadow_enabled = false; orb_light.light_volumetric_fog_energy = 0.25; add_child(orb_light)

# ---------------------------------------------------------------- drones / bolts
func spawn_drone(start: Vector3, anchor: Vector3, r: float, h: float, phase: float, spider: bool, fire_delay: float) -> Drone:
	var d := Drone.new()
	d.main = self
	add_child(d)
	d.build(spider)
	d.global_position = start
	d.start = start
	d.anchor = anchor
	d.orbit_r = r
	d.height_off = h
	d.orbit_phase = phase
	d.orbit_speed = 0.35 + fmod(phase * 3.7, 0.3)
	d.fire_timer = fire_delay
	d.rng_v = fmod(phase * 1.618, 1.0)
	drones.append(d)
	return d

func spawn_wave(n: int, anchor: Vector3, spread: float) -> void:
	for i in n:
		var side := -1.0 if i % 2 == 0 else 1.0
		var z := anchor.z + rng.randf_range(-40, 30)
		var start := Vector3(Terrain.center_x(z) + side * rng.randf_range(55, 80), 0, z)
		start.y = Terrain.height(start.x, start.z) + rng.randf_range(8, 20)
		spawn_drone(start, anchor, rng.randf_range(4.0, spread), rng.randf_range(4.0, 10.0), rng.randf() * TAU, i % 3 != 2, rng.randf_range(0.5, 3.0))

func on_drone_killed(d: Drone) -> void:
	drones.erase(d)
	kills += 1
	hud.hit_marker = 1.0
	fx.explosion(d.global_position, 1.0)
	audio.play_sfx("boom", 0.7)

func spawn_bolt(from: Vector3, to: Vector3) -> void:
	var mi := MeshInstance3D.new()
	var sm := SphereMesh.new(); sm.radius = 0.35; sm.height = 0.7; sm.radial_segments = 8; sm.rings = 4
	mi.mesh = sm
	mi.material_override = _bolt_mat()
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	var spread := 1.2 if demo else 2.6
	var off := Vector3(sin(time * 13.1 + from.x), sin(time * 7.7 + from.z) * 0.6, cos(time * 11.3 + from.y)) * spread
	var dir := (to + off - from).normalized()
	mi.global_transform = Transform3D(Basis.looking_at(dir, Vector3.UP).scaled(Vector3(0.8, 0.8, 6)), from)
	bolts.append({"n": mi, "v": dir * 55.0, "t": 0.0})
	audio.play_sfx("plasma", 0.5, 1.0 + fmod(from.x * 0.13, 0.3))
	fx.flash(from, Color(1, 0.15, 0.1), 4.0, 8.0, 0.15)

var _bm: ShaderMaterial
func _bolt_mat() -> ShaderMaterial:
	if _bm == null:
		_bm = ShaderMaterial.new(); _bm.shader = FX.ADD
		_bm.set_shader_parameter("color", Color(1.0, 0.12, 0.08)); _bm.set_shader_parameter("intensity", 9.0); _bm.set_shader_parameter("core_pow", 1.0)
	return _bm

func _update_bolts(dt: float) -> void:
	var i := bolts.size() - 1
	var mc := mech.global_position + Vector3.UP * 5.0
	while i >= 0:
		var b: Dictionary = bolts[i]
		b.t += dt
		var n: MeshInstance3D = b.n
		var p: Vector3 = n.global_position + b.v * dt
		n.global_position = p
		var hit := false
		if p.distance_to(mc) < 3.2:
			hit = true
			mech.hull = maxf(mech.hull - (1.5 if demo else 3.0), 0.0)
			hud.damage_flash = 1.0
			fx.emit("spark", p, 0.6)
			fx.flash(p, Color(1, 0.2, 0.1), 6.0, 8.0, 0.2)
		elif p.y < Terrain.height(p.x, p.z) or b.t > 4.0:
			hit = true
			fx.emit("spark", p, 0.4)
		if hit:
			n.queue_free(); bolts.remove_at(i)
		i -= 1

# ---------------------------------------------------------------- orbital
func call_orbital(target: Vector3) -> bool:
	if mech.orbital_cd > 0.0 or orb_state != 0: return false
	orb_target = target
	orb_state = 1; orb_t = 0.0
	mech.orbital_cd = Mech.ORBITAL_CD
	orb_laser = fx.beam(target + Vector3(30, 400, 60), target, Color(1.0, 0.1, 0.06), 0.25, 1.6, 8.0)
	audio.play_sfx("hum", 0.9)
	fx.ring(target + Vector3.UP * 0.4, Vector3.UP, 24.0, Color(1.0, 0.15, 0.1), 1.6, 3.0, 0.03)
	return true

func _update_orbital(dt: float) -> void:
	if orb_state == 0:
		orb_marker_t = 0.0
		return
	orb_t += dt
	if orb_state == 1:
		orb_charge_left = 1.6 - orb_t
		orb_marker_t = 1.0
		if fmod(orb_t, 0.4) < dt:
			fx.ring(orb_target + Vector3.UP * 0.4, Vector3.UP, 22.0 - orb_t * 8.0, Color(1.0, 0.2, 0.1), 0.4, 4.0, 0.05)
		orb_light.global_position = orb_target + Vector3.UP * 3
		orb_light.light_color = Color(1.0, 0.15, 0.08)
		orb_light.light_energy = 6.0 + 6.0 * absf(sin(orb_t * 12.0)) * (orb_t / 1.6)
		if orb_t >= 1.6:
			orb_state = 2; orb_t = 0.0
			var top := orb_target + Vector3(30, 400, 60)
			fx.beam(top, orb_target, Color(1.0, 0.97, 0.92), 1.5, 2.0, 14.0, 0.0, 0.08)
			fx.beam(top, orb_target, Color(0.45, 0.8, 1.0), 3.6, 2.0, 3.5, 0.2, 0.12)
			fx.beam(top, orb_target, Color(0.55, 0.35, 1.0), 9.0, 1.6, 0.35, 0.5, 0.2)
			fx.dome(orb_target, 20.0, Color(1.0, 0.55, 0.25), 1.1, 3.0)
			fx.dome(orb_target, 9.0, Color(0.8, 0.95, 1.0), 0.5, 6.0)
			fx.ring(orb_target + Vector3.UP * 0.6, Vector3.UP, 70.0, Color(0.6, 0.85, 1.0), 1.6, 5.0, 0.04)
			fx.ring(orb_target + Vector3.UP * 1.2, Vector3.UP, 38.0, Color(1.0, 0.55, 0.25), 1.1, 5.0, 0.07)
			fx.ring(orb_target + Vector3.UP * 10.0, Vector3.UP, 24.0, Color(0.8, 0.9, 1.0), 0.8, 4.0, 0.08)
			fx.ring(orb_target + Vector3.UP * 30.0, Vector3.UP, 14.0, Color(0.7, 0.85, 1.0), 0.6, 4.0, 0.1)
			fx.decal(orb_target + Vector3.UP * 0.25, 11.0, Color(1.0, 0.3, 0.05), 4.5, 1.2)
			for k in 5:
				var a2 := TAU * k / 5.0
				fx.emit("fireball", orb_target + Vector3(cos(a2) * 6.0, 1.5, sin(a2) * 6.0), 2.6)
			fx.emit("spark", orb_target + Vector3.UP, 4.0)
			fx.emit("spark_cyan", orb_target + Vector3.UP * 2, 4.0)
			fx.emit("debris", orb_target, 3.5)
			fx.emit("debris", orb_target + Vector3(3, 0, -2), 2.5)
			fx.emit("ember", orb_target + Vector3.UP * 3, 3.0)
			fx.emit("dust", orb_target, 7.0)
			fx.shake = 1.8
			hud.flash = 0.55
			audio.play_sfx("orbital", 1.3)
			for d in drones.duplicate():
				if is_instance_valid(d) and Vector2(d.global_position.x - orb_target.x, d.global_position.z - orb_target.z).length() < 28.0:
					d.kill()
	elif orb_state == 2:
		orb_marker_t = 0.0
		orb_light.global_position = orb_target + Vector3.UP * 15
		orb_light.light_color = Color(0.6, 0.85, 1.0).lerp(Color(1.0, 0.5, 0.2), clampf(orb_t / 1.2, 0, 1))
		orb_light.light_energy = 30.0 * maxf(1.0 - orb_t / 1.8, 0.0)
		if orb_t > 0.4 and fmod(orb_t, 0.3) < dt:
			fx.emit("spark", orb_target + Vector3.UP * 2, 2.5)
		if orb_t > 0.5 and orb_t - dt <= 0.5:
			fx.emit("smoke", orb_target + Vector3.UP * 2, 3.0)
		if orb_t > 1.0 and orb_t - dt <= 1.0:
			fx.emit("smoke", orb_target + Vector3(4, 4, -3), 3.5)
			fx.emit("ember", orb_target + Vector3.UP * 2, 2.5)
		if orb_t > 1.8:
			orb_state = 0
			orb_light.light_energy = 0.0
	if orb_state == 1:
		var sp := cam.unproject_position(orb_target)
		orb_marker_pos = sp

# ---------------------------------------------------------------- main loop
func _on_footstep(pos: Vector3, s: float) -> void:
	fx.emit("dust", pos + Vector3.UP * 0.2, 0.9 * s)
	audio.play_sfx("step", 0.9 * s, 1.0)
	mech.cam_kick = maxf(mech.cam_kick, 0.25 * s)

func _process(delta: float) -> void:
	var dt := delta
	if demo and not bench: dt = 1.0 / 60.0
	time += dt
	frame += 1
	var _t0 := Time.get_ticks_usec()
	if playtest: _playtest_inputs(dt)
	if demo: _demo_director(dt)
	else: _gameplay(dt)
	var _t1 := Time.get_ticks_usec()
	mech.update_mech(dt)
	var _t2 := Time.get_ticks_usec()
	_update_bolts(dt)
	_update_orbital(dt)
	var _t3 := Time.get_ticks_usec()
	_sec[0] += _t1 - _t0; _sec[1] += _t2 - _t1; _sec[2] += _t3 - _t2
	# beacon pulse
	var pulse := 0.5 + 0.5 * sin(time * 3.2)
	beacon_light.light_energy = 4.0 + pulse * 5.0
	beacon_beam.scale = Vector3(0.8 + pulse * 0.35, 1, 0.8 + pulse * 0.35)
	hud.flash = maxf(hud.flash - dt * 1.6, 0.0)
	message_t = maxf(message_t - dt, 0.0)
	var _t4 := Time.get_ticks_usec()
	if demo: _demo_camera(dt)
	else: _game_camera(dt)
	_sec[3] += Time.get_ticks_usec() - _t4
	var cf := -cam.global_transform.basis.z
	cam_heading = atan2(cf.x, -cf.z)
	dust_storm.global_position = cam.global_position + Vector3(-20, 0, 0)
	dust_streaks.global_position = cam.global_position + Vector3(-15, 0, -5)
	if bench:
		var f := 1.0 / maxf(delta, 0.0001)
		if time > 1.0:
			fps_samples.append(f)
			bench_min = minf(bench_min, f)
			if delta > worst_dt: worst_dt = delta; worst_t = time
			if OS.get_cmdline_user_args().has("--bench-debug"):
				_dbg_acc[0] += delta; _dbg_acc[1] += Performance.get_monitor(Performance.TIME_PROCESS)
				_dbg_acc[4] += 1
				if delta > 0.025: print("slow %.1fms t=%.2f" % [delta * 1000.0, time])
				_dbg_acc[5] += audio.last_ms
				if int(time) != int(time - delta):
					var n: float = _dbg_acc[4]
					print("   director=%.2f mech=%.2f bolts+orb=%.2f cam=%.2f drones=%.2f fx=%.2f" % [_sec[0] / n / 1000.0, _sec[1] / n / 1000.0, _sec[2] / n / 1000.0, _sec[3] / n / 1000.0, Drone.prof_us / n / 1000.0, fx.prof_us / n / 1000.0])
					_sec = [0, 0, 0, 0, 0]; Drone.prof_us = 0; fx.prof_us = 0
					print("t=%2d frame=%.1fms process=%.1fms gpu=%.1fms rcpu=%.1fms audio=%.1fms" % [int(time), _dbg_acc[0] / n * 1000, _dbg_acc[1] / n * 1000, _dbg_acc[2] / n, _dbg_acc[3] / n, _dbg_acc[5] / n])
					_dbg_acc = [0.0, 0.0, 0.0, 0.0, 0, 0.0]
		if time >= DEMO_LEN:
			var avg := 0.0
			for s in fps_samples: avg += s
			avg /= maxf(fps_samples.size(), 1)
			if OS.get_cmdline_user_args().has("--bench-debug"):
				var srt := fps_samples.duplicate(); srt.sort()
				print("bench-debug worst_dt=%.1fms at t=%.2f p1=%.1f p5=%.1f" % [worst_dt * 1000.0, worst_t, srt[int(srt.size() * 0.01)], srt[int(srt.size() * 0.05)]])
			print("BENCH avg_fps=%.1f min_fps=%.1f frames=%d" % [avg, bench_min, frame])
			get_tree().quit()
	elif demo and frame >= DEMO_FRAMES:
		get_tree().quit()

# ---------------------------------------------------------------- gameplay
func _unhandled_input(e: InputEvent) -> void:
	if demo: return
	if e is InputEventMouseMotion and mouse_captured:
		cam_yaw -= e.relative.x * 0.0025
		cam_pitch = clampf(cam_pitch - e.relative.y * 0.002, -0.7, 0.45)
	if e is InputEventKey and e.pressed and e.physical_keycode == KEY_ESCAPE:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE; mouse_captured = false
	if e is InputEventMouseButton and e.pressed and not mouse_captured and touch == null:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED; mouse_captured = true

func _cam_ray() -> Array:
	var vp := get_viewport().get_visible_rect().size
	crosshair_pos = vp * 0.5
	var from := cam.project_ray_origin(crosshair_pos)
	var dir := cam.project_ray_normal(crosshair_pos)
	return [from, dir]

func _gameplay(dt: float) -> void:
	var mv := Input.get_vector("left", "right", "back", "fwd")
	if touch: mv += touch.stick
	mech.move_input = mv.limit_length(1.0)
	mech.sprint = Input.is_action_pressed("sprint")
	mech.aim_yaw = cam_yaw
	var r := _cam_ray()
	var hit := Terrain.raycast(r[0], r[1], 300.0)
	var best: Node3D = null
	var bd := 1e9
	for d in drones:
		var rel: Vector3 = d.global_position - r[0]
		var t := rel.dot(r[1])
		if t > 0 and (rel - r[1] * t).length() < 3.0 and t < bd:
			bd = t; best = d
	mech.aim_target = best.global_position if best else hit
	mech.has_aim_target = true
	var md: Vector3 = (mech.aim_target - mech.gun_muzzle.global_position).normalized()
	mech.aim_pitch = asin(clampf(md.y, -1, 1))
	if best:
		lock_t = minf(lock_t + dt * 3.0, 1.0); lock_pos = cam.unproject_position(best.global_position)
	else:
		lock_t = 0.0
	var fire := Input.is_action_pressed("fire") and mouse_captured
	if touch: fire = fire or touch.fire
	if fire: mech.fire_rail()
	if Input.is_action_just_pressed("jump") or (touch and touch.jump_pressed()): mech.jump()
	if Input.is_action_just_pressed("strike") or (touch and touch.strike_pressed()):
		var tgt := Terrain.raycast(r[0], r[1], 260.0)
		call_orbital(tgt)
	if mech.hull <= 0.0:
		if dead_t < 0.0:
			dead_t = 0.0; message = "MECH DESTROYED"; message_t = 4.0
			fx.explosion(mech.global_position + Vector3.UP * 4, 3.0)
		dead_t += dt
		if dead_t > 3.5: get_tree().reload_current_scene()
		return
	var on_pad := Vector2(mech.global_position.x - Terrain.PAD.x, mech.global_position.z - Terrain.PAD.z).length() < 12.0
	if on_pad and mech.hull < 100.0:
		mech.hull = minf(mech.hull + 5.0 * dt, 100.0)
	if extracted:
		return
	extract_time -= dt
	if extract_time <= 0.0:
		if on_pad:
			extracted = true
			message = "EXTRACTION COMPLETE  —  %d KILLS" % kills; message_t = 9999.0
			for d in drones.duplicate(): d.kill()
			return
		elif fmod(time, 3.0) < dt:
			message = "DROPSHIP ON STATION — GET TO THE LZ"; message_t = 2.5
	wave_timer -= dt
	if wave_timer <= 0.0:
		wave_timer = 24.0
		spawn_wave(3 + wave * 2, mech.global_position.lerp(Terrain.PAD, 0.3), 20.0)
		message = "WAVE %02d INBOUND" % wave; message_t = 2.5
		wave += 1
	for d in drones:
		d.anchor = d.anchor.lerp(mech.global_position, 1.0 - exp(-0.3 * dt))

func _game_camera(dt: float) -> void:
	var yb := Basis(Vector3.UP, cam_yaw)
	var pivot := mech.global_position + Vector3.UP * 7.5
	var off := yb * (Basis(Vector3.RIGHT, cam_pitch) * Vector3(3.8, 1.5, 13.0))
	var target := pivot + off
	var th := Terrain.height(target.x, target.z) + 1.5
	target.y = maxf(target.y, th)
	cam_pos = cam_pos.lerp(target, 1.0 - exp(-12.0 * dt))
	var look := pivot + yb * (Basis(Vector3.RIGHT, cam_pitch) * Vector3(3.8, 0, -30))
	_apply_cam(cam_pos, look, dt)

func _apply_cam(pos: Vector3, look: Vector3, dt: float) -> void:
	var s := fx.shake + mech.cam_kick * 0.6
	mech.cam_kick = maxf(mech.cam_kick - dt * 2.5, 0.0)
	var sh := Vector3(sin(time * 47.0) + sin(time * 71.3) * 0.5, sin(time * 53.0 + 1.0) + sin(time * 89.1) * 0.5, 0) * s * 0.18
	var p := pos
	var th := Terrain.height(p.x, p.z) + 1.2
	p.y = maxf(p.y, th)
	var b := Basis.looking_at((look - p).normalized(), Vector3.UP)
	cam.global_transform = Transform3D(b, p + b * sh)

# ---------------------------------------------------------------- demo director
func _sm(a: float, b: float, x: float) -> float:
	return smoothstep(a, b, x)

func _demo_director(dt: float) -> void:
	var t := time
	title_a = _sm(0.4, 1.4, t) * (1.0 - _sm(3.0, 3.8, t)) + _sm(22.2, 23.4, t)
	letterbox = 1.0
	hud.alpha = _sm(7.2, 7.9, t) * (1.0 - _sm(19.6, 20.6, t))
	extract_time = 96.0 - t
	mech.sprint = false
	mech.has_aim_target = false
	lock_t = maxf(lock_t - dt * 2.0, 0.0)
	var waypoint := Vector3(Terrain.center_x(-12.0), 0, -12.0)
	if t < 2.6:
		mech.move_input = Vector2.ZERO
	elif t < 10.6:
		var to := waypoint - mech.global_position
		mech.aim_yaw = lerp_angle(mech.aim_yaw, atan2(-to.x, -to.z), 1.0 - exp(-3.0 * dt))
		mech.move_input = Vector2(0, 1)
		mech.sprint = t > 7.0 and t < 9.8
		if t >= 7.55 and t - dt < 7.55: mech.jump()
	elif t < 17.6:
		mech.move_input = Vector2(0, 0.0)
	else:
		var to2 := Terrain.PAD - mech.global_position
		mech.aim_yaw = lerp_angle(mech.aim_yaw, atan2(-to2.x, -to2.z), 1.0 - exp(-1.5 * dt))
		mech.move_input = Vector2(0, 1)
	# swarm spawn
	if t >= 6.0 and t - dt < 6.0:
		wave = 2
		message = "WAVE 02  —  HOSTILE SWARM INBOUND"; message_t = 0.0
		for i in 14:
			var side := -1.0 if i % 2 == 0 else 1.0
			var z := swarm_point.z + rng.randf_range(-30, 25)
			var st := Vector3(Terrain.center_x(z) + side * rng.randf_range(50, 75), 0, z)
			st.y = Terrain.height(st.x, st.z) + rng.randf_range(10, 25)
			var d := spawn_drone(st, swarm_point, rng.randf_range(3.0, 12.0), rng.randf_range(4.5, 10.0), rng.randf() * TAU, i % 3 != 2, rng.randf_range(1.0, 3.5))
			d.arrive = -rng.randf_range(0.0, 0.5)
	if t >= 8.0 and t - dt < 8.0:
		message = "HOSTILE SWARM INBOUND"; message_t = 1.8
	if t >= 18.5 and t - dt < 18.5:
		wave = 3
		spawn_wave(6, Terrain.PAD + Vector3(0, 0, 25), 18.0)
	# combat: aim at drones
	if t >= 10.2 and t < 17.6:
		var best: Node3D = null
		var bd := 1e9
		var fwdp := mech.global_position
		for d in drones:
			var dd: float = d.global_position.distance_to(swarm_point + Vector3.UP * 8.0) + absf(d.global_position.x - fwdp.x) * 0.3
			if dd < bd: bd = dd; best = d
		var aimp := swarm_point + Vector3.UP * 7.0
		if best and t < 14.0: aimp = best.global_position
		var to3 := aimp - (mech.global_position + Vector3.UP * 7.0)
		mech.aim_yaw = lerp_angle(mech.aim_yaw, atan2(-to3.x, -to3.z), 1.0 - exp(-6.0 * dt))
		mech.aim_pitch = lerpf(mech.aim_pitch, atan2(to3.y, Vector2(to3.x, to3.z).length()), 1.0 - exp(-6.0 * dt))
		if best and t < 14.0:
			mech.aim_target = best.global_position
			mech.has_aim_target = true
			lock_t = minf(lock_t + dt * 4.0, 1.0)
			lock_pos = cam.unproject_position(best.global_position)
		if (t >= 11.0 and t - dt < 11.0) or (t >= 12.7 and t - dt < 12.7):
			mech.fire_rail()
		if t >= 14.2 and t - dt < 14.2:
			call_orbital(swarm_point)
			message = "ORBITAL STRIKE AUTHORIZED"; message_t = 1.4
	else:
		mech.aim_pitch = lerpf(mech.aim_pitch, 0.0, 1.0 - exp(-3.0 * dt))

func _demo_camera(dt: float) -> void:
	var t := time
	var M := mech.global_position
	var f := mech.fwd()
	var right := Vector3(-f.z, 0, f.x)
	var shot := 0
	if t >= 3.6: shot = 1
	if t >= 7.3: shot = 2
	if t >= 10.4: shot = 3
	if t >= 14.0: shot = 4
	if t >= 18.6: shot = 5
	var pos := Vector3.ZERO
	var look := Vector3.ZERO
	var k := 4.0
	match shot:
		0:
			# hero: low behind the drop zone, mech silhouetted against twilight + ringed planet
			var u := t / 3.6
			var base := Vector3(Terrain.center_x(50.0), 0, 50.0)
			base.y = Terrain.height(base.x, base.z)
			pos = base + Vector3(-7.0 + u * 2.0, 2.6, 34.0 - u * 6.0)
			look = Vector3(M.x * 0.7 + base.x * 0.3, lerpf(M.y, base.y + 6.0, 0.55) + 3.0, M.z - 22.0)
			k = 6.0
		1:
			# close-up: front three-quarter, slow orbit, eye level with the cockpit
			var u := (t - 3.6) / 3.7
			var ang := lerpf(0.5, 0.85, u)
			pos = M + (f * cos(ang) + right * sin(ang)) * (16.5 - u * 2.5) + Vector3.UP * (9.0 - u * 1.0)
			look = M + Vector3.UP * 5.8 - f * 1.5
			k = 8.0
		2:
			# jump: ahead-side of the ridge; mech leaps toward / past camera
			var u2 := (t - 7.3) / 3.1
			pos = M - f * (15.0 - u2 * 3.0) + right * (10.0 - u2 * 4.0) + Vector3.UP * 8.0
			pos.y = maxf(pos.y, Terrain.height(pos.x, pos.z) + 4.0)
			look = M + Vector3.UP * 5.0 + f * 12.0
			k = 5.0
		3:
			# over-the-shoulder combat, mech left third, swarm centred
			var ad := mech.aim_dir(); ad.y = 0; ad = ad.normalized()
			var ar := Vector3(-ad.z, 0, ad.x)
			pos = M + ar * 9.5 + Vector3.UP * 10.5 - ad * 10.0
			look = M + ar * 4.0 + Vector3.UP * 8.0 + ad * 45.0
			k = 6.0
		4:
			# orbital money shot: wide, strike framed against the ringed planet
			var u := (t - 14.0) / 4.6
			pos = swarm_point + Vector3(24.0 - u * 4.0, 11.0 + u * 3.0, 64.0 - u * 6.0)
			look = swarm_point + Vector3(-6.0, 17.0 + u * 3.0, -4.0)
			k = 4.0
		5:
			# reveal: crane up and back over the canyon toward the beacon and planet
			var u := _sm(18.6, 25.0, t)
			var a := M + Vector3(6.0, 7.0, 16.0)
			var b := Vector3(Terrain.center_x(80.0) + 4.0, 58.0, 82.0)
			pos = a.lerp(b, u)
			var la := M + Vector3.UP * 6.0 + Vector3(0, 0, -20)
			var lb := Terrain.PAD + Vector3(-45, 62, -60)
			look = la.lerp(lb, u)
			k = 3.0
	if shot != cam_shot:
		cam_shot = shot
		cam_pos = pos; cam_look = look
	else:
		cam_pos = cam_pos.lerp(pos, 1.0 - exp(-k * dt))
		cam_look = cam_look.lerp(look, 1.0 - exp(-k * dt))
	crosshair_pos = cam.unproject_position(mech.gun_muzzle.global_position + mech.aim_dir() * 60.0) if shot == 3 else Vector2(-100, -100)
	_apply_cam(cam_pos, cam_look, dt)


# ---------------------------------------------------------------- automated playtest (real input events)
func _key(action: String, down: bool) -> void:
	if down: Input.action_press(action)
	else: Input.action_release(action)

func _playtest_inputs(dt: float) -> void:
	var t := time
	_key("fwd", t > 0.5 and t < 9.0)
	_key("sprint", t > 2.0 and t < 4.0)
	_key("left", t > 6.0 and t < 7.5)
	_key("jump", t > 4.5 and t < 4.6)
	if t > 5.0 and t < 6.0:
		var mm := InputEventMouseMotion.new(); mm.relative = Vector2(-6, 0)
		Input.parse_input_event(mm)
	# aim at the nearest drone like a player would, then fire
	if t > 9.0 and drones.size() > 0:
		var best: Node3D = drones[0]
		for d in drones:
			if d.global_position.distance_to(mech.global_position) < best.global_position.distance_to(mech.global_position): best = d
		var to := best.global_position - cam.global_position
		var want_yaw := atan2(-to.x, -to.z)
		var mm2 := InputEventMouseMotion.new()
		mm2.relative = Vector2(-wrapf(want_yaw - cam_yaw, -PI, PI) / 0.0025 * 0.25, 0)
		Input.parse_input_event(mm2)
	_key("fire", t > 10.0 and t < 16.0)
	_key("strike", t > 13.0 and t < 13.1)
	if t > 19.0 and t - dt <= 19.0:
		var esc := InputEventKey.new(); esc.physical_keycode = KEY_ESCAPE; esc.pressed = true
		Input.parse_input_event(esc)
	if t - _pt_log >= 1.0:
		_pt_log = t
		print("PLAYTEST t=%.0f pos=(%.0f,%.1f,%.0f) grounded=%s jet=%.2f hull=%.0f heat=%.0f orbital_cd=%.1f drones=%d kills=%d mouse_captured=%s wave=%d" % [t, mech.global_position.x, mech.global_position.y, mech.global_position.z, mech.grounded, mech.jet_power, mech.hull, mech.heat, mech.orbital_cd, drones.size(), kills, mouse_captured, wave])
	if t > 21.0:
		get_tree().quit()
