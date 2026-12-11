extends Node3D
## Dev tool: turntable inspection of the procedural mech + a drone (camera orbits; IK feet stay planted).
@onready var cam: Camera3D = $Camera
var mech: Mech
var t := 0.0

func _ready() -> void:
	Terrain.init_noise()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.09, 0.07, 0.1)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.45, 0.42, 0.6); env.ambient_light_energy = 0.6
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.glow_enabled = true
	$Env.environment = env
	$KeyLight.global_transform = Transform3D(Basis.looking_at(Vector3(-0.5, -0.5, -0.7).normalized(), Vector3.UP), Vector3.ZERO)
	$KeyLight.light_color = Color(1.0, 0.7, 0.45)
	var fx := FX.new(); add_child(fx)
	var gy := Terrain.height(0, 0)
	var ground := MeshInstance3D.new(); var cm := CylinderMesh.new(); cm.top_radius = 14; cm.bottom_radius = 14; cm.height = 0.2
	ground.mesh = cm; ground.position = Vector3(0, gy - 0.1, 0)
	var gm := StandardMaterial3D.new(); gm.albedo_color = Color(0.35, 0.18, 0.12); ground.material_override = gm
	add_child(ground)
	mech = Mech.new(); mech.fx = fx
	$Turntable.add_child(mech)
	mech.build()
	mech.global_position = Vector3(0, gy, 0)
	mech.place_feet_initial()
	var d := Drone.new(); add_child(d); d.build(true); d.position = Vector3(7, gy + 4, 4); d.set_process(false)

func _process(dt: float) -> void:
	t += dt
	mech.update_mech(dt)
	var a := t * 1.2
	cam.global_position = Vector3(sin(a) * 17.0, Terrain.height(0, 0) + 7.5, cos(a) * 17.0) * Vector3(1, 1, -1)
	cam.look_at(Vector3(0, Terrain.height(0, 0) + 5.0, 0))
