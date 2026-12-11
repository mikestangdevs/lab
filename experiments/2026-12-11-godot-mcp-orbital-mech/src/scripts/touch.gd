extends Control
## Minimal on-screen touch controls for web/touchscreens: left stick + fire/jets/strike buttons.

var main: Node
var stick := Vector2.ZERO
var fire := false
var _jump := false
var _strike := false
var stick_idx := -1
var stick_origin := Vector2.ZERO
var look_idx := -1

func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE

func _btns() -> Dictionary:
	var s := get_viewport_rect().size
	return {"fire": Vector2(s.x - 140, s.y - 300), "jets": Vector2(s.x - 280, s.y - 200), "strike": Vector2(s.x - 140, s.y - 450)}

func jump_pressed() -> bool:
	var j := _jump; _jump = false; return j

func strike_pressed() -> bool:
	var j := _strike; _strike = false; return j

func _input(e: InputEvent) -> void:
	var s := get_viewport_rect().size
	if e is InputEventScreenTouch:
		if e.pressed:
			var hit_btn := false
			var b := _btns()
			for k in b:
				if e.position.distance_to(b[k]) < 70:
					hit_btn = true
					if k == "fire": fire = true
					elif k == "jets": _jump = true
					else: _strike = true
			if not hit_btn:
				if e.position.x < s.x * 0.4: stick_idx = e.index; stick_origin = e.position
				else: look_idx = e.index
		else:
			if e.index == stick_idx: stick_idx = -1; stick = Vector2.ZERO
			if e.index == look_idx: look_idx = -1
			fire = false
	elif e is InputEventScreenDrag:
		if e.index == stick_idx:
			var d: Vector2 = (e.position - stick_origin) / 90.0
			stick = Vector2(d.x, -d.y).limit_length(1.0)
		elif e.index == look_idx and main:
			main.cam_yaw -= e.relative.x * 0.005
			main.cam_pitch = clampf(main.cam_pitch - e.relative.y * 0.004, -0.7, 0.45)
	queue_redraw()

func _draw() -> void:
	var b := _btns()
	var labels := {"fire": "FIRE", "jets": "JETS", "strike": "ORBIT"}
	for k in b:
		draw_circle(b[k], 64, Color(0.05, 0.1, 0.15, 0.35))
		draw_arc(b[k], 64, 0, TAU, 48, Color(0.45, 0.9, 1.0, 0.8), 2.0)
		draw_string(ThemeDB.fallback_font, b[k] + Vector2(-32, 6), labels[k], HORIZONTAL_ALIGNMENT_CENTER, 64, 16, Color(0.8, 0.95, 1.0))
	if stick_idx >= 0:
		draw_arc(stick_origin, 90, 0, TAU, 48, Color(0.45, 0.9, 1.0, 0.6), 2.0)
		draw_circle(stick_origin + Vector2(stick.x, -stick.y) * 90, 30, Color(0.45, 0.9, 1.0, 0.5))
