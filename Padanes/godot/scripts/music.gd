extends Node
# Musica procedurale (porting di Music di js/engine.js): "liscio padano incupito"
const SR := 22050
var mode := "hub"
var root := 45
var step := 0
var next_s := 0
var clock := 0
var voices: Array = []   # [buffer, pos]
var notes := {}
var out_gain := 1.0
var player: AudioStreamPlayer
var pb: AudioStreamGeneratorPlayback
var sfx

func setup(s) -> void:
	sfx = s
	player = AudioStreamPlayer.new()
	var g := AudioStreamGenerator.new()
	g.mix_rate = SR
	g.buffer_length = 0.25
	player.stream = g
	player.volume_db = linear_to_db(0.22 * 0.55 * 1.6)
	add_child(player)
	player.play()
	pb = player.get_stream_playback()
	process_mode = Node.PROCESS_MODE_ALWAYS

func set_mode(m: String, r = null) -> void:
	mode = m
	if r != null: root = int(r)

func _freq(m: float) -> float: return 440.0 * pow(2.0, (m - 69.0) / 12.0)

func _note(m: int, d: float, type: String, v: float, cutoff: float) -> PackedFloat32Array:
	var key := "%d|%.2f|%s|%.3f|%d" % [m, d, type, v, int(cutoff)]
	if notes.has(key): return notes[key]
	var n := int((d + 0.05) * SR)
	var out := PackedFloat32Array(); out.resize(n)
	var bq = sfx.Biquad.new(); bq.setup("lowpass", cutoff, 0.7, SR)
	var f := _freq(m); var ph := 0.0
	for i in n:
		var t := float(i) / SR
		ph += f / SR
		var g: float
		if t < 0.01: g = v * t / 0.01
		elif t < d: g = v * pow(0.0001 / v, (t - 0.01) / (d - 0.01))
		else: g = 0.0
		out[i] = bq.run(sfx._osc(type, ph)) * g
	notes[key] = out
	return out

func _perc(kind: String) -> PackedFloat32Array:
	var key := "perc" + kind
	if notes.has(key): return notes[key]
	var out := PackedFloat32Array()
	if kind == "kick":
		var n := int(0.25 * SR); out.resize(n); var ph := 0.0
		for i in n:
			var t := float(i) / SR
			ph += 130.0 * pow(40.0 / 130.0, minf(1.0, t / 0.15)) / SR
			out[i] = sin(ph * TAU) * (0.5 * pow(0.002, minf(1.0, t / 0.2)))
	else:
		var d := 0.15 if kind == "snare" else 0.04
		var v := 0.18 if kind == "snare" else 0.06
		var n2 := int((d + 0.02) * SR); out.resize(n2)
		var bq = sfx.Biquad.new(); bq.setup("highpass", 1500.0 if kind == "snare" else 7000.0, 0.7, SR)
		var off := randi() % 10000
		for i in n2:
			var t := float(i) / SR
			out[i] = bq.run(sfx.noise_buf[(off + i) % SR]) * v * pow(0.001 / v, minf(1.0, t / d))
	notes[key] = out
	return out

func _schedule_step() -> void:
	var prog := [0, -4, 3, -2]
	var arp := [0, 3, 7, 12, 7, 3, 10, 7]
	var s := step
	var bar := (s / 16) % 4
	var r: int = root + prog[bar]
	var combat := mode == "combat" or mode == "boss"
	if mode == "title" or mode == "hub":
		if s % 8 == 0: _add(_note(r - 12, 1.6, "triangle", 0.12, 600))
		if s % 2 == 0: _add(_note(r + 12 + arp[(s / 2) % 8], 0.5, "triangle", 0.035, 2200))
		if s % 16 == 8: _add(_note(r + 7, 1.2, "sine", 0.04, 1200))
	else:
		var boss := mode == "boss"
		if s % 4 == 0: _add(_note(r - 12, 0.3, "sawtooth", 0.1, 500))
		if s % 4 == 2: _add(_note(r - 12 + (7 if s % 8 == 6 else 0), 0.18, "sawtooth", 0.07, 500))
		if combat:
			if s % 8 == 0 or (boss and s % 8 == 5): _add(_perc("kick"))
			if s % 8 == 4: _add(_perc("snare"))
			if s % 2 == 1: _add(_perc("hat"))
			if s % 2 == 0: _add(_note(r + 12 + arp[(s / 2) % 8], 0.18, "square", 0.035 if boss else 0.025, 1600))
			if boss and s % 16 == 0: _add(_note(r + 24, 1.0, "sawtooth", 0.03, 2400))
		elif s % 4 == 0: _add(_note(r + 12 + arp[(s / 4) % 8], 0.4, "triangle", 0.03, 1800))
	var dt := 0.115 if mode == "boss" else (0.13 if mode == "combat" else 0.2)
	next_s += int(dt * SR)
	step += 1

func _add(buf: PackedFloat32Array) -> void:
	if voices.size() < 24: voices.append([buf, 0])

func _process(_d: float) -> void:
	if pb == null: return
	var n := pb.get_frames_available()
	if n <= 0: return
	var frames := PackedVector2Array(); frames.resize(n)
	for i in n:
		if clock >= next_s: _schedule_step()
		var acc := 0.0
		var j := voices.size() - 1
		while j >= 0:
			var v = voices[j]
			var buf: PackedFloat32Array = v[0]
			var p: int = v[1]
			if p >= buf.size(): voices.remove_at(j)
			else:
				acc += buf[p]; v[1] = p + 1
			j -= 1
		acc *= out_gain
		frames[i] = Vector2(acc, acc)
		clock += 1
	pb.push_buffer(frames)
