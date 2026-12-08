extends Node
# Effetti: particelle, testi, shake, hitstop (porting di FX di js/engine.js) + fogli di effetti (FXS di js/fxsheets.js)
var parts: Array = []
var texts: Array = []
var shocks: Array = []
var shake := 0.0
var hitstop := 0.0
var flash := 0.0
var flashColor := "#fff"
# quota (unità di gioco) delle particelle create da burst_z/ring_z; ZK porta le altezze pensate per gli
# sprite del gioco 2D (personaggio alto ~57) sui modelli 3D (alti ~84)
var _z := -1.0
const ZK := 1.45

func clear() -> void:
	parts.clear(); texts.clear(); shocks.clear(); shake = 0.0; hitstop = 0.0

func add(p: Dictionary) -> Dictionary:
	p.life = p.get("life", 0.5); p.max = p.life
	if not p.has("vx"): p.vx = 0.0
	if not p.has("vy"): p.vy = 0.0
	if not p.has("size"): p.size = 3.0
	if not p.has("drag"): p.drag = 3.0
	if not p.has("grav"): p.grav = 0.0
	if not p.has("type"): p.type = "dot"
	if not p.has("add"): p.add = true
	if _z >= 0.0 and not p.has("z"): p.z = _z
	if parts.size() < 1600: parts.append(p)
	return p

func burst(x: float, y: float, n: int, color, spd := 220.0, life := 0.5, size := 3.0, opt := {}) -> void:
	for i in n:
		var a: float
		if opt.has("ang"):
			var sp: float = opt.get("spread", 0.6)
			a = opt.ang + randf_range(-sp, sp)
		else: a = randf_range(0, TAU)
		var s := randf_range(spd * 0.3, spd)
		add({x = x, y = y, vx = cos(a) * s, vy = sin(a) * s, life = randf_range(life * 0.5, life), size = randf_range(size * 0.5, size), color = color, type = opt.get("type", "dot"), grav = opt.get("grav", 0.0), drag = opt.get("drag", 3.0), add = opt.get("add", true)})

# come burst/ring ma a quota z sopra il punto (x, y) a terra
func burst_z(z: float, x: float, y: float, n: int, color, spd := 220.0, life := 0.5, size := 3.0, opt := {}) -> void:
	_z = z; burst(x, y, n, color, spd, life, size, opt); _z = -1.0

func ring_z(z: float, x: float, y: float, r: float, color, life := 0.35, w := 4.0) -> void:
	_z = z; ring(x, y, r, color, life, w); _z = -1.0

func ring(x: float, y: float, r: float, color, life := 0.35, w := 4.0) -> void:
	add({x = x, y = y, type = "ring", r0 = 4.0, r1 = r, color = color, life = life, size = w, drag = 0.0})

func text(x: float, y: float, s, color = "#fff", size := 22.0, crit := false) -> void:
	texts.append({x = x + randf_range(-8, 8), y = y, y0 = y, str = str(s), color = color, size = size, life = 0.9, max = 0.9, vy = -70.0, crit = crit})

func shock(x: float, y: float, size := 400.0, s := 1.0, life := 0.5) -> void:
	if shocks.size() >= 4: shocks.pop_front()
	shocks.append({x = x, y = y, size = size, str = s, t = 0.0, max = life})

func kick(s: float) -> void:
	shake = minf(28.0, maxf(shake, s))
	if s >= 4: Inp.rumble_all(minf(1.0, s / 24.0), 0.08 + s / 160.0)
func stop(t: float) -> void: hitstop = maxf(hitstop, t)

func update(dt: float) -> void:
	var i := parts.size() - 1
	while i >= 0:
		var p = parts[i]
		p.life -= dt
		if p.life <= 0:
			parts[i] = parts[parts.size() - 1]; parts.pop_back(); i -= 1; continue
		var k := exp(-p.drag * dt)
		p.vx *= k; p.vy *= k; p.vy += p.grav * dt
		if p.has("wander"):
			p.vx += (randf() - 0.5) * p.wander * dt * 8; p.vy += (randf() - 0.5) * p.wander * dt * 8
		p.x += p.vx * dt; p.y += p.vy * dt
		i -= 1
	i = texts.size() - 1
	while i >= 0:
		var t = texts[i]
		t.life -= dt; t.y += t.vy * dt; t.vy *= exp(-3 * dt)
		if t.life <= 0: texts.remove_at(i)
		i -= 1
	i = shocks.size() - 1
	while i >= 0:
		shocks[i].t += dt
		if shocks[i].t >= shocks[i].max: shocks.remove_at(i)
		i -= 1
	shake = maxf(0.0, shake - dt * 60)
	flash = maxf(0.0, flash - dt * 3)

func draw(pen: Pen, additive: bool) -> void:
	var b0 := pen.base
	var lifted := false
	for p in parts:
		if p.add != additive: continue
		# in quota: lo stesso piano del pavimento, sollevato (la camera è ortografica)
		if p.has("z") and pen.proj.is_valid() and p.type != "sheet":
			pen.base = Transform2D(b0.x, b0.y, pen.proj.call(0.0, 0.0, maxf(0.0, p.z) * ZK)); pen.reset(); lifted = true
		elif lifted:
			pen.base = b0; pen.reset(); lifted = false
		var t: float = p.life / p.max
		pen.alpha = minf(1.0, t * 1.5)
		match p.type:
			"dot": pen.circ(p.x, p.y, p.size * (0.4 + t * 0.6), p.color)
			"spark": pen.line(p.x, p.y, p.x - p.vx * 0.04, p.y - p.vy * 0.04, p.color, p.size * t + 0.5)
			"smoke":
				pen.alpha = t * 0.35
				pen.circ(p.x, p.y, p.size * (1.6 - t * 0.6), p.color)
			"ring": pen.ring(p.x, p.y, lerpf(p.r1, p.r0, t), p.color, p.size * t + 0.5)
			"chunk":
				pen.ci.draw_set_transform_matrix(pen.base * Transform2D(p.life * 10, Vector2(p.x, p.y)))
				pen.ci.draw_rect(Rect2(-p.size / 2, -p.size / 2, p.size, p.size), pen.c(p.color))
				pen.reset()
			"sheet": FXS.draw_part(pen, p)
			"ghost":
				pen.alpha = t * 0.5
				p.draw.call(pen, p, t)
	pen.alpha = 1.0
	pen.base = b0; pen.reset()

func draw_texts(pen: Pen) -> void:
	for t in texts:
		var a := minf(1.0, t.life / t.max * 2)
		var sc: float = 1.0 + maxf(0.0, (t.life - t.max + 0.15) * 4) if t.crit else 1.0
		pen.alpha = a
		pen.text(t.str, t.x, t.y, t.size * sc, t.color, 0, Color(0, 0, 0, 0.85), 6)
	pen.alpha = 1.0
