extends Node
# Super: una per ogni coppia di armi (mischia + distanza).
# La barra si riempie colpendo in mischia; a barra piena (Q / LT) parte la mossa dell'arma da mischia, e
# l'arma a distanza ci mette il suo elemento a ogni impatto (sassi, chiodi, pallettoni, cotechini, dardi,
# verderame, forme, note) più un finale tutto suo quando la mossa finisce.
const SUPER_BASE := 15.0   # danno base (dimezzato: prima il primo boss moriva in un colpo)
var S := {}
var R := {}    # elemento dell'arma a distanza: suffisso del nome, colore, spiegazione, impatto e finale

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
	R = {
		fionda = {suf = "A SASSATE", col = "#ffe27a", impact = r_fionda, finale = f_fionda,
			desc = "Ogni impatto scaglia sassi tutto intorno; alla fine una grandinata di sassi cade sui nemici."},
		sparachiodi = {suf = "CHIODATA", col = "#cfe8ff", impact = r_chiodi, finale = f_chiodi,
			desc = "Ogni impatto spara una corona di chiodi; alla fine tre giri di chiodi rotanti."},
		doppietta = {suf = "A PALLETTONI", col = "#ffb36b", impact = r_doppietta, finale = f_doppietta,
			desc = "Ogni impatto spara una rosata verso il nemico più vicino; alla fine due colpi di doppietta, avanti e dietro."},
		cotechini = {suf = "AL COTECHINO", col = "#ff8aa0", impact = r_cotechini, finale = f_cotechini,
			desc = "Ogni impatto esplode; alla fine una pioggia di cotechini sui nemici più vicini."},
		balestra = {suf = "A DARDI", col = "#c8ffb0", impact = r_balestra, finale = f_balestra,
			desc = "Ogni impatto scocca un dardo che trapassa verso il nemico più vicino; alla fine una stella di dardi."},
		verderame = {suf = "AL VERDERAME", col = "#5affc8", impact = r_verderame, finale = f_verderame,
			desc = "Ogni impatto lascia una pozza velenosa; alla fine una grande nube di verderame."},
		lanciaforme = {suf = "AL PARMIGIANO", col = "#ffd86a", impact = r_forme, finale = f_forme,
			desc = "Ogni impatto fa rotolare via una forma; alla fine sei forme giganti a raggiera."},
		tromba = {suf = "IN FANFARA", col = "#ff8ae0", impact = r_tromba, finale = f_tromba,
			desc = "Ogni impatto suona note che inseguono i nemici; alla fine tre ondate di note."},
	}

# nome e spiegazione della super di una coppia di armi
func combo_name(mid: String, rid: String) -> String:
	return get_def(mid).name + (" " + R[rid].suf if R.has(rid) else "")

func combo_desc(mid: String, rid: String) -> String:
	return G.SUPER_DESC.get(mid, "") + (" " + R[rid].desc if R.has(rid) else "")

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
	var rid: String = p.ranged.id
	p.sup = {id = id if S.has(id) else "badile", rid = rid, t = 0.0, rn = 0}
	D_.start.call(p, p.sup)
	p.inv = maxf(p.inv, D_.dur + 0.4)
	G.superBanner = {name = combo_name(p.sup.id, rid), col = col, sub = p.melee.name + "  +  " + p.ranged.name, col2 = R[rid].col if R.has(rid) else "#e8dcc0", t = 0.0}
	FX.stop(0.12); FX.flash = 0.3; FX.flashColor = col; FX.kick(10)
	FX.ring_z(20, p.x, p.y, 140, col, 0.4, 10); FX.ring_z(20, p.x, p.y, 90, "#ffffff", 0.3, 4)
	FX.burst_z(30, p.x, p.y, 30, col, 520, 0.5, 5, {type = "spark"})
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
		impact(p, s, q.x, q.y, 1.8 if last else 0.8)
		FX.burst_z(10, q.x, q.y, 12, "#7a5a3a", 380, 0.8, 9, {type = "chunk", add = false, grav = 900})
		FX.burst_z(10, q.x, q.y, 14, "#ffb04a", 420, 0.45, 4, {type = "spark"})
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
					impact(p, s, q.x, q.y, 0.7)
					FXS.play("zap", q.x, q.y, {scale = 1.1, speed = 1.6, add = true})
					FX.burst_z(20, q.x, q.y, 10, "#4ee3ff", 380, 0.4, 4, {type = "spark", ang = -PI / 2, spread = 0.5})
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
		s.ti = s.get("ti", 0) + 1
		if s.ti % 3 == 0: impact(p, s, p.x + cos(s.ang) * 190, p.y + sin(s.ang) * 190, 0.6)
	if randf() < dt * 40:
		var a := randf_range(0, TAU)
		FX.add({x = p.x + cos(a) * 220, y = p.y + sin(a) * 150, z = 20, vx = -sin(a) * 300, vy = cos(a) * 200, life = 0.4, size = randf_range(2, 4), color = "#c86bff", type = "spark"})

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
		for i in 5: impact(p, s, s.x + cos(i * TAU / 5) * 150, s.y + sin(i * TAU / 5) * 150, 1.0)
		G.add_hazard(Hazard.new({type = "circle", kind = "puddle", x = s.x, y = s.y, r = 230, delay = 0, dur = 4, tick = 0.5, dmg = Dm * 0.4, slow = 0.6, team = "player", color = "#ffd24a", owner = p, knock = 0}))
		for i in 3: G.add_hazard(Hazard.new({type = "ring", x = s.x, y = s.y, spd = 700, maxR = 460, w = 46, delay = i * 0.14, dmg = Dm * 2, team = "player", color = "#fff2b0", owner = p, knock = 500}))
		FXS.play("explosion", s.x, s.y, {add = false, scale = 2.6, speed = 1.8}); FXS.play("splash", s.x, s.y, {add = false, scale = 2.2, speed = 1.4})
		FX.burst_z(30, s.x, s.y, 40, "#ffd24a", 600, 0.8, 9, {add = false, grav = 900})
		FX.burst_z(30, s.x, s.y, 24, "#fff2b0", 500, 0.5, 4, {type = "spark"})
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
	if best != null: impact(p, s, p.x, p.y, 0.5)
	FX.burst_z(25, p.x, p.y, 16, U.pick(["#ff4a3a", "#ffb0a0", "#ffd24a"]), 480, 0.3, 3, {type = "spark"}); FX.kick(6)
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
	s.ri = s.get("ri", 0.0) - dt
	if s.ri <= 0:
		s.ri = 0.22
		var o2 := randf_range(-w, w) * 0.8
		impact(p, s, s.x + c * d - sn * o2, s.y + sn * d + c * o2, 0.7)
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
		FX.ring_z(20, p.x, p.y, 160, "#ff3a4a", 0.35, 8); FX.burst_z(25, p.x, p.y, 20, "#ffb0b8", 420, 0.4, 4, {type = "spark"}); FX.kick(10); Sfx.play("swing2")
		impact(p, s, p.x, p.y, 1.0)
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
		FX.burst_z(20, p.x, p.y, 30, "#fff8e0", 500, 0.6, 6, {add = false, grav = 600}); FX.kick(9); Sfx.play("splash")
		impact(p, s, p.x, p.y, 0.9)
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
		impact(p, s, p.x, p.y, 0.8)
		var fs := [523, 659, 784]
		for i in 3: Sfx.tone(fs[i] * (1 + s.waves * 0.12), 0.25, "triangle", 0.06, null, i * 0.05)
		s.waves += 1
	if randf() < dt * 14: FX.text(p.x + randf_range(-200, 200), p.y - randf_range(40, 160), U.pick(["♪", "♫", "♬"]), U.pick(["#ff8ae0", "#ffc0f0", "#fff"]), 26)

# ================================================================ elemento dell'arma a distanza
func impact(p, s, x: float, y: float, k: float) -> void:
	if not R.has(s.get("rid", "")): return
	s.rn = s.get("rn", 0) + 1
	R[s.rid].impact.call(p, s, x, y, k)

func finale(p, s) -> void:
	if not R.has(s.get("rid", "")): return
	var c: String = R[s.rid].col
	FX.ring_z(24, p.x, p.y, 180, c, 0.4, 8); FX.burst_z(30, p.x, p.y, 24, c, 460, 0.5, 4, {type = "spark"}); FX.kick(10)
	R[s.rid].finale.call(p, s)

func _rd(p) -> float: return SUPER_BASE * p.rangedMul

func _pp(p, x: float, y: float, a: float, spd: float, o: Dictionary) -> void:
	var d := {x = x, y = y, vx = cos(a) * spd, vy = sin(a) * spd, r = 8, team = "player", owner = p, z = 26, life = 0.8}
	d.merge(o, true)
	G.add_proj(Proj.new(d))

func _phz(p, o: Dictionary) -> void:
	o.team = "player"; o.owner = p
	if not o.has("delay"): o.delay = 0.0
	G.add_hazard(Hazard.new(o))

# i nemici più vicini a (x, y), al massimo n, entro maxd
func _nearest(x: float, y: float, n: int, maxd := 900.0) -> Array:
	var l := []
	for e in G.targets():
		var d := U.hyp(e.x - x, e.y - y)
		if d < maxd: l.append([d, e])
	l.sort_custom(func(a, b): return a[0] < b[0])
	return l.slice(0, n).map(func(q): return q[1])

func _aim_from(x: float, y: float, fallback: float) -> float:
	var n := _nearest(x, y, 1, 700.0)
	return atan2(n[0].y - y, n[0].x - x) if not n.is_empty() else fallback

# ---- fionda: sassi
func r_fionda(p, _s, x: float, y: float, k: float) -> void:
	for i in int(round(2 + 2 * k)):
		_pp(p, x, y, randf_range(0, TAU), 760, {r = 10, dmg = _rd(p) * 1.4, kind = "stone", color = "#ffe27a", pierce = 1, knock = 600, life = 0.55})
	Sfx.play("shoot")

func f_fionda(p, _s) -> void:
	var tg := _nearest(p.x, p.y, 7)
	for i in 14:
		var q := Vector2(p.x, p.y) + Vector2.from_angle(randf_range(0, TAU)) * randf_range(60, 380)
		if i < tg.size(): q = Vector2(tg[i].x, tg[i].y)
		var T := randf_range(0.35, 0.8)
		G.lob(q.x, q.y, q.x, q.y, T, 0, 0, "stone", "#ffe27a", 520)
		_phz(p, {type = "circle", x = q.x, y = q.y, r = 56, delay = T, dmg = _rd(p) * 3.0, color = "#ffe27a", knock = 500})

# ---- sparachiodi: corone di chiodi
func r_chiodi(p, _s, x: float, y: float, k: float) -> void:
	var n := int(round(5 + 4 * k))
	var o := randf_range(0, TAU)
	for i in n: _pp(p, x, y, o + i * TAU / n, 1100, {r = 6, dmg = _rd(p) * 0.7, kind = "nail", color = "#cfe8ff", pierce = 1, life = 0.5})
	Sfx.play("nail")

func f_chiodi(p, _s) -> void:
	for w in 3:
		G.later(w * 0.1, func():
			for i in 18: _pp(p, p.x, p.y, w * 0.12 + i * TAU / 18, 1150, {r = 6, dmg = _rd(p) * 1.0, kind = "nail", color = "#cfe8ff", pierce = 2, life = 0.7})
			Sfx.play("nail"))

# ---- doppietta: rosate
func r_doppietta(p, _s, x: float, y: float, k: float) -> void:
	var a := _aim_from(x, y, p.aim)
	for i in int(round(5 + 4 * k)):
		_pp(p, x, y, a + randf_range(-0.4, 0.4), 800 * randf_range(0.9, 1.1), {r = 6, dmg = _rd(p) * 0.6, kind = "pellet", color = "#ffb36b", life = 0.38, knock = 160})
	FXS.play("muzzle_big", x, y, {ang = a, oy = 26, scale = 0.8, speed = 1.8}); Sfx.play("shotgun")

func f_doppietta(p, _s) -> void:
	for side in [0.0, PI]:
		var a: float = p.aim + side
		for i in 22: _pp(p, p.x, p.y, a + (i / 21.0 - 0.5) * 1.1 + randf_range(-0.03, 0.03), 840 * randf_range(0.9, 1.08), {r = 7, dmg = _rd(p) * 1.0, kind = "pellet", color = "#ffb36b", life = 0.45, knock = 260})
		FXS.play("muzzle_big", p.x + cos(a) * 30, p.y + sin(a) * 30, {ang = a, oy = 30, scale = 1.4, speed = 1.4})
	FX.kick(16); Sfx.play("shotgun")

# ---- cotechini: esplosioni
func r_cotechini(p, _s, x: float, y: float, k: float) -> void:
	_phz(p, {type = "circle", x = x, y = y, r = 60 + 30 * k, delay = 0.05, dmg = _rd(p) * 1.6 * k, color = "#ff9a6a", knock = 420})

func f_cotechini(p, _s) -> void:
	var tg := _nearest(p.x, p.y, 6)
	for i in 6:
		var q := Vector2(p.x, p.y) + Vector2.from_angle(i * TAU / 6) * 220
		if i < tg.size(): q = Vector2(tg[i].x, tg[i].y)
		var T := 0.55 + i * 0.07
		G.lob(p.x, p.y, q.x, q.y, T, 0, 0, "cotechino", "#ff8aa0", 40)
		_phz(p, {type = "circle", x = q.x, y = q.y, r = 100, delay = T, dmg = _rd(p) * 3.5, color = "#ff9a6a", knock = 480})

# ---- balestra: dardi passanti
func r_balestra(p, _s, x: float, y: float, k: float) -> void:
	var a := _aim_from(x, y, randf_range(0, TAU))
	_phz(p, {type = "line", x = x, y = y, ang = a, len = 700, w = 34, dur = 0.1, dmg = _rd(p) * 2.0 * k, color = "#c8ffb0", knock = 220, laser = true})

func f_balestra(p, _s) -> void:
	for i in 8:
		var a: float = p.aim + i * TAU / 8
		_phz(p, {type = "line", x = p.x, y = p.y, ang = a, len = 1500, w = 44, delay = i * 0.03, dur = 0.12, dmg = _rd(p) * 3.0, color = "#c8ffb0", knock = 300, laser = true})

# ---- verderame: pozze e nube velenosa
func r_verderame(p, s, x: float, y: float, k: float) -> void:
	if s.rn > 9: return
	_phz(p, {type = "circle", kind = "gas", x = x, y = y, r = 55 + 25 * k, dur = 2.4, tick = 0.4, dmg = _rd(p) * 0.3, color = "#5affc8", knock = 0, poison = _rd(p) * 0.5})
	FX.burst(x, y, 8, "#5affc8", 160, 0.9, 14, {type = "smoke", add = false})

func f_verderame(p, _s) -> void:
	_phz(p, {type = "circle", kind = "gas", x = p.x, y = p.y, r = 270, dur = 4.0, tick = 0.45, dmg = _rd(p) * 0.6, slow = 0.35, color = "#5affc8", knock = 0, poison = _rd(p) * 1.0})
	FX.burst(p.x, p.y, 30, "#5affc8", 380, 1.4, 22, {type = "smoke", add = false}); Sfx.play("spray")

# ---- lanciaforme: forme che rotolano via
func r_forme(p, _s, x: float, y: float, k: float) -> void:
	var a := atan2(y - p.y, x - p.x) if U.hyp(x - p.x, y - p.y) > 20 else randf_range(0, TAU)
	_pp(p, x, y, a, 560, {r = 18 + 6 * k, dmg = _rd(p) * 1.3, kind = "wheelp", color = "#ffd86a", pierce = 99, noWall = true, life = 1.0, knock = 480})

func f_forme(p, _s) -> void:
	for i in 6: _pp(p, p.x, p.y, p.aim + i * TAU / 6, 600, {r = 32, dmg = _rd(p) * 2.6, kind = "wheelp", color = "#ffd86a", pierce = 99, noWall = true, life = 1.8, knock = 620})
	Sfx.play("shotgun")

# ---- tromba: note che inseguono
func r_tromba(p, _s, x: float, y: float, k: float) -> void:
	for i in int(round(1 + 2 * k)):
		_pp(p, x, y, randf_range(0, TAU), 420, {r = 8, dmg = _rd(p) * 0.9, kind = "note", color = U.pick(["#ff8ae0", "#8ad8ff", "#ffe14a"]), homing = 7, life = 1.6})

func f_tromba(p, _s) -> void:
	for w in 3:
		G.later(w * 0.18, func():
			for i in 10: _pp(p, p.x, p.y, w * 0.3 + i * TAU / 10, 460, {r = 9, dmg = _rd(p) * 1.2, kind = "note", color = ["#ff8ae0", "#8ad8ff", "#ffe14a"][i % 3], homing = 7, life = 2.0})
			var fs := [523, 659, 784]
			Sfx.tone(fs[w] * 1.5, 0.2, "square", 0.05))
