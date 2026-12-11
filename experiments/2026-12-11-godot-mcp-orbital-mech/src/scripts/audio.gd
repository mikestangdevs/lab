class_name SynthAudio
extends AudioStreamPlayer
## Procedural audio. Continuous wind + jet roar are synthesized live into an AudioStreamGenerator;
## one-shot SFX (footsteps, railgun, orbital, plasma, explosions) are synthesized procedurally ONCE at
## startup into in-memory AudioStreamWAV buffers and voiced through a player pool (engine-side mixing,
## so the per-frame GDScript cost stays tiny even when 20 drones explode at once).

const RATE := 22050.0
const KINDS := ["step", "charge", "rail", "hum", "orbital", "plasma", "boom", "land"]
var pb: AudioStreamGeneratorPlayback
var seed_ := 12345
var wind_lp := 0.0
var wind_lp2 := 0.0
var jet_level := 0.0
var jet_lp := 0.0
var jet_lp2 := 0.0
var t_global := 0.0
var master := 0.8
var last_ms := 0.0
var mute_synth := OS.get_cmdline_user_args().has("--x-noaudio")
var samples := {}
var pool: Array = []
var pool_i := 0

func _ready() -> void:
	var gen := AudioStreamGenerator.new()
	gen.mix_rate = RATE
	gen.buffer_length = 0.15
	stream = gen
	volume_db = -2.0
	play()
	pb = get_stream_playback()
	for k in KINDS:
		samples[k] = _render(k)
	for i in 18:
		var p := AudioStreamPlayer.new()
		add_child(p)
		pool.append(p)

func _rnd() -> float:
	seed_ = (seed_ * 1103515245 + 12345) & 0x7fffffff
	return float(seed_) / float(0x7fffffff) * 2.0 - 1.0

func play_sfx(kind: String, vol: float = 1.0, pitch: float = 1.0) -> void:
	if not samples.has(kind): return
	var p: AudioStreamPlayer = pool[pool_i]
	pool_i = (pool_i + 1) % pool.size()
	p.stream = samples[kind]
	p.volume_db = linear_to_db(maxf(vol * master * 0.55, 0.0001))
	p.pitch_scale = pitch
	p.play()

func _render(kind: String) -> AudioStreamWAV:
	var dur := {"step": 0.6, "charge": 0.45, "rail": 1.4, "hum": 1.6, "orbital": 3.5, "plasma": 0.25, "boom": 1.2, "land": 0.9}[kind] as float
	var n := int(dur * RATE)
	var dt := 1.0 / RATE
	var data := PackedByteArray(); data.resize(n * 2)
	var ph := 0.0; var ph2 := 0.0; var lp := 0.0
	seed_ = 777 + kind.length() * 31
	for i in n:
		var t := i * dt
		var y := 0.0
		match kind:
			"step":
				ph += (60.0 - t * 60.0) * dt
				y = sin(ph * TAU) * exp(-t * 10.0) * 1.2
				lp += (_rnd() - lp) * 0.08
				y += lp * exp(-t * 18.0) * 1.4
				y += sin(t * TAU * 210.0) * exp(-t * 30.0) * 0.18 + sin(t * TAU * 317.0) * exp(-t * 26.0) * 0.12
			"charge":
				ph += (180.0 + t * t * 5000.0) * dt
				y = (sin(ph * TAU) * 0.25 + sin(ph * TAU * 1.5) * 0.12) * minf(t * 6.0, 1.0) * (0.8 + 0.2 * sin(t * 140.0))
			"rail":
				ph += (2600.0 * exp(-t * 9.0) + 70.0) * dt
				y = signf(sin(ph * TAU)) * 0.35 * exp(-t * 7.0)
				lp += (_rnd() - lp) * 0.5
				y += lp * exp(-t * 12.0) * 1.2
				ph2 += 48.0 * dt
				y += sin(ph2 * TAU) * exp(-t * 3.5) * 1.3
			"hum":
				ph += (38.0 + t * 30.0) * dt
				ph2 += (400.0 + t * t * 500.0) * dt
				var am := 0.6 + 0.4 * sin(t * TAU * (6.0 + t * 8.0))
				y = (sin(ph * TAU) * 0.8 + sin(ph2 * TAU) * 0.12) * am * minf(t * 2.0, 1.0)
			"orbital":
				ph += (140.0 * exp(-t * 2.2) + 28.0) * dt
				y = tanh(sin(ph * TAU) * 3.0) * 0.9 * exp(-t * 0.9)
				lp += (_rnd() - lp) * (0.3 * exp(-t * 2.0) + 0.03)
				y += lp * exp(-t * 1.3) * 2.2
			"plasma":
				ph += (1100.0 * exp(-t * 14.0) + 220.0) * dt
				y = (fmod(ph, 1.0) * 2.0 - 1.0) * 0.18 * exp(-t * 16.0)
			"boom":
				lp += (_rnd() - lp) * (0.15 * exp(-t * 4.0) + 0.02)
				ph += (70.0 * exp(-t * 6.0) + 35.0) * dt
				y = lp * 2.0 * exp(-t * 3.0) + sin(ph * TAU) * exp(-t * 5.0) * 0.8
			"land":
				ph += (50.0 - t * 30.0) * dt
				lp += (_rnd() - lp) * 0.05
				y = sin(ph * TAU) * exp(-t * 5.0) * 1.4 + lp * exp(-t * 4.0) * 2.0
		var fade := minf(1.0, (n - i) / (RATE * 0.02))
		data.encode_s16(i * 2, int(clampf(tanh(y * 0.6) * fade, -1.0, 1.0) * 32000.0))
	var w := AudioStreamWAV.new()
	w.format = AudioStreamWAV.FORMAT_16_BITS
	w.mix_rate = int(RATE)
	w.stereo = false
	w.data = data
	return w

func _process(_d: float) -> void:
	if pb == null or mute_synth: return
	var n := pb.get_frames_available()
	if n <= 0: return
	var t0 := Time.get_ticks_usec()
	var dt := 1.0 / RATE
	var buf := PackedVector2Array(); buf.resize(n)
	var jl := jet_level
	for s in n:
		t_global += dt
		var wn := _rnd()
		wind_lp += (wn - wind_lp) * 0.02
		wind_lp2 += (wind_lp - wind_lp2) * 0.05
		var gust := 0.55 + 0.45 * sin(t_global * 0.37) * sin(t_global * 0.13 + 1.0)
		var out := wind_lp2 * 1.6 * gust + (wind_lp - wind_lp2) * 0.6 * gust
		if jl > 0.001:
			jet_lp += (wn - jet_lp) * 0.25
			jet_lp2 += (jet_lp - jet_lp2) * 0.1
			out += (jet_lp * 0.7 + jet_lp2 * 1.2 + sin(t_global * TAU * 48.0) * 0.12) * jl
		var o := tanh(out * 0.5) * master
		buf[s] = Vector2(o, o)
	pb.push_buffer(buf)
	last_ms = (Time.get_ticks_usec() - t0) / 1000.0
