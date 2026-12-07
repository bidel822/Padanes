extends Node
# Audio sintetizzato (porting di Sfx/Music di js/engine.js): i suoni sono calcolati una volta e messi in cache
const SR := 22050
var muted := false
var cache := {}
var players: Array[AudioStreamPlayer] = []
var last := {}
var noise_buf := PackedFloat32Array()

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	seed(1234)
	noise_buf.resize(SR)
	for i in SR: noise_buf[i] = randf() * 2.0 - 1.0
	randomize()
	for i in 24:
		var p := AudioStreamPlayer.new()
		p.volume_db = linear_to_db(0.55 * 0.8)
		add_child(p)
		players.append(p)
	Music.setup(self)

# ---------- sintesi ----------
class Buf:
	var d := PackedFloat32Array()
	func ensure(n: int) -> void:
		if d.size() < n: d.resize(n)

func _osc(type: String, ph: float) -> float:
	var x := fposmod(ph, 1.0)
	match type:
		"square": return 1.0 if x < 0.5 else -1.0
		"sawtooth": return 2.0 * x - 1.0
		"triangle": return 4.0 * absf(x - 0.5) - 1.0
		_: return sin(x * TAU)

func tone_into(b: Buf, f: float, d: float, type := "square", v := 0.15, f2 = null, delay := 0.0) -> void:
	var s0 := int(delay * SR)
	var n := int((d + 0.02) * SR)
	b.ensure(s0 + n)
	var ph := 0.0
	for i in n:
		var t := float(i) / SR
		var k := minf(1.0, t / d)
		var fr := f if f2 == null else f * pow(maxf(20.0, float(f2)) / f, k)
		ph += fr / SR
		var g := v * pow(0.001 / v, k) if t < d else 0.0
		b.d[s0 + i] += _osc(type, ph) * g

class Biquad:
	var b0 := 0.0; var b1 := 0.0; var b2 := 0.0; var a1 := 0.0; var a2 := 0.0
	var x1 := 0.0; var x2 := 0.0; var y1 := 0.0; var y2 := 0.0
	func setup(type: String, f: float, q: float, sr: float) -> void:
		f = clampf(f, 10.0, sr * 0.45)
		var w := TAU * f / sr
		var cw := cos(w); var sw := sin(w)
		var al := sw / (2.0 * maxf(0.0001, q))
		var a0 := 1.0 + al
		match type:
			"highpass":
				b0 = (1 + cw) / 2; b1 = -(1 + cw); b2 = (1 + cw) / 2
			"bandpass":
				b0 = al; b1 = 0; b2 = -al
			_:
				b0 = (1 - cw) / 2; b1 = 1 - cw; b2 = (1 - cw) / 2
		a1 = -2 * cw; a2 = 1 - al
		b0 /= a0; b1 /= a0; b2 /= a0; a1 /= a0; a2 /= a0
	func run(x: float) -> float:
		var y := b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
		x2 = x1; x1 = x; y2 = y1; y1 = y
		return y

func noise_into(b: Buf, d: float, v := 0.15, freq := 1200.0, type := "lowpass", f2 = null, delay := 0.0, q := 1.0) -> void:
	var s0 := int(delay * SR)
	var n := int((d + 0.02) * SR)
	b.ensure(s0 + n)
	var bq := Biquad.new()
	var off := randi() % (SR / 2)
	for i in n:
		var t := float(i) / SR
		var k := minf(1.0, t / d)
		if i % 32 == 0:
			var fr := freq if f2 == null else freq * pow(float(f2) / freq, k)
			bq.setup(type, fr, q, SR)
		var g := v * pow(0.001 / v, k) if t < d else 0.0
		b.d[s0 + i] += bq.run(noise_buf[(off + i) % SR]) * g

func _to_stream(b: Buf, gain := 1.0) -> AudioStreamWAV:
	var w := AudioStreamWAV.new()
	w.format = AudioStreamWAV.FORMAT_16_BITS
	w.mix_rate = SR
	var bytes := PackedByteArray()
	bytes.resize(b.d.size() * 2)
	for i in b.d.size():
		bytes.encode_s16(i * 2, int(clampf(b.d[i] * gain, -1.0, 1.0) * 32000.0))
	w.data = bytes
	return w

func _build(n: String) -> AudioStreamWAV:
	var b := Buf.new()
	match n:
		"swing": noise_into(b, 0.14, 0.13, 3000, "bandpass", 500, 0, 2)
		"swing2": noise_into(b, 0.22, 0.18, 4000, "bandpass", 300, 0, 2); tone_into(b, 220, 0.15, "sawtooth", 0.04, 110)
		"hit": tone_into(b, 160, 0.09, "square", 0.12, 50); noise_into(b, 0.07, 0.18, 1500)
		"crit": tone_into(b, 900, 0.12, "square", 0.08, 300); noise_into(b, 0.1, 0.2, 3000)
		"shoot": tone_into(b, 520, 0.08, "square", 0.06, 180); noise_into(b, 0.05, 0.08, 5000, "highpass")
		"nail": tone_into(b, 1200, 0.04, "square", 0.04, 600)
		"saw": noise_into(b, 0.08, 0.12, 2200, "bandpass", 3500, 0, 3); tone_into(b, 140, 0.08, "sawtooth", 0.05, 180)
		"spray": noise_into(b, 0.08, 0.06, 5000, "highpass")
		"shotgun": noise_into(b, 0.25, 0.3, 1500, "lowpass", 200); tone_into(b, 90, 0.2, "sine", 0.2, 40)
		"dash": noise_into(b, 0.18, 0.12, 600, "bandpass", 2500, 0, 1.5)
		"hurt": tone_into(b, 300, 0.25, "sawtooth", 0.14, 80); noise_into(b, 0.15, 0.2, 900)
		"ehit": tone_into(b, 260, 0.06, "triangle", 0.08, 120)
		"die": noise_into(b, 0.3, 0.15, 800, "lowpass", 120); tone_into(b, 180, 0.25, "sawtooth", 0.05, 50)
		"coin": tone_into(b, 1320, 0.06, "square", 0.05); tone_into(b, 1760, 0.1, "square", 0.05, null, 0.05)
		"boon":
			var fs := [523, 659, 784, 1047]
			for i in 4: tone_into(b, fs[i], 0.3, "triangle", 0.08, null, i * 0.07)
		"heal":
			var fs2 := [392, 523, 659]
			for i in 3: tone_into(b, fs2[i], 0.25, "sine", 0.1, null, i * 0.06)
		"door": tone_into(b, 110, 0.5, "sawtooth", 0.06, 220); noise_into(b, 0.5, 0.08, 400, "lowpass", 1200)
		"boom": noise_into(b, 0.6, 0.35, 900, "lowpass", 60); tone_into(b, 80, 0.5, "sine", 0.3, 30)
		"eshoot": tone_into(b, 700, 0.07, "triangle", 0.035, 350)
		"tele": tone_into(b, 440, 0.12, "sine", 0.04, 880)
		"whistle": tone_into(b, 2400, 0.35, "sine", 0.06, 2600); tone_into(b, 2500, 0.2, "sine", 0.05, null, 0.4)
		"spawn": noise_into(b, 0.4, 0.07, 300, "lowpass", 1500)
		"select": tone_into(b, 660, 0.05, "square", 0.04)
		"buy":
			var fs3 := [660, 880, 1320]
			for i in 3: tone_into(b, fs3[i], 0.12, "square", 0.05, null, i * 0.05)
		"deny": tone_into(b, 150, 0.2, "square", 0.08, 100)
		"clear":
			var fs4 := [392, 494, 587, 784]
			for i in 4: tone_into(b, fs4[i], 0.4, "triangle", 0.08, null, i * 0.09)
		"bossdie":
			noise_into(b, 1.5, 0.35, 1200, "lowpass", 50)
			var fs5 := [196, 147, 98]
			for i in 3: tone_into(b, fs5[i], 0.8, "sawtooth", 0.08, fs5[i] / 2.0, i * 0.2)
		"revive":
			var fs6 := [262, 330, 392, 523, 659]
			for i in 5: tone_into(b, fs6[i], 0.4, "sine", 0.1, null, i * 0.08)
		"laser": tone_into(b, 1800, 0.3, "sawtooth", 0.05, 200)
		"charged":
			var fs7 := [523, 784, 1047, 1568]
			for i in 4: tone_into(b, fs7[i], 0.18, "square", 0.05, null, i * 0.04)
			noise_into(b, 0.25, 0.08, 6000, "highpass")
		"chargeblast": noise_into(b, 0.5, 0.35, 1800, "lowpass", 90); tone_into(b, 140, 0.45, "sawtooth", 0.14, 40); tone_into(b, 1400, 0.2, "square", 0.05, 200)
		"super":
			noise_into(b, 0.6, 0.25, 400, "bandpass", 4000, 0, 1.2)
			var fs8 := [262, 392, 523, 784, 1047]
			for i in 5: tone_into(b, fs8[i], 0.3, "sawtooth", 0.05, null, i * 0.05)
		"crash": noise_into(b, 0.25, 0.25, 1200, "bandpass", 300, 0, 1.2); tone_into(b, 120, 0.15, "square", 0.06, 60)
		"barrel": noise_into(b, 1.1, 0.45, 1400, "lowpass", 40); tone_into(b, 70, 0.8, "sine", 0.35, 25); noise_into(b, 0.3, 0.2, 5000, "highpass", 800)
		"splash": noise_into(b, 0.4, 0.15, 2000, "bandpass", 300, 0, 0.8)
	return _to_stream(b)

func _play_stream(s: AudioStream, vol := 1.0) -> void:
	if muted: return
	for p in players:
		if not p.playing:
			p.stream = s
			p.volume_db = linear_to_db(0.44 * vol)
			p.play()
			return

func play(n: String) -> void:
	var now := Time.get_ticks_msec() / 1000.0
	if last.has(n) and now - last[n] < 0.035: return
	last[n] = now
	if not cache.has(n): cache[n] = _build(n)
	_play_stream(cache[n])

func tone(f: float, d: float, type := "square", v := 0.15, f2 = null, delay := 0.0) -> void:
	var key := "t%d|%.2f|%s|%.3f|%s|%.2f" % [int(f), d, type, v, str(f2), delay]
	if not cache.has(key):
		var b := Buf.new()
		tone_into(b, f, d, type, v, f2, delay)
		cache[key] = _to_stream(b)
	_play_stream(cache[key])

func beep(f: float) -> void: tone(snappedf(f, 25.0), 0.06, "square", 0.045)
func charge_tick(k: float) -> void:
	var q := snappedf(k, 0.1)
	tone(260 + q * 700, 0.12, "triangle", 0.05, 320 + q * 800)
func toggle_mute() -> void:
	muted = not muted
	Music.out_gain = 0.0 if muted else 1.0
