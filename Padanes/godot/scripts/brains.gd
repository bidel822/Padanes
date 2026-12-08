extends Node
# Cervelli dei boss (porting di BRAINS di js/entities.js)
var B := {}

func _ready() -> void:
	B = {
		poliziotto = {attacks = [
			{name = "raffica", dur = func(b): return 2.2 if b.phase > 1 else 1.8, step = pol_raffica},
			{name = "carica", dur = func(b): return (3 if b.phase > 1 else 2) * 1.1, step = func(b, dt, a, t): charge_step(b, dt, a, t, 3 if b.phase > 1 else 2, 0.8, 0.5, 900, 14)},
			{name = "fischietto", dur = func(_b): return 1.4, step = pol_fischietto},
			{name = "manganello", dur = func(_b): return 1.5, step = pol_manganello},
			{name = "spirale", phase = 2, dur = func(_b): return 2.6, step = pol_spirale},
		]},
		umarell = {attacks = [
			{name = "mattoni", dur = func(b): return 2.2 if b.phase > 1 else 1.8, step = uma_mattoni},
			{name = "betoniera", dur = func(b): return 2.4 if b.phase > 1 else 1.6, step = uma_betoniera},
			{name = "commento", dur = func(_b): return 2.0, step = uma_commento},
			{name = "bastone", dur = func(_b): return 1.6, step = uma_bastone},
			{name = "cantiere", dur = func(_b): return 1.2, step = uma_cantiere},
		]},
		giostra = {attacks = [
			{name = "spirale", dur = func(_b): return 3.0, step = gio_spirale},
			{name = "caramelle", dur = func(_b): return 2.0, step = gio_caramelle},
			{name = "rotola", dur = func(b): return (3 if b.phase > 1 else 2) * 1.25, step = gio_rotola},
			{name = "scendono", dur = func(_b): return 1.2, step = gio_scendono},
			{name = "onda", phase = 2, dur = func(_b): return 1.8, step = gio_onda},
		]},
		guardiaforesta = {attacks = [
			{name = "fucile", dur = func(b): return 3.6 if b.phase > 1 else 2.7, step = gua_fucile},
			{name = "trappole", dur = func(_b): return 1.6, step = gua_trappole},
			{name = "nutrie", dur = func(_b): return 1.2, step = gua_nutrie},
			{name = "ascia", dur = func(_b): return 1.8, step = gua_ascia},
			{name = "pigne", phase = 2, dur = func(_b): return 2.2, step = gua_pigne},
		]},
		pescatorone = {attacks = [
			{name = "pescata", dur = func(b): return 2.4 if b.phase > 1 else 2.0, step = pes_pescata},
			{name = "carpa", dur = func(_b): return 2.2, step = pes_carpa},
			{name = "lenza", dur = func(b): return 3.0 if b.phase > 1 else 2.2, step = pes_lenza},
			{name = "esche", dur = func(_b): return 1.2, step = pes_esche},
			{name = "pioggia", phase = 2, dur = func(_b): return 2.4, step = pes_pioggia},
			{name = "mulinello", phase = 2, dur = func(_b): return 2.6, step = pes_mulinello},
		]},
		cassiera = {attacks = [
			{name = "scanner", dur = func(_b): return 2.2, step = cas_scanner},
			{name = "prodotti", dur = func(_b): return 2.0, step = cas_prodotti},
			{name = "carrelli", dur = func(b): return 2.6 if b.phase > 1 else 2.0, step = cas_carrelli},
			{name = "offerta", dur = func(_b): return 2.2, step = cas_offerta},
			{name = "clienti", dur = func(_b): return 1.2, step = cas_clienti},
		]},
		polpo = {attacks = [
			{name = "tentacoli", dur = func(_b): return 1.8, step = pol2_tentacoli},
			{name = "onda", dur = func(_b): return 2.0, step = pol2_onda},
			{name = "inchiostro", dur = func(_b): return 1.6, step = pol2_inchiostro},
			{name = "fischio", dur = func(_b): return 1.3, step = pol2_fischio},
			{name = "spruzzo", dur = func(_b): return 2.8, step = pol2_spruzzo},
		]},
		casaro = {attacks = [
			{name = "forme", dur = func(b): return 2.8 if b.phase > 1 else 2.2, step = csr_forme},
			{name = "spino", dur = func(_b): return 2.0, step = csr_spino},
			{name = "siero", dur = func(_b): return 1.6, step = csr_siero},
			{name = "carica", dur = func(b): return (3 if b.phase > 1 else 2) * 1.2, step = func(b, dt, a, t): charge_step(b, dt, a, t, 3 if b.phase > 1 else 2, 0.75, 0.5, 880, 16)},
			{name = "garzoni", dur = func(_b): return 1.2, step = csr_garzoni},
			{name = "grattugia", phase = 2, dur = func(_b): return 3.8, step = csr_grattugia},
		]},
		liscio = {attacks = [
			{name = "note", dur = func(_b): return 2.8, step = lis_note},
			{name = "mazurka", dur = func(_b): return 2.2, step = lis_mazurka},
			{name = "valzer", dur = func(b): return (4 if b.phase > 1 else 3) * 0.95, step = lis_valzer},
			{name = "faretti", dur = func(_b): return 2.4, step = lis_faretti},
			{name = "coristi", dur = func(_b): return 1.2, step = lis_coristi},
			{name = "discoteca", phase = 2, dur = func(_b): return 4.0, step = lis_discoteca},
			{name = "gran finale", phase = 3, dur = func(_b): return 2.4, step = lis_finale},
		]},
		verro = {attacks = [
			{name = "carica", dur = func(b): return (3 if b.phase > 1 else 2) * 1.2, step = func(b, dt, a, t): charge_step(b, dt, a, t, 3 if b.phase > 1 else 2, 0.7, 0.5, 980, 18)},
			{name = "fango", dur = func(b): return 2.2 if b.phase > 1 else 1.8, step = ver_fango},
			{name = "grugnito", dur = func(_b): return 2.0, step = ver_grugnito},
			{name = "porcellini", dur = func(_b): return 1.3, step = ver_porcellini},
			{name = "panciata", dur = func(b): return 2.7 if b.phase > 2 else 1.4, step = ver_panciata},
			{name = "nube", phase = 2, dur = func(_b): return 2.0, step = ver_nube},
			{name = "furia", phase = 3, dur = func(_b): return 2.6, step = ver_furia},
		]},
		sindaco = {attacks = [
			{name = "timbro", dur = func(b): return 2.6 if b.phase > 2 else 1.6, step = sin_timbro},
			{name = "ordinanza", dur = func(_b): return 3.0, step = sin_ordinanza},
			{name = "fascia", dur = func(_b): return 4.0, step = sin_fascia},
			{name = "consiglio", dur = func(_b): return 1.3, step = sin_consiglio},
			{name = "raffica", dur = func(_b): return 2.0, step = sin_raffica},
			{name = "emergenza", phase = 3, dur = func(_b): return 2.5, step = sin_emergenza},
		]},
	}

func attacks(id: String) -> Array: return B[id].attacks

func init_boss(b) -> void:
	match b.id:
		"poliziotto": b.spd = 100; b.contact = 8
		"umarell": b.spd = 60; b.contact = 10
		"giostra":
			b.spd = 0; b.contact = 9; b.spinSpd = 1.2
			b.kids = [{color = "#3ac0ff", shirt = "#ffd23a", alive = true, hurt = 0.0}, {color = "#ff5fa8", shirt = "#7aff7a", alive = true, hurt = 0.0}, {color = "#ffd23a", shirt = "#ff8a3a", alive = true, hurt = 0.0}]
		"guardiaforesta": b.spd = 100; b.contact = 12
		"pescatorone": b.spd = 95; b.contact = 12
		"cassiera": b.spd = 115; b.contact = 12
		"polpo": b.spd = 80; b.contact = 14; b.noCollide = false
		"casaro": b.spd = 95; b.contact = 13
		"liscio": b.spd = 110; b.contact = 13
		"verro": b.spd = 95; b.contact = 16
		"sindaco": b.spd = 105; b.contact = 14

func move(b, dt: float, t) -> void:
	match b.id:
		"umarell":
			var d := U.dist(b, t)
			b.face = U.ang_to(b, t)
			if d > 260:
				b.x += cos(b.face) * b.spd * dt; b.y += sin(b.face) * b.spd * dt; b.moving = true
		"giostra":
			b.spin += dt * b.spinSpd; b.face = U.ang_to(b, t)
		"guardiaforesta": _strafe_move(b, dt, t, 360, 220, 0.7, 0.6, true)
		"pescatorone": _strafe_move(b, dt, t, 380, 230, 0.6, 0.5, false)
		"cassiera": boss_chase(b, dt, t, 220)
		"polpo":
			var P = G.room.pool
			if P == null:
				boss_chase(b, dt, t)
				return
			var tx := clampf(t.x, P.x + 60, P.x + P.w - 60)
			var ty := clampf(t.y, P.y + 50, P.y + P.h - 50)
			if U.hyp(tx - b.x, ty - b.y) > 10:
				var a := atan2(ty - b.y, tx - b.x)
				b.x += cos(a) * b.spd * dt; b.y += sin(a) * b.spd * dt
			b.face = U.ang_to(b, t)
		"casaro": boss_chase(b, dt, t, 190)
		"liscio":
			var d2 := U.dist(b, t)
			var a2 := U.ang_to(b, t)
			b.face = a2
			var s := 1.0 if d2 > 320 else (-1.0 if d2 < 200 else 0.0)
			b.x += (cos(a2) * s + cos(a2 + 1.57) * 0.7) * b.spd * dt
			b.y += (sin(a2) * s + sin(a2 + 1.57) * 0.7) * b.spd * dt
			b.moving = true
		"verro": boss_chase(b, dt, t, 130)
		"sindaco": boss_chase(b, dt, t, 200)
		_: boss_chase(b, dt, t)

func _strafe_move(b, dt: float, t, far: float, near: float, freq: float, side_k: float, mv: bool) -> void:
	var d := U.dist(b, t)
	var a := U.ang_to(b, t)
	b.face = a
	var s := 1.0 if d > far else (-1.0 if d < near else 0.0)
	var side := 1.0 if sin(G.time * freq) > 0 else -1.0
	b.x += (cos(a) * s + cos(a + 1.57) * side * side_k) * b.spd * dt
	b.y += (sin(a) * s + sin(a + 1.57) * side * side_k) * b.spd * dt
	if mv: b.moving = true

# ---------- utilità ----------
func boss_chase(b, dt: float, t, keep := 140.0) -> void:
	var d := U.dist(b, t)
	b.face = U.ang_to(b, t)
	if d > keep:
		b.x += cos(b.face) * b.spd * dt; b.y += sin(b.face) * b.spd * dt; b.moving = true

# indici degli eventi che scattano in questo fotogramma (equivale a every() del JS)
func due(a: Dictionary, start: float, interval: float, count: int, key := "k") -> Array:
	var out := []
	var k: int = a.get(key, 0)
	while k < count and a.t >= start + k * interval:
		out.append(k)
		k += 1
	a[key] = k
	return out

func summon(b, types: Array, n: int) -> void:
	for i in n:
		var a := randf_range(0, TAU)
		var d := randf_range(120, 260)
		var R = G.room
		G.spawn_enemy(U.pick(types), clampf(b.x + cos(a) * d, R.x0 + 60, R.x1 - 60), clampf(b.y + sin(a) * d, R.y0 + 60, R.y1 - 60))

func radial(x: float, y: float, n: int, spd: float, dmg: float, off: float, opt: Dictionary) -> void:
	for i in n: G.enemy_shot(x, y, off + i * TAU / n, spd, dmg, opt.duplicate())

func spread(x: float, y: float, base: float, n: int, sp: float, spd: float, dmg: float, opt: Dictionary) -> void:
	for i in n: G.enemy_shot(x, y, base + ((float(i) / (n - 1) - 0.5) * sp if n > 1 else 0.0), spd, dmg, opt.duplicate())

func hz(o: Dictionary) -> Hazard: return G.add_hazard(Hazard.new(o))

func alive_pick(t):
	var l = G.players.filter(func(q): return q.alive)
	return U.pick(l) if l.size() > 0 else t

func charge_step(b, dt: float, a: Dictionary, t, n: int, wind: float, run: float, spd: float, dmg: float) -> void:
	var cyc := wind + run
	var i := int(floor(a.t / cyc))
	var pt: float = a.t - i * cyc
	if i >= n: return
	if a.get("ci", -1) != i:
		a.ci = i
		a.ang = U.ang_to(b, t)
		a.hit = {}
		hz({type = "line", x = b.x, y = b.y, ang = a.ang, len = spd * run, w = b.r * 2, delay = wind, dmg = 0, tele = true})
		Sfx.play("tele")
	if pt < wind:
		b.windup = true; b.face = a.ang; b.squash = 0.1
	else:
		b._hitWall = false
		b.x += cos(a.ang) * spd * dt; b.y += sin(a.ang) * spd * dt; b.moving = true; b.walk += dt * 12
		if randf() < 0.6: FX.add({x = b.x, y = b.y, vx = randf_range(-40, 40), vy = randf_range(-40, 0), life = 0.5, size = 12.0, type = "smoke", color = "#aa9a88", add = false})
		for p in G.players:
			if p.alive and not a.hit.has(p) and U.dist(b, p) < b.r + p.r + 6:
				a.hit[p] = true
				p.hurt(dmg, b)

# rullo (betoniera, carrelli, forme) da un lato della stanza con linea telegrafata
func _side_roller(left: bool, y: float, w: float, spd: float, dmg: float, kind: String, color: String, r: float, life := 3.0) -> void:
	var R = G.room
	var x0: float = R.x0 + 30 if left else R.x1 - 30
	var ang := 0.0 if left else PI
	var o := {type = "line", x = x0, y = y, ang = ang, len = R.x1 - R.x0, w = w, delay = 0.8, dmg = 0, tele = true}
	if kind == "wheelp": o.color = color
	hz(o)
	G.later(0.8, func(): G.add_proj(Proj.new({x = x0, y = y, vx = cos(ang) * spd, vy = 0.0, r = r, dmg = dmg, team = "enemy", life = life, kind = kind, color = color, noWall = true, pierce = 99})))

# linea mirata che insegue il bersaglio e poi spara (fucile, lenza)
func _aimed_line(b, a: Dictionary, t, n: int, cyc: float, wind: float, track: float, len: float, w: float, oy: float, col: String, on_fire: Callable) -> void:
	var i := int(floor(a.t / cyc))
	if i < n and a.get("ci", -1) != i:
		a.ci = i
		a.ang = atan2(t.y - (b.y - oy), t.x - b.x)
		a.h = hz({type = "line", x = b.x, y = b.y - oy, ang = a.ang, len = len, w = w, delay = wind, dmg = 0, tele = true, color = col})
		a.fired = false
	if a.get("h") != null and a.t - a.ci * cyc < track:
		a.ang = lerpf(a.ang, a.ang + angle_difference(a.ang, atan2(t.y - (b.y - oy), t.x - b.x)), 0.08)
		a.h.ang = a.ang; a.h.x = b.x; a.h.y = b.y - oy
	b.face = a.get("ang", b.face)
	if i < n and not a.get("fired", true) and a.t - a.ci * cyc >= wind:
		a.fired = true
		on_fire.call()

# raggi rotanti (grattugia, discoteca, fascia)
func _beams(b, a: Dictionary, n: int, w: float, dmg: float, cols: Array, rot: float, dur: float, line: String) -> void:
	if not a.has("beams"):
		a.beams = []
		for i in n: a.beams.append(hz({type = "line", x = b.x, y = b.y - 30, ang = i * TAU / n, len = 1500 if n != 2 or dur != 2.8 else 1400, w = w, delay = 1.0, dur = dur, tick = 0.5, dmg = dmg, color = cols[i % cols.size()], rot = rot, laser = true}))
		b.say(line)
		Sfx.play("laser")
	b.windup = true
	for h in a.beams:
		h.x = b.x; h.y = b.y - 30

# salto con schianto (panciata, timbro)
func _jump_slam(b, a: Dictionary, t, n: int, cyc: float, wind: float, air: float, r: float, dmg: float, col: String, h: float, ring_col: String, ring_spd: float, ring_max: float, kick: float, margin: float, kind := "", line := "") -> void:
	var i := int(floor(a.t / cyc))
	var pt: float = a.t - i * cyc
	if i >= n: return
	if a.get("ci", -1) != i:
		a.ci = i; a.sx = b.x; a.sy = b.y
		var R = G.room
		a.tx = clampf(t.x, R.x0 + margin, R.x1 - margin); a.ty = clampf(t.y, R.y0 + margin, R.y1 - margin)
		var o := {type = "circle", x = a.tx, y = a.ty, r = r, delay = wind + air, dmg = dmg, color = col}
		if kind != "": o.kind = kind
		hz(o)
		if line != "": b.say(line)
	if pt < wind: b.windup = true
	elif pt < wind + air:
		var p := (pt - wind) / air
		b.x = lerpf(a.sx, a.tx, p); b.y = lerpf(a.sy, a.ty, p); b.z = sin(p * PI) * h; b.noCollide = true
	elif not a.get("l%d" % i, false):
		a["l%d" % i] = true
		b.z = 0; b.noCollide = false
		hz({type = "ring", x = b.x, y = b.y, spd = ring_spd, maxR = ring_max, w = 30, dmg = 12, color = ring_col})
		if kick > 0: FX.kick(kick)

# ---------- poliziotto ----------
func pol_raffica(b, _dt, a, t) -> void:
	b.face = U.ang_to(b, t)
	for _k in due(a, 0.5, 0.4 if b.phase > 1 else 0.45, 4 if b.phase > 1 else 3):
		spread(b.x, b.y, U.ang_to(b, t), 5 if b.phase > 1 else 3, 0.6, 360, 9, {z = 50, kind = "bullet", color = "#5ab0ff"})
		Sfx.play("shoot")
	if a.t < 0.4: b.windup = true
func pol_fischietto(b, _dt, a, _t) -> void:
	b.windup = a.t < 0.5
	for _k in due(a, 0.5, 1, 1):
		Sfx.play("whistle"); b.say("FIIIIII!")
		summon(b, ["cane"], 3 if G.players.size() > 1 else 2)
		radial(b.x, b.y, 12, 260, 8, randf(), {z = 40, kind = "bullet", color = "#ff4a4a"})
func pol_manganello(b, dt, a, t) -> void:
	if a.t < 0.55: boss_chase(b, dt, t, 110)
	for _k in due(a, 0.55, 1, 1): hz({type = "circle", x = b.x + cos(b.face) * 40, y = b.y + sin(b.face) * 40, r = 115, delay = 0.65, dmg = 16, color = "#5ab0ff"})
	if a.t > 0.55 and a.t < 1: b.windup = true
	if b.phase > 1:
		for _k in due(a, 1.05, 1, 1, "k2"): hz({type = "ring", x = b.x, y = b.y, spd = 420, maxR = 520, w = 30, dmg = 12, color = "#5ab0ff"})
func pol_spirale(b, _dt, a, _t) -> void:
	b.windup = true
	for k in due(a, 0.2, 0.09, 26):
		for s in [0.0, PI]: G.enemy_shot(b.x, b.y, k * 0.33 + s, 330, 9, {z = 40, kind = "bullet", color = "#ff4a4a" if k % 2 else "#5ab0ff"})

# ---------- umarell ----------
func uma_mattoni(b, _dt, a, t) -> void:
	b.windup = a.t < 0.3
	for k in due(a, 0.3, 0.16, 9 if b.phase > 1 else 6):
		var tg = alive_pick(t)
		G.lob(b.x, b.y, tg.x + (randf_range(-140, 140) if k else 0.0), tg.y + (randf_range(-120, 120) if k else 0.0), 0.95, 48, 12, "brick", "#d0603a", 60)
func uma_betoniera(b, _dt, a, t) -> void:
	for _k in due(a, 0.2, 0.8, 2 if b.phase > 1 else 1):
		var R = G.room
		_side_roller(randf() < 0.5, clampf(t.y, R.y0 + 60, R.y1 - 60), 86, 520, 22, "mixer", "#d0d0c0", 40, 4)
		b.say("Mettici più cemento!")
func uma_commento(b, _dt, a, _t) -> void:
	b.windup = a.t < 0.4
	for k in due(a, 0.4, 0.45, 4 if b.phase > 1 else 3):
		radial(b.x, b.y, 15 if b.phase > 1 else 11, 220, 8, k * 0.2, {z = 60, kind = "word", color = "#fff4d0"})
		Sfx.play("eshoot")
	if a.t < 0.1 and b.speech == null: b.say(U.pick(D.BOSS_LINES.umarell))
func uma_bastone(b, _dt, a, _t) -> void:
	b.windup = a.t < 0.6
	for _k in due(a, 0.6, 0.45, 2 if b.phase > 1 else 1):
		hz({type = "ring", x = b.x, y = b.y, spd = 380, maxR = 600, w = 34, dmg = 14, color = "#ffb347"})
		FX.kick(8); Sfx.play("boom")
func uma_cantiere(b, _dt, a, _t) -> void:
	for _k in due(a, 0.4, 1, 1):
		b.say("Ehi voi, al lavoro!")
		summon(b, ["muratore"], 1)
		summon(b, ["piccione"], 5 if b.phase > 1 else 3)

# ---------- giostra ----------
func kid_pos(b, i: int) -> Vector2:
	var a: float = b.spin + i * TAU / 3
	return Vector2(b.x + cos(a) * b.r * 0.68, b.y + sin(a) * b.r * 0.68 * 0.62 - 40)
func gio_spirale(b, dt, a, _t) -> void:
	b.spin += dt * 1.5
	for _k in due(a, 0.3, 0.12, 22):
		for i in 3:
			var p := kid_pos(b, i)
			G.enemy_shot(p.x, p.y, b.spin + i * TAU / 3 + PI / 2, 250, 9, {kind = "candy", color = ["#ff5fa8", "#7aff7a", "#ffd23a"][i]})
func gio_caramelle(b, dt, a, t) -> void:
	b.spin += dt
	for _k in due(a, 0.3, 0.5, 3):
		for i in 3:
			var p := kid_pos(b, i)
			spread(p.x, p.y, atan2(t.y - p.y, t.x - p.x), 3, 0.35, 360, 10, {kind = "candy", color = "#ff5fa8"})
		Sfx.play("eshoot")
func gio_rotola(b, dt, a, t) -> void:
	b.spin += dt * 8
	charge_step(b, dt, a, t, 3 if b.phase > 1 else 2, 0.85, 0.55, 720, 14)
func gio_scendono(b, _dt, a, _t) -> void:
	for _k in due(a, 0.3, 1, 1):
		b.say("Venite a giocare!")
		summon(b, ["bimbo"], 3)
		summon(b, ["palloncino"], 3 if b.phase > 1 else 2)
func gio_onda(b, dt, a, _t) -> void:
	b.spin += dt * 5
	for _k in due(a, 0.4, 0.5, 3): hz({type = "ring", x = b.x, y = b.y, spd = 360, maxR = 700, w = 30, dmg = 13, color = "#ff5fa8"})

# ---------- guardiaforesta ----------
func gua_fucile(b, _dt, a, t) -> void:
	b.windup = true
	_aimed_line(b, a, t, 4 if b.phase > 1 else 3, 0.9, 0.7, 0.45, 1500, 18, 50, "#ff2a2a", func():
		G.enemy_shot(b.x + cos(a.ang) * 50, b.y + sin(a.ang) * 50, a.ang, 1500, 20, {z = 50, kind = "bullet", color = "#ffe14a", r = 8})
		Sfx.play("shotgun")
		FX.kick(6)
	)
func gua_trappole(_b, _dt, a, _t) -> void:
	for _k in due(a, 0.3, 0.12, 8):
		var p = alive_pick(null)
		if p != null: hz({type = "circle", x = p.x + randf_range(-160, 160), y = p.y + randf_range(-120, 120), r = 55, delay = 1.0, dmg = 15, color = "#c8a04a", kind = "trap"})
func gua_nutrie(b, _dt, a, _t) -> void:
	for _k in due(a, 0.3, 1, 1):
		b.say("Andate, piccole!")
		summon(b, ["nutria"], 3)
		if b.phase > 1: summon(b, ["zanzara"], 2)
func gua_ascia(b, _dt, a, t) -> void:
	b.windup = a.t < 0.4
	for k in due(a, 0.4, 0.5, 2 if b.phase > 1 else 1):
		var an := U.ang_to(b, t) + (0.5 if k else 0.0)
		G.add_proj(Proj.new({x = b.x, y = b.y, z = 40, vx = cos(an) * 700, vy = sin(an) * 700, r = 18, dmg = 16, team = "enemy", life = 3, kind = "axe", color = "#ccd", boomerang = b, pierce = 99, noWall = true}))
func gua_pigne(_b, _dt, a, _t) -> void:
	var R = G.room
	for _k in due(a, 0.2, 0.08, 22): hz({type = "circle", x = randf_range(R.x0 + 60, R.x1 - 60), y = randf_range(R.y0 + 60, R.y1 - 60), r = 50, delay = 0.9, dmg = 12, color = "#a07a3a", kind = "cone"})

# ---------- pescatorone ----------
func pes_pescata(b, _dt, a, t) -> void:
	b.face = U.ang_to(b, t)
	b.windup = a.t < 0.35
	for _k in due(a, 0.35, 0.45, 4 if b.phase > 1 else 3):
		spread(b.x, b.y, U.ang_to(b, t), 7 if b.phase > 1 else 5, 0.9, 400, 11, {z = 60, kind = "fish", color = U.pick(D.FISH_COLS), r = 12})
		Sfx.play("eshoot")
func pes_carpa(b, _dt, a, t) -> void:
	b.windup = a.t < 0.3
	for k in due(a, 0.3, 0.4, 5 if b.phase > 1 else 3):
		var p = alive_pick(t)
		var tx: float = p.x + (randf_range(-150, 150) if k else 0.0)
		var ty: float = p.y + (randf_range(-110, 110) if k else 0.0)
		G.lob(b.x, b.y, tx, ty, 0.95, 75, 17, "carp", "#e8a040", 90)
		G.later(0.95, func():
			radial(tx, ty, 6, 260, 8, randf(), {z = 20, kind = "fish", color = U.pick(D.FISH_COLS), r = 10})
			FXS.play("splash", tx, ty, {add = false, scale = 1.1, speed = 1.6})
			Sfx.play("splash")
		)
		Sfx.play("swing")
func pes_lenza(b, _dt, a, t) -> void:
	_aimed_line(b, a, t, 3 if b.phase > 1 else 2, 1.0, 0.7, 0.4, 820, 34, 40, "#c8e8ff", func():
		hz({type = "line", kind = "lenza", x = b.x, y = b.y - 40, ang = a.ang, len = 820, w = 34, delay = 0, dur = 0.15, dmg = 15, color = "#e8f4ff", pull = b})
		G.add_proj(Proj.new({x = b.x, y = b.y, vx = cos(a.ang) * 1800, vy = sin(a.ang) * 1800, r = 10, dmg = 0, team = "enemy", life = 0.45, kind = "hook", color = "#c8d8e8", z = 22, pierce = 99}))
		Sfx.play("swing2")
		FX.kick(4)
	)
	b.windup = not a.get("fired", false)
func pes_esche(b, _dt, a, _t) -> void:
	for _k in due(a, 0.3, 1, 1):
		b.say("Ragazzi, qui abboccano!")
		summon(b, ["pescatore"], 3 if b.phase > 1 else 2)
		summon(b, ["nutria"], 2)
func pes_pioggia(b, _dt, a, _t) -> void:
	if a.t < 0.05: b.say("Piovono pesci!")
	var R = G.room
	for _k in due(a, 0.2, 0.09, 22):
		var p = alive_pick(null)
		var x: float = p.x + randf_range(-120, 120) if p != null and randf() < 0.5 else randf_range(R.x0 + 60, R.x1 - 60)
		var y: float = p.y + randf_range(-90, 90) if p != null and randf() < 0.5 else randf_range(R.y0 + 60, R.y1 - 60)
		hz({type = "circle", kind = "fishrain", x = x, y = y, r = 48, delay = 0.95, dmg = 12, color = "#7ab8e8"})
func pes_mulinello(b, _dt, a, _t) -> void:
	b.windup = true
	for k in due(a, 0.2, 0.1, 22):
		for s in 3: G.enemy_shot(b.x, b.y, k * 0.38 + s * TAU / 3, 300, 9, {z = 50, kind = "fish", color = U.pick(D.FISH_COLS), r = 10})

# ---------- cassiera ----------
func cas_scanner(b, _dt, a, _t) -> void:
	b.windup = true
	for k in due(a, 0.1, 0.7, 2):
		for i in 4: hz({type = "line", x = b.x, y = b.y - 20, ang = i * PI / 2 + (PI / 4 if k else 0.0) + (0.2 if b.phase > 1 else 0.0), len = 1400, w = 40, delay = 0.85, dmg = 17, color = "#ff2a2a", laser = true})
		Sfx.play("laser")
	if a.t < 0.1: b.say("Bip! Bip! Bip!")
func cas_prodotti(b, _dt, a, t) -> void:
	b.face = U.ang_to(b, t)
	for _k in due(a, 0.3, 0.45, 4):
		spread(b.x, b.y, U.ang_to(b, t), 9 if b.phase > 1 else 7, 1.0, 380, 10, {z = 50, kind = U.pick(["can", "bottle", "tomato"]), color = "#ff4040"})
		Sfx.play("eshoot")
func cas_carrelli(b, _dt, a, t) -> void:
	for _k in due(a, 0.2, 0.5, 4 if b.phase > 1 else 3):
		var R = G.room
		var p = alive_pick(t)
		_side_roller(randf() < 0.5, clampf(p.y + randf_range(-60, 60), R.y0 + 50, R.y1 - 50), 60, 800, 16, "cartp", "#ccc", 26)
func cas_offerta(b, _dt, a, _t) -> void:
	b.windup = a.t < 0.5
	if a.t < 0.05: b.say("OFFERTA SPECIALE!")
	for k in due(a, 0.5, 0.4, 4):
		radial(b.x, b.y, 20, 260, 9, k * 0.16, {z = 40, kind = "coupon", color = "#ffe14a"})
		Sfx.play("coin")
func cas_clienti(b, _dt, a, _t) -> void:
	for _k in due(a, 0.3, 1, 1):
		b.say("Prossimo cliente!")
		summon(b, ["carrello"], 2)
		summon(b, ["commesso"], 1)

# ---------- polpo ----------
func pol2_tentacoli(b, _dt, a, t) -> void:
	for k in due(a, 0.2, 0.22, 6 if b.phase > 1 else 4):
		var p = alive_pick(t)
		var an := U.ang_to(b, p) + (randf_range(-0.5, 0.5) if k else 0.0)
		hz({type = "line", x = b.x, y = b.y, ang = an, len = 680, w = 56, delay = 0.85, dmg = 18, color = "#e0503a", kind = "tentacle"})
func pol2_onda(b, _dt, a, _t) -> void:
	if a.t < 0.05: Sfx.play("splash")
	for _k in due(a, 0.3, 0.5, 4 if b.phase > 1 else 3):
		hz({type = "ring", x = b.x, y = b.y, spd = 340, maxR = 900, w = 36, dmg = 13, color = "#3ad0ff"})
		Sfx.play("splash")
func pol2_inchiostro(b, _dt, a, t) -> void:
	for k in due(a, 0.2, 0.2, 7 if b.phase > 1 else 5):
		var p = alive_pick(t)
		var tx: float = p.x + (randf_range(-200, 200) if k else 0.0)
		var ty: float = p.y + (randf_range(-160, 160) if k else 0.0)
		G.lob(b.x, b.y, tx, ty, 0.9, 0, 0, "ink", "#222", 60)
		G.later(0.9, func(): hz({type = "circle", x = tx, y = ty, r = 70, delay = 0, dur = 4.5, tick = 0.6, dmg = 7, color = "#2a1a3a", kind = "ink"}))
func pol2_fischio(b, _dt, a, _t) -> void:
	for _k in due(a, 0.3, 1, 1):
		Sfx.play("whistle")
		b.say("FIIIIII! Fuori dall'acqua!")
		summon(b, ["nuotatore"], 2)
		summon(b, ["papera"], 3 if b.phase > 1 else 2)
func pol2_spruzzo(b, _dt, a, _t) -> void:
	var n := 3 if b.phase > 1 else 2
	for k in due(a, 0.2, 0.08, 32):
		for s in n: G.enemy_shot(b.x, b.y, k * 0.27 + s * TAU / n, 300, 9, {z = 30, kind = "drop", color = "#7ae8ff"})

# ---------- casaro ----------
func csr_forme(b, _dt, a, t) -> void:
	if a.t < 0.05: b.say("Attenti alle forme!")
	for k in due(a, 0.2, 0.55, 4 if b.phase > 1 else 3):
		var R = G.room
		var p = alive_pick(t)
		if k % 2 == 0:
			_side_roller(randf() < 0.5, clampf(p.y + randf_range(-50, 50), R.y0 + 50, R.y1 - 50), 66, 760, 17, "wheelp", "#ffd86a", 32)
		else:
			var top := randf() < 0.5
			var x := clampf(p.x + randf_range(-50, 50), R.x0 + 50, R.x1 - 50)
			var y0: float = R.y0 + 30 if top else R.y1 - 30
			var ang := PI / 2 if top else -PI / 2
			hz({type = "line", x = x, y = y0, ang = ang, len = R.y1 - R.y0, w = 66, delay = 0.8, dmg = 0, tele = true, color = "#ffd86a"})
			G.later(0.8, func(): G.add_proj(Proj.new({x = x, y = y0, vx = 0.0, vy = sin(ang) * 700, r = 32, dmg = 17, team = "enemy", life = 3, kind = "wheelp", color = "#ffd86a", noWall = true, pierce = 99})))
func csr_spino(b, _dt, a, _t) -> void:
	b.windup = a.t < 0.5
	if a.t < 0.05: b.say("Spino, spino, spino!")
	for k in due(a, 0.5, 0.4, 4 if b.phase > 1 else 3):
		radial(b.x, b.y, 16 if b.phase > 1 else 12, 270, 9, k * 0.2, {z = 50, kind = "curd", color = "#fff8e0"})
		hz({type = "ring", x = b.x, y = b.y, spd = 380, maxR = 520, w = 28, dmg = 11, color = "#ffe9a0"})
		Sfx.play("eshoot")
func csr_siero(b, _dt, a, t) -> void:
	for k in due(a, 0.2, 0.18, 8 if b.phase > 1 else 5):
		var p = alive_pick(t)
		var tx: float = p.x + (randf_range(-200, 200) if k else 0.0)
		var ty: float = p.y + (randf_range(-150, 150) if k else 0.0)
		G.lob(b.x, b.y, tx, ty, 0.85, 0, 0, "curd", "#fff8e0", 60)
		G.later(0.85, func(): hz({type = "circle", kind = "puddle", x = tx, y = ty, r = 68, delay = 0, dur = 4, tick = 0.6, dmg = 7, color = "#e8e0a0"}))
func csr_garzoni(b, _dt, a, _t) -> void:
	for _k in due(a, 0.3, 1, 1):
		b.say("Garzoni, al lavoro!")
		summon(b, ["garzone"], 2)
		summon(b, ["moscone"], 5 if b.phase > 1 else 3)
func csr_grattugia(b, _dt, a, _t) -> void:
	_beams(b, a, 2, 34, 13, ["#ffe14a"], 0.8, 2.8, "Grattugiato fresco!")

# ---------- liscio ----------
func lis_note(b, _dt, a, _t) -> void:
	b.windup = true
	if a.t < 0.05: b.say("Maestro, musica!")
	var arms := 5 if b.phase > 2 else (4 if b.phase > 1 else 3)
	for k in due(a, 0.2, 0.1, 26):
		for s in arms: G.enemy_shot(b.x, b.y, k * 0.25 + s * TAU / arms, 270, 10, {z = 50, kind = "note", color = ["#ff8ae0", "#8ad8ff", "#ffe14a"][s % 3]})
func lis_mazurka(b, _dt, a, _t) -> void:
	b.windup = a.t < 0.4
	if a.t < 0.05: b.say("E una mazurka!")
	for _k in due(a, 0.4, 0.42, 4 if b.phase > 1 else 3):
		hz({type = "ring", x = b.x, y = b.y, spd = 400, maxR = 700, w = 30, dmg = 12, color = "#ff6ad0"})
		Sfx.play("boom")
func lis_valzer(b, dt, a, t) -> void:
	b.spin += dt * 12
	charge_step(b, dt, a, t, 4 if b.phase > 1 else 3, 0.55, 0.4, 950, 15)
func lis_faretti(b, _dt, a, _t) -> void:
	if a.t < 0.05: b.say("Luci sulla pista!")
	for _k in due(a, 0.2, 0.3, 7 if b.phase > 1 else 5):
		for p in G.players:
			if p.alive: hz({type = "circle", x = p.x + p.vx * 0.3, y = p.y + p.vy * 0.3, r = 70, delay = 0.75, dmg = 14, color = U.pick(["#ff6ad0", "#8ad8ff", "#ffe14a"])})
func lis_coristi(b, _dt, a, _t) -> void:
	for _k in due(a, 0.3, 1, 1):
		b.say("Tutti in pista!")
		summon(b, ["ballerini"], 2)
		summon(b, ["fisarmonica"], 1)
func lis_discoteca(b, _dt, a, _t) -> void:
	_beams(b, a, 4 if b.phase > 2 else 3, 32, 13, ["#ff6ad0", "#8ad8ff", "#ffe14a", "#7aff7a"], -0.95 if b.phase > 2 else -0.7, 3.0, "Che serata, gente!")
func lis_finale(b, _dt, a, _t) -> void:
	b.windup = true
	if a.t < 0.05: b.say("GRAN FINALE!")
	for k in due(a, 0.3, 0.35, 6): radial(b.x, b.y, 22, 240 + k * 15, 10, k * 0.14, {z = 50, kind = "note", color = "#ff8ae0" if k % 2 else "#8ad8ff"})

# ---------- verro ----------
func ver_fango(b, _dt, a, t) -> void:
	b.windup = a.t < 0.3
	for k in due(a, 0.3, 0.16, 9 if b.phase > 1 else 6):
		var p = alive_pick(t)
		var tx: float = p.x + (randf_range(-220, 220) if k else 0.0)
		var ty: float = p.y + (randf_range(-160, 160) if k else 0.0)
		G.lob(b.x, b.y, tx, ty, 0.9, 0, 0, "mud", "#6a4a2a", 60)
		G.later(0.9, func(): hz({type = "circle", kind = "puddle", x = tx, y = ty, r = 70, delay = 0, dur = 4.0, tick = 0.6, dmg = 7, color = "#7a5a2a"}))
func ver_grugnito(b, _dt, a, _t) -> void:
	b.windup = a.t < 0.6
	if a.t < 0.05: b.say("GRUUUUNF!")
	for k in due(a, 0.6, 0.45, 3 if b.phase > 2 else 2):
		hz({type = "ring", x = b.x, y = b.y, spd = 400, maxR = 750, w = 34, dmg = 13, color = "#9fff6a"})
		radial(b.x, b.y, 18 if b.phase > 1 else 12, 250, 9, k * 0.18, {z = 50, kind = "spore", color = "#9fff6a"})
		FX.kick(10)
		Sfx.play("boom")
func ver_porcellini(b, _dt, a, _t) -> void:
	for _k in due(a, 0.3, 1, 1):
		b.say("Venite, piccoli miei!")
		summon(b, ["porcellino"], 4 if b.phase > 1 else 3)
func ver_panciata(b, _dt, a, t) -> void:
	_jump_slam(b, a, t, 2 if b.phase > 2 else 1, 1.3, 0.25, 0.7, 160, 24, "#ff8aa0", 190, "#c8ff5a", 430, 600, 16, 70)
func ver_nube(b, _dt, a, _t) -> void:
	if a.t < 0.05: b.say("Respirate a pieni polmoni!")
	var R = G.room
	for _k in due(a, 0.2, 0.12, 12 if b.phase > 2 else 9):
		hz({type = "circle", kind = "puddle", x = randf_range(R.x0 + 80, R.x1 - 80), y = randf_range(R.y0 + 80, R.y1 - 80), r = 85, delay = 1.0, dur = 3.0, tick = 0.5, dmg = 8, color = "#7aff4a"})
func ver_furia(b, _dt, a, _t) -> void:
	b.windup = true
	if a.t < 0.05: b.say("OINK OINK OIIIINK!")
	for k in due(a, 0.2, 0.07, 34):
		for s in 4: G.enemy_shot(b.x, b.y, k * 0.21 + s * TAU / 4, 300, 9, {z = 50, kind = "spore", color = "#9fff6a" if k % 2 else "#ff8aa0"})

# ---------- sindaco ----------
func sin_timbro(b, _dt, a, t) -> void:
	_jump_slam(b, a, t, 2 if b.phase > 2 else 1, 1.3, 0.2, 0.7, 150, 22, "#ff3a3a", 160, "#ffd54a", 420, 650, 0, 60, "stamp", "TIMBRATO!")
func sin_ordinanza(b, _dt, a, _t) -> void:
	b.windup = true
	if a.t < 0.05: b.say("Ordinanza sindacale!")
	var arms := 5 if b.phase > 2 else (4 if b.phase > 1 else 3)
	for k in due(a, 0.2, 0.09, 30):
		for s in arms:
			G.enemy_shot(b.x, b.y, k * 0.22 + s * TAU / arms, 280, 10, {z = 50, kind = "paper", color = "#f4efe0"})
			if b.phase > 2: G.enemy_shot(b.x, b.y, -k * 0.22 + s * TAU / arms, 220, 10, {z = 50, kind = "paper", color = "#ffd0d0"})
func sin_fascia(b, _dt, a, _t) -> void:
	_beams(b, a, 3 if b.phase > 1 else 2, 36, 15, ["#1a9a4a", "#f4f4f4", "#d81a2a"], 0.95 if b.phase > 2 else 0.7, 3.0, "Per il bene del paese!")
func sin_consiglio(b, _dt, a, _t) -> void:
	for _k in due(a, 0.3, 1, 1):
		b.say("Convoco la giunta!")
		summon(b, ["impiegato"], 2)
		summon(b, ["vigile", "scartoffia"] if b.phase > 1 else ["scartoffia"], 3 if b.phase > 1 else 4)
func sin_raffica(b, _dt, a, t) -> void:
	b.face = U.ang_to(b, t)
	for _k in due(a, 0.3, 0.16, 10):
		spread(b.x, b.y, U.ang_to(b, t), 3, 0.5, 520, 11, {z = 50, kind = "stamp", color = "#ff3a3a"})
		Sfx.play("eshoot")
func sin_emergenza(b, _dt, a, _t) -> void:
	b.windup = true
	if a.t < 0.05: b.say("STATO DI EMERGENZA!")
	for k in due(a, 0.3, 0.4, 6): radial(b.x, b.y, 24, 230 + k * 15, 10, k * 0.13, {z = 50, kind = "stamp", color = "#ff6a3a"})
