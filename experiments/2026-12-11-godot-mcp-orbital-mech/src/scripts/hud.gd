class_name HUD
extends Control
## Custom-drawn tactical HUD (no default theme widgets).

var main: Node
var font: FontVariation
var font_b: FontVariation
var flash := 0.0
var hit_marker := 0.0
var damage_flash := 0.0
var alpha := 1.0
const CY := Color(0.45, 0.9, 1.0)
const AM := Color(1.0, 0.62, 0.22)
const RD := Color(1.0, 0.25, 0.2)

func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	font = FontVariation.new(); font.base_font = ThemeDB.fallback_font
	font.spacing_glyph = 2
	font_b = FontVariation.new(); font_b.base_font = ThemeDB.fallback_font
	font_b.variation_embolden = 0.6; font_b.spacing_glyph = 1

func _process(dt: float) -> void:
	hit_marker = maxf(hit_marker - dt * 3.0, 0.0)
	damage_flash = maxf(damage_flash - dt * 2.0, 0.0)
	queue_redraw()

func _c(c: Color, a := 1.0) -> Color:
	return Color(c.r, c.g, c.b, c.a * a * alpha)

func _txt(p: Vector2, s: String, fsize: int, c: Color, align := HORIZONTAL_ALIGNMENT_LEFT, w := -1.0, bold := false) -> void:
	var f: Font = font_b if bold else font
	draw_string(f, p + Vector2(1.5, 1.5), s, align, w, fsize, Color(0, 0, 0, 0.55 * c.a))
	draw_string(f, p, s, align, w, fsize, c)

func _bracket(r: Rect2, c: Color, l := 14.0, wdt := 2.0) -> void:
	var pts := [r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)]
	var dirs := [Vector2(1, 1), Vector2(-1, 1), Vector2(-1, -1), Vector2(1, -1)]
	for i in 4:
		draw_line(pts[i], pts[i] + Vector2(dirs[i].x * l, 0), c, wdt)
		draw_line(pts[i], pts[i] + Vector2(0, dirs[i].y * l), c, wdt)

func _panel(r: Rect2) -> void:
	# slanted-corner panel with scanlines
	var cut := 12.0
	var poly := PackedVector2Array([r.position + Vector2(cut, 0), Vector2(r.end.x, r.position.y), Vector2(r.end.x, r.end.y - cut), r.end - Vector2(cut, 0), Vector2(r.position.x, r.end.y), r.position + Vector2(0, cut)])
	draw_colored_polygon(poly, _c(Color(0.02, 0.035, 0.05, 0.5)))
	var y := r.position.y + 3.0
	while y < r.end.y - 2.0:
		draw_line(Vector2(r.position.x + 4, y), Vector2(r.end.x - 4, y), _c(Color(CY, 0.035)), 1.0)
		y += 3.0
	var outline := poly.duplicate(); outline.append(poly[0])
	draw_polyline(outline, _c(Color(CY, 0.35)), 1.0)
	draw_line(r.position + Vector2(cut, 0), r.position + Vector2(cut + 60, 0), _c(CY, 0.95), 3.0)

func _bar(r: Rect2, v: float, c: Color, segs := 24) -> void:
	var w := r.size.x / segs
	for i in segs:
		var on := float(i) / segs < v
		var col := c if on else Color(c, 0.12)
		var x0 := r.position.x + i * w + 1
		var poly := PackedVector2Array([Vector2(x0 + 3, r.position.y), Vector2(x0 + w - 2, r.position.y), Vector2(x0 + w - 5, r.end.y), Vector2(x0, r.end.y)])
		draw_colored_polygon(poly, _c(col))

func _draw() -> void:
	if main == null: return
	var sz := get_viewport_rect().size
	var m: Mech = main.mech
	var lb: float = sz.y * 0.085 * main.letterbox
	var a := alpha
	if a > 0.01:
		# compass tape
		var cx := sz.x * 0.5
		var ty := 34.0 + lb
		var yaw: float = main.cam_heading
		draw_line(Vector2(cx - 300, ty + 22), Vector2(cx + 300, ty + 22), _c(Color(CY, 0.35)), 1.0)
		for deg in range(-180, 181, 15):
			var rel := wrapf(deg_to_rad(deg) - yaw, -PI, PI)
			var x := cx + rel * 380.0
			if absf(x - cx) > 300: continue
			var major := deg % 45 == 0
			draw_line(Vector2(x, ty + 22), Vector2(x, ty + (10 if major else 16)), _c(Color(CY, 0.7 if major else 0.35)), 1.5)
			if major:
				var lbl: String = {0: "N", 45: "NE", 90: "E", 135: "SE", 180: "S", -180: "S", -45: "NW", -90: "W", -135: "SW"}.get(deg, "")
				_txt(Vector2(x - 20, ty + 6), lbl, 12, _c(CY, 0.85), HORIZONTAL_ALIGNMENT_CENTER, 40)
		# beacon bearing marker on tape
		var to_pad: Vector3 = Terrain.PAD - m.global_position
		var pad_yaw := atan2(to_pad.x, -to_pad.z)
		var prel := wrapf(pad_yaw - yaw, -PI, PI)
		var px := clampf(cx + prel * 380.0, cx - 300, cx + 300)
		draw_colored_polygon(PackedVector2Array([Vector2(px, ty + 24), Vector2(px - 7, ty + 34), Vector2(px + 7, ty + 34)]), _c(AM))
		# top-left: extraction timer
		var tl := Vector2(40, 30 + lb)
		_panel(Rect2(tl, Vector2(330, 96)))
		_txt(tl + Vector2(18, 28), "EXTRACTION WINDOW", 13, _c(CY, 0.85))
		var trem: float = maxf(main.extract_time, 0.0)
		var ts := "%02d:%04.1f" % [floori(trem / 60.0), fmod(trem, 60.0)]
		_txt(tl + Vector2(16, 78), ts, 46, _c(AM), HORIZONTAL_ALIGNMENT_LEFT, -1, true)
		_txt(tl + Vector2(222, 58), "LZ-07", 15, _c(CY, 0.75))
		_txt(tl + Vector2(222, 78), "%dm" % int(to_pad.length()), 15, _c(AM, 0.9))
		# wave / kills under the compass
		_txt(Vector2(cx - 200, ty + 64), "WAVE %02d" % main.wave, 24, _c(Color(1, 1, 1, 0.92)), HORIZONTAL_ALIGNMENT_CENTER, 400, true)
		_txt(Vector2(cx - 200, ty + 86), "HOSTILES %d    KILLS %d" % [main.drones.size(), main.kills], 13, _c(RD, 0.95), HORIZONTAL_ALIGNMENT_CENTER, 400)
		# top-right fps (normal play / bench only; hidden in the recorded demo)
		if not main.demo or main.bench:
			_txt(Vector2(sz.x - 240, 56 + lb), "FPS %d" % Engine.get_frames_per_second(), 15, _c(CY, 0.75), HORIZONTAL_ALIGNMENT_RIGHT, 200)
		# bottom-left hull
		var bl := Vector2(40, sz.y - 118 - lb)
		_panel(Rect2(bl, Vector2(380, 86)))
		_txt(bl + Vector2(18, 28), "HULL INTEGRITY", 13, _c(CY, 0.85))
		var hc := CY if m.hull > 35 else RD
		_txt(bl + Vector2(270, 32), "%d%%" % int(m.hull), 24, _c(hc), HORIZONTAL_ALIGNMENT_RIGHT, 92, true)
		_bar(Rect2(bl + Vector2(18, 46), Vector2(344, 20)), m.hull / 100.0, hc)
		# bottom-right weapons
		var br := Vector2(sz.x - 420, sz.y - 148 - lb)
		_panel(Rect2(br, Vector2(380, 116)))
		_txt(br + Vector2(18, 28), "RAILGUN", 13, _c(CY, 0.85))
		var heat_txt := "OVERHEAT" if m.heat > 70 else ("CHARGING" if m.charge >= 0.0 else "READY")
		_txt(br + Vector2(200, 28), heat_txt, 13, _c(RD if m.heat > 70 else CY, 0.9), HORIZONTAL_ALIGNMENT_RIGHT, 162)
		_bar(Rect2(br + Vector2(18, 38), Vector2(344, 12)), m.heat / 100.0, AM if m.heat < 70 else RD, 30)
		var ready_ := m.orbital_cd <= 0.0
		_txt(br + Vector2(18, 80), "ORBITAL UPLINK", 13, _c(CY, 0.85))
		if ready_:
			var pulse := 0.6 + 0.4 * sin(main.time * 6.0)
			_txt(br + Vector2(200, 80), "READY", 15, _c(RD, pulse), HORIZONTAL_ALIGNMENT_RIGHT, 162, true)
		else:
			_txt(br + Vector2(200, 80), "%.1fs" % m.orbital_cd, 15, _c(AM, 0.9), HORIZONTAL_ALIGNMENT_RIGHT, 162)
		_bar(Rect2(br + Vector2(18, 90), Vector2(344, 8)), 1.0 - m.orbital_cd / Mech.ORBITAL_CD, RD, 30)
		# beacon waypoint in world
		var pad_world: Vector3 = Terrain.PAD + Vector3(0, 14, 0)
		if not main.cam.is_position_behind(pad_world):
			var sp: Vector2 = main.cam.unproject_position(pad_world)
			if Rect2(Vector2.ZERO, sz).grow(-40).has_point(sp):
				var d := 9.0
				draw_polyline(PackedVector2Array([sp + Vector2(0, -d), sp + Vector2(d, 0), sp + Vector2(0, d), sp + Vector2(-d, 0), sp + Vector2(0, -d)]), _c(AM, 0.9), 2.0)
				_txt(sp + Vector2(-60, 26), "EXTRACT", 11, _c(AM, 0.85), HORIZONTAL_ALIGNMENT_CENTER, 120)
		# crosshair
		var c: Vector2 = main.crosshair_pos
		if c.x > 0:
			var cc := _c(CY, 0.9)
			for k in 4:
				var ang := k * PI * 0.5
				var dv := Vector2(cos(ang), sin(ang))
				draw_line(c + dv * 12, c + dv * 24, cc, 2.0)
			draw_circle(c, 2.0, _c(Color(1, 1, 1, 0.9)))
			draw_arc(c, 34, PI * 0.15, PI * 0.85, 24, _c(CY, 0.35), 1.5)
			draw_arc(c, 34, PI * 1.15, PI * 1.85, 24, _c(CY, 0.35), 1.5)
			if m.charge >= 0.0:
				var k2 := clampf(m.charge / 0.45, 0, 1)
				draw_arc(c, 40, -PI * 0.5, -PI * 0.5 + TAU * k2, 48, _c(Color(0.75, 0.97, 1.0)), 3.0)
			if hit_marker > 0.0:
				for k in 4:
					var ang := k * PI * 0.5 + PI * 0.25
					var dv := Vector2(cos(ang), sin(ang))
					draw_line(c + dv * 10, c + dv * 22, _c(Color(1, 1, 1, hit_marker)), 3.0)
		if main.lock_t > 0.0:
			var lk: float = main.lock_t
			var s := 34.0 + (1.0 - minf(lk, 1.0)) * 50.0
			_bracket(Rect2(main.lock_pos - Vector2(s, s), Vector2(s * 2, s * 2)), _c(RD, 0.95), 12, 2.5)
			_txt(main.lock_pos + Vector2(s + 8, -s + 14), "LOCK", 13, _c(RD), HORIZONTAL_ALIGNMENT_LEFT, -1, true)
		if main.orb_marker_t > 0.0:
			var mp: Vector2 = main.orb_marker_pos
			var r := 60.0 + sin(main.time * 20.0) * 6.0
			var rot: float = main.time * 2.0
			for k in 4:
				draw_arc(mp, r, rot + k * PI * 0.5, rot + k * PI * 0.5 + 1.0, 16, _c(RD, 0.95), 3.0)
			draw_arc(mp, r * 0.55, 0, TAU, 40, _c(RD, 0.6), 1.5)
			_txt(mp + Vector2(r + 12, 6), "ORBITAL STRIKE  T-%.1f" % maxf(main.orb_charge_left, 0.0), 15, _c(RD), HORIZONTAL_ALIGNMENT_LEFT, -1, true)
	# center messages
	if main.message_t > 0.0:
		var a2: float = clampf(main.message_t, 0, 1)
		_txt(Vector2(0, sz.y * 0.32), main.message, 30, Color(AM, a2 * maxf(a, 0.6)), HORIZONTAL_ALIGNMENT_CENTER, sz.x, true)
	# damage vignette
	if damage_flash > 0.0:
		for i in 6:
			var w := 60.0 - i * 9.0
			var col := Color(1, 0.1, 0.05, damage_flash * 0.08)
			draw_rect(Rect2(0, 0, w, sz.y), col); draw_rect(Rect2(sz.x - w, 0, w, sz.y), col)
	# flash
	if flash > 0.0:
		draw_rect(Rect2(Vector2.ZERO, sz), Color(1.0, 0.96, 0.92, flash))
	# letterbox + title
	if lb > 0.5:
		draw_rect(Rect2(0, 0, sz.x, lb), Color.BLACK)
		draw_rect(Rect2(0, sz.y - lb, sz.x, lb), Color.BLACK)
	if main.title_a > 0.0:
		var ta: float = main.title_a
		var ty2 := sz.y * 0.74
		draw_line(Vector2(sz.x * 0.5 - 330 * ta, ty2 - 50), Vector2(sz.x * 0.5 + 330 * ta, ty2 - 50), Color(AM, ta * 0.8), 2.0)
		_txt(Vector2(0, ty2), "O R B I T A L   M E C H", 54, Color(1, 0.93, 0.85, ta), HORIZONTAL_ALIGNMENT_CENTER, sz.x, true)
		_txt(Vector2(0, ty2 + 52), "E X T R A C T I O N", 30, Color(AM, ta), HORIZONTAL_ALIGNMENT_CENTER, sz.x, true)
		_txt(Vector2(0, ty2 + 86), "KEPLER-442c   //   CANYON SECTOR 7   //   TWILIGHT", 14, Color(CY, ta * 0.8), HORIZONTAL_ALIGNMENT_CENTER, sz.x)
