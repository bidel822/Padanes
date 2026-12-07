extends Node
# Super delle armi da mischia (porting di js/super.js)
# La barra si riempie colpendo in mischia; a barra piena (Q / LT) parte un attacco speciale per ogni arma.
const SUPER_BASE := 15.0   # danno base (dimezzato: prima il primo boss moriva in un colpo)
var S := {}

func _ready() -> void:
	S = {
		badile = {name = "SPACCATERRA", dur = 0.95, start = badile_start, update = badile_update},
		forcone = {name = "CARICA DEL FORCONE", dur = 0.75, start = forcone_start, update = forcone_update},
		falce = {name = "MIETITURA", dur = 1.7, start = falce_start, update = falce_update, draw = falce_draw},
		mestolo = {name = "POLENTATA CELESTE", dur = 1.05, start = mestolo_start, update = mestolo_update},
		motosega = {name = "FURIA DELLA MOTOSEGA", dur = 1.7, start = motosega_start, update = motosega_update},
		remo = {name = "PIENA DEL PO", dur = 1.35, start = remo_start, update = remo_update},
		mannaia = {name = "PIOGGIA DI MANNAIE", dur = 0.7, start = mannaia_start, update = mannaia_update},
		spino = {name = "CAGLIATA TOTALE", dur = 1.2, start = spino_start, update = spino_update},
		fisarmonica = {name = "LISCIO TRAVOLGENTE", dur = 1.5, start = fisa_start, update = fisa_update},
	}

func get_def(id: String) -> Dictionary: return S.get(id, S.badile)

func sup_hit(p, e, dmg: float, ang: float, knock := 400.0, extra := {}) -> void:
	if e.prop != null:
		G.damage_prop(e.prop, dmg, ang, p)
		return
	var o := {ang = ang, knock = knock, superHit = true, fin = true}
	o.merge(extra, true)
	G.damage_enemy(e, dmg, p, o)

func sup_circle(p, x: float, y: float, r: float, dmg: float, set_, knock := 400.0, extra := {}) -> int:
	var n := 0
	for e in G.targets():
		if set_ != null and set_.has(e): continue
		if U.hyp(e.x - x, e.y - y) > r + e.r * 0.5: continue
		if set_ != null: set_[e] = true
		sup_hit(p, e, dmg, atan2(e.y - y, e.x - x), knock, extra)
		n += 1
	return n

func sup_fx(o: Dictionary) -> void:
	var f := {t = 0.0, dur = 1.0}
	f.merge(o, true)
	G.superFx.append(f)

func start_super(p) -> void:
	Inp.rumble(p.dev, 0.8, 1.0, 0.45)
	var id: String = p.melee.id
	var D_: Dictionary = get_def(id)
	var col: String = p.melee.glow
	p.superE = 0; p.swing = null; p.chg = null; p.combo = 0
	p.sup = {id = id if S.has(id) else "badile", t = 0.0}
	D_.start.call(p, p.sup)
	p.inv = maxf(p.inv, D_.dur + 0.4)
	G.superBanner = {name = D_.name, col = col, sub = p.melee.name, t = 0.0}
	FX.stop(0.12); FX.flash = 0.3; FX.flashColor = col; FX.kick(10)
	FX.ring(p.x, p.y - 20, 140, col, 0.4, 10); FX.ring(p.x, p.y - 20, 90, "#ffffff", 0.3, 4)
	FX.burst(p.x, p.y - 30, 30, col, 520, 0.5, 5, {type = "spark"})
	Sfx.play("super")

# ---------------- Badile: la terra si spacca in una fila di eruzioni ----------------
func badile_start(p, s) -> void:
	s.ang = p.aim; s.n = 0; s.x0 = p.x; s.y0 = p.y
	var pts := []
	for i in 8:
		var d := 40.0 + i * 78
		pts.append(Vector2(p.x + cos(s.ang) * d + randf_range(-14, 14), p.y + sin(s.ang) * d + randf_range(-14, 14)))
	s.pts = pts
	sup_fx({dur = 2.2, add = true, ground = true, draw = func(pen: Pen, f):
		var a := minf(1, f.t * 6) * minf(1, (f.dur - f.t) * 1.5)
		var k := minf(1, f.t / 0.6)
		for wc in [[16.0, U.col("#ff6a1a", 0.35 * a)], [7.0, U.col("#ffcf6a", 0.9 * a)], [2.5, Color(1, 1, 0.9, a)]]:
			var line := PackedVector2Array([Vector2(s.x0, s.y0)])
			var m := maxi(1, int(pts.size() * k))
			for i in m: line.append(pts[i])
			pen.polyline(line, wc[1], wc[0])
	})

func badile_update(p, _dt, s, _c) -> void:
	p.vx = 0; p.vy = 0; p.weaponAng = s.ang + sin(s.t * 30) * 0.2
	while s.n < s.pts.size() and s.t > 0.12 + s.n * 0.075:
		var q: Vector2 = s.pts[s.n]
		var last: bool = s.n == s.pts.size() - 1
		var r := 150.0 if last else 88.0
		sup_circle(p, q.x, q.y, r, SUPER_BASE * p.meleeMul * (7.0 if last else 4.5), {}, 520)
		FXS.play("explosion", q.x, q.y, {add = false, scale = r / 85, speed = 2.4})
		FX.burst(q.x, q.y - 10, 12, "#7a5a3a", 380, 0.8, 9, {type = "chunk", add = false, grav = 900})
		FX.burst(q.x, q.y - 10, 14, "#ffb04a", 420, 0.45, 4, {type = "spark"})
		FX.ring(q.x, q.y, r, "#ffcf6a", 0.35, 7); FX.kick(22 if last else 9)
		if last:
			FX.shock(q.x, q.y, 900, 1.2, 0.6); FX.flash = 0.2; FX.flashColor = "#ffb04a"
		Sfx.play("boom")
		s.n += 1

# ---------------- Forcone: carica fulminea, poi i rebbi esplodono dal suolo ----------------
func forcone_start(p, s) -> void:
	s.ang = p.aim; s.hit = {}; s.path = [Vector2(p.x, p.y)]; s.boom = false

func forcone_update(p, dt, s, _c) -> void:
	p.weaponAng = s.ang
	if s.t < 0.34:
		p.vx = cos(s.ang) * 1500; p.vy = sin(s.ang) * 1500
		sup_circle(p, p.x, p.y, 70, SUPER_BASE * p.meleeMul * 6, s.hit, 700)
		s.path.append(Vector2(p.x, p.y))
		p.afterT -= dt
		if p.afterT <= 0:
			p.afterT = 0.02; G.afterimage(p)
		p.slash.append({a = s.ang, r = 150, life = 0.2, max = 0.2, fin = true, type = "thrust", ch = true})
	else:
		p.vx *= 0.8; p.vy *= 0.8
		if not s.boom and s.t > 0.42:
			s.boom = true
			var P: Array = s.path
			for i in range(1, 8):
				var q: Vector2 = P[int((P.size() - 1) * i / 7.0)]
				G.later(i * 0.035, func():
					sup_circle(p, q.x, q.y, 72, SUPER_BASE * p.meleeMul * 3, {}, 300)
					FXS.play("zap", q.x, q.y, {scale = 1.1, speed = 1.6, add = true})
					FX.burst(q.x, q.y - 20, 10, "#4ee3ff", 380, 0.4, 4, {type = "spark", ang = -PI / 2, spread = 0.5})
					sup_fx({dur = 0.5, add = true, draw = func(pen: Pen, f):
						var k := minf(1, f.t / 0.08)
						var a: float = 1.0 - f.t / f.dur
						for dx in [-12.0, 0.0, 12.0]: pen.line(q.x + dx, q.y, q.x + dx * 1.3, q.y - 60 * k, U.col("#b8f7ff", a), 4)
					})
					Sfx.play("hit")
				)
			FX.kick(12)

# ---------------- Falce: vortice mietitore che risucchia i nemici ----------------
func falce_start(p, s) -> void:
	s.ang = p.aim; s.tick = 0.0

func falce_update(p, dt, s, c) -> void:
	var m := U.hyp(c.mx, c.my)
	if m == 0: m = 1
	p.vx = c.mx / maxf(1, m) * p.speed * 0.6; p.vy = c.my / maxf(1, m) * p.speed * 0.6
	s.ang += dt * 24; p.weaponAng = s.ang
	p.slash.append({a = s.ang, r = 205, life = 0.18, max = 0.18, fin = true, type = "arc", ch = true})
	for e in G.hittables():
		if e.isBoss: continue
		var d := U.dist(e, p)
		if d < 360 and d > 60:
			e.x += (p.x - e.x) / d * 260 * dt; e.y += (p.y - e.y) / d * 260 * dt
	s.tick -= dt
	if s.tick <= 0:
		s.tick = 0.13; sup_circle(p, p.x, p.y, 205, SUPER_BASE * p.meleeMul * 1.6, null, 60); Sfx.play("swing2")
	if randf() < dt * 40:
		var a := randf_range(0, TAU)
		FX.add({x = p.x + cos(a) * 220, y = p.y - 20 + sin(a) * 150, vx = -sin(a) * 300, vy = cos(a) * 200, life = 0.4, size = randf_range(2, 4), color = "#c86bff", type = "spark"})

func falce_draw(pen: Pen, p, s) -> void:
	pen.glow_ell(p.x, p.y - 10, 220, 132, Color(0.78, 0.42, 1, 0.22))
	for i in 3:
		var a0: float = s.ang * (1 + i * 0.3)
		var pts := PackedVector2Array()
		for k in 17:
			var a := a0 + 2.0 * k / 16.0
			pts.append(Vector2(p.x + cos(a) * (90 + i * 50), p.y - 10 + sin(a) * (90 + i * 50) * 0.6))
		pen.polyline(pts, Color(0.94, 0.78, 1, 0.5), 3)

# ---------------- Mestolo: un paiolo gigante di polenta piomba dal cielo ----------------
func mestolo_start(p, s) -> void:
	var R = G.room
	s.x = clampf(p.x + cos(p.aim) * 170, R.x0 + 120, R.x1 - 120); s.y = clampf(p.y + sin(p.aim) * 170, R.y0 + 140, R.y1 - 100); s.hitDone = false
	sup_fx({dur = 0.62, ground = true, draw = func(pen: Pen, f):
		var k := minf(1, f.t / 0.58)
		pen.ell(s.x, s.y, 60 + 150 * k, (60 + 150 * k) * 0.45, Color(0, 0, 0, 0.15 + 0.35 * k))
		pen.dashed_ell(s.x, s.y, 240, 108, U.col("#ffd24a", 0.4 + 0.5 * k), 3, 12, 10, -f.t * 200)
	})
	sup_fx({dur = 0.62, draw = func(pen: Pen, f):
		var k := minf(1, f.t / 0.58)
		var yy: float = s.y - 900 * (1 - k * k) - 60
		pen.ell(s.x, yy, 110, 70, "#3a3a40"); pen.ell(s.x, yy - 18, 110, 34, "#55555c"); pen.ell(s.x, yy - 18, 92, 26, "#ffd24a")
		pen.ell(s.x - 20, yy - 22, 30, 8, Color(1, 0.94, 0.63, 0.7))
		pen.arc(s.x, yy - 10, 120, PI * 1.1, PI * 1.9, "#2a2a30", 6)
	})

func mestolo_update(p, _dt, s, _c) -> void:
	p.vx = 0; p.vy = 0; p.weaponAng = -PI / 2 + minf(1, s.t / 0.5) * 2
	if not s.hitDone and s.t >= 0.6:
		s.hitDone = true
		var Dm: float = SUPER_BASE * p.meleeMul
		sup_circle(p, s.x, s.y, 240, Dm * 9, {}, 750)
		G.add_hazard(Hazard.new({type = "circle", kind = "puddle", x = s.x, y = s.y, r = 230, delay = 0, dur = 4, tick = 0.5, dmg = Dm * 0.4, slow = 0.6, team = "player", color = "#ffd24a", owner = p, knock = 0}))
		for i in 3: G.add_hazard(Hazard.new({type = "ring", x = s.x, y = s.y, spd = 700, maxR = 460, w = 46, delay = i * 0.14, dmg = Dm * 2, team = "player", color = "#fff2b0", owner = p, knock = 500}))
		FXS.play("explosion", s.x, s.y, {add = false, scale = 2.6, speed = 1.8}); FXS.play("splash", s.x, s.y, {add = false, scale = 2.2, speed = 1.4})
		FX.burst(s.x, s.y - 30, 40, "#ffd24a", 600, 0.8, 9, {add = false, grav = 900})
		FX.burst(s.x, s.y - 30, 24, "#fff2b0", 500, 0.5, 4, {type = "spark"})
		FX.shock(s.x, s.y, 1400, 1.4, 0.7); FX.kick(28); FX.stop(0.1); FX.flash = 0.25; FX.flashColor = "#ffe27a"; Sfx.play("boom")

# ---------------- Motosega: raffica di scatti da un nemico all'altro ----------------
func motosega_start(_p, s) -> void:
	s.tick = 0.0; s.last = {}

func motosega_update(p, dt, s, _c) -> void:
	p.vx *= 0.85; p.vy *= 0.85; s.tick -= dt
	p.slash.append({a = G.time * 30, r = 100, life = 0.12, max = 0.12, fin = true, type = "arc", ch = true}); p.weaponAng = G.time * 30
	if s.tick > 0: return
	s.tick = 0.13
	var best = null
	var bs := 1e9
	for e in G.targets():
		var d := U.dist(p, e)
		if d > 520: continue
		var sc := d + (600.0 if G.time - s.last.get(e, -9.0) < 0.5 else 0.0)
		if sc < bs:
			bs = sc; best = e
	if best != null:
		s.last[best] = G.time
		var a := U.ang_to(p, best)
		var d2 := maxf(0, U.dist(p, best) - best.r - 26)
		G.afterimage(p)
		var x0: float = p.x
		var y0: float = p.y
		p.x += cos(a) * d2; p.y += sin(a) * d2; p.aim = a; p.clamp_room()
		var x1: float = p.x
		var y1: float = p.y
		sup_fx({dur = 0.25, add = true, draw = func(pen: Pen, f):
			var k: float = 1.0 - f.t / f.dur
			pen.line(x0, y0 - 25, x1, y1 - 25, U.col("#ff4a3a", 0.8 * k), maxf(0.5, 12 * k))
			pen.line(x0, y0 - 25, x1, y1 - 25, Color(1, 0.9, 0.86, k), maxf(0.5, 3 * k))
		})
	sup_circle(p, p.x, p.y, 110, SUPER_BASE * p.meleeMul * 2.2, null, 160)
	FX.burst(p.x, p.y - 25, 16, U.pick(["#ff4a3a", "#ffb0a0", "#ffd24a"]), 480, 0.3, 3, {type = "spark"}); FX.kick(6)
	Sfx.play("saw")

# ---------------- Remo: un'onda di piena del Po travolge tutto ----------------
func remo_front(t: float) -> float: return 40 + t * 760

func remo_start(p, s) -> void:
	s.ang = p.aim; s.x = p.x; s.y = p.y; s.hit = {}
	sup_fx({dur = 1.35, ground = true, draw = func(pen: Pen, f): remo_wave(pen, s, f.t)})

func remo_update(p, dt, s, _c) -> void:
	p.vx = 0; p.vy = 0; p.weaponAng = s.ang + sin(s.t * 12) * 0.6
	var d := remo_front(s.t)
	var w: float = 200 + s.t * 120
	var c := cos(s.ang); var sn := sin(s.ang)
	for e in G.targets():
		if s.hit.has(e):
			if not e.isBoss and e.prop == null and U.hyp(e.x - s.x, e.y - s.y) < d:
				e.kx += c * 900 * dt * 6; e.ky += sn * 900 * dt * 6
			continue
		var dx: float = e.x - s.x
		var dy: float = e.y - s.y
		var along := dx * c + dy * sn
		var perp := absf(-dx * sn + dy * c)
		if along < d + 20 and along > d - 90 and perp < w:
			s.hit[e] = true; sup_hit(p, e, SUPER_BASE * p.meleeMul * 8, s.ang, 1100)
			if not e.isBoss and e.prop == null: e.stunT = 1
	if randf() < dt * 30:
		var o := randf_range(-w, w)
		FXS.play("splash", s.x + c * d - sn * o, s.y + sn * d + c * o, {add = false, scale = randf_range(0.6, 1.1), speed = 1.8})

func remo_wave(pen: Pen, s, t: float) -> void:
	var d := remo_front(t)
	var w := 200 + t * 120
	var a := minf(1, (1.35 - t) * 3)
	var xf := Transform2D(s.ang, Vector2(s.x, s.y))
	var pts := PackedVector2Array([xf * Vector2(d - 160, -w)])
	for i in 21:
		var yy := -w + i * w / 10
		pts.append(xf * Vector2(d + sin(i * 1.3 + t * 18) * 10 - absf(yy / w) * 40, yy))
	pts.append(xf * Vector2(d - 160, w))
	pen.poly(pts, Color(0.27, 0.67, 0.94, 0.55 * a))
	for i in 21:
		var yy2 := -w + i * w / 10
		var q := xf * Vector2(d + sin(i * 1.3 + t * 18) * 10 - absf(yy2 / w) * 40, yy2)
		pen.ell(q.x, q.y, 7, 5, Color(1, 1, 1, 0.85 * a))

# ---------------- Mannaia: corona di mannaie rotanti che tornano indietro ----------------
func mannaia_start(_p, s) -> void: s.waves = 0

func mannaia_update(p, _dt, s, _c) -> void:
	p.vx = 0; p.vy = 0; p.weaponAng = G.time * 20
	while s.waves < 2 and s.t >= s.waves * 0.25:
		var Dm: float = SUPER_BASE * p.meleeMul
		for i in 8:
			var a: float = i * TAU / 8 + s.waves * TAU / 16
			G.add_proj(Proj.new({x = p.x, y = p.y, vx = cos(a) * 820, vy = sin(a) * 820, r = 24, dmg = Dm * 4.5, team = "player", life = 2.2, kind = "axe", color = "#ff3a4a", owner = p, z = 26, pierce = 99, boomerang = p, noWall = true, poison = Dm * 0.5, bleed = true}))
		FX.ring(p.x, p.y - 20, 160, "#ff3a4a", 0.35, 8); FX.burst(p.x, p.y - 25, 20, "#ffb0b8", 420, 0.4, 4, {type = "spark"}); FX.kick(10); Sfx.play("swing2")
		s.waves += 1

# ---------------- Spino: esplosione di cagliata che invischia la stanza ----------------
func spino_start(p, s) -> void:
	s.waves = 0
	var Dm: float = SUPER_BASE * p.meleeMul
	for e in G.hittables():
		if U.dist(e, p) < 420 and not e.isBoss:
			e.slowT = 3.5; e.slow = 0.75
	G.add_hazard(Hazard.new({type = "circle", kind = "puddle", x = p.x, y = p.y, r = 210, delay = 0, dur = 3.5, tick = 0.5, dmg = Dm * 0.35, slow = 0.65, team = "player", color = "#fff3c0", owner = p, knock = 0}))

func spino_update(p, _dt, s, _c) -> void:
	p.vx = 0; p.vy = 0; p.weaponAng = G.time * 28
	p.slash.append({a = G.time * 28, r = 90, life = 0.15, max = 0.15, fin = true, type = "arc", ch = true})
	while s.waves < 3 and s.t >= s.waves * 0.3:
		var Dm: float = SUPER_BASE * p.meleeMul
		for i in 20:
			var a: float = i * TAU / 20 + s.waves * 0.16
			G.add_proj(Proj.new({x = p.x, y = p.y, vx = cos(a) * 540, vy = sin(a) * 540, r = 12, dmg = Dm * 1.3, team = "player", life = 0.9, kind = "curd", color = "#fff8e0", owner = p, z = 22, pierce = 2}))
		G.add_hazard(Hazard.new({type = "ring", x = p.x, y = p.y, spd = 800, maxR = 380, w = 50, delay = 0, dmg = Dm * 1.6, team = "player", color = "#ffffff", owner = p, knock = 300, slow = 0.7}))
		FX.burst(p.x, p.y - 20, 30, "#fff8e0", 500, 0.6, 6, {add = false, grav = 600}); FX.kick(9); Sfx.play("splash")
		s.waves += 1

# ---------------- Fisarmonica: onde di liscio che fanno ballare i nemici ----------------
func fisa_start(p, s) -> void:
	s.waves = 0
	for e in G.hittables():
		if not e.isBoss and U.dist(e, p) < 800: e.stunT = 2.2
	var Dm: float = SUPER_BASE * p.meleeMul
	for i in 12:
		var a := i * TAU / 12
		G.add_proj(Proj.new({x = p.x, y = p.y, vx = cos(a) * 480, vy = sin(a) * 480, r = 10, dmg = Dm * 1.2, team = "player", life = 1.8, kind = "note", color = "#ff8ae0", owner = p, z = 30, homing = 5, pierce = 1}))

func fisa_update(p, dt, s, _c) -> void:
	p.vx = 0; p.vy = 0; p.weaponAng = sin(s.t * 10) * 0.8 - 0.4
	while s.waves < 4 and s.t >= s.waves * 0.3:
		G.add_hazard(Hazard.new({type = "ring", x = p.x, y = p.y, spd = 680, maxR = 580, w = 64, delay = 0, dmg = SUPER_BASE * p.meleeMul * 2.6, team = "player", color = "#ffc0f0" if s.waves % 2 else "#ff6ad0", owner = p, knock = 500}))
		FX.shock(p.x, p.y - 20, 900, 0.9, 0.5); FX.kick(8)
		var fs := [523, 659, 784]
		for i in 3: Sfx.tone(fs[i] * (1 + s.waves * 0.12), 0.25, "triangle", 0.06, null, i * 0.05)
		s.waves += 1
	if randf() < dt * 14: FX.text(p.x + randf_range(-200, 200), p.y - randf_range(40, 160), U.pick(["♪", "♫", "♬"]), U.pick(["#ff8ae0", "#ffc0f0", "#fff"]), 26)
