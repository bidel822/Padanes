class_name Player
extends Ent
# Giocatore (porting di class Player di js/entities.js)
const STYLES := [
	{color = "#c8502a", scarf = "#ffd23a", lens = "#7fffd8", lensHex = "#7fffd8", name = "Giocatore 1"},
	{color = "#2a7a9a", scarf = "#ff5fa8", lens = "#ffb84a", lensHex = "#ffb84a", name = "Giocatore 2"},
]
var dev := "kb"
var color := ""; var scarf := ""; var lens := ""; var lensHex := ""; var pname := ""
var aim := -PI / 2; var weaponAng := 0.0
var meleeIdx := 0; var rangedIdx := 0
var boons := {}
var speed := 250.0; var meleeMul := 1.0; var rangedMul := 1.0; var defense := 0.0; var atkSpd := 1.0; var crit := 0.05
var dashMax := 1; var ammoMax := 6; var reloadMul := 1.0; var multishot := 0; var pierce := 0
var lifesteal := 0.0; var dashBomb := 0.0; var burn := 0.0; var chain := 0.0; var regen := 0.0; var thorns := 0.0
var execute := 0.0; var firstStrike := 0.0; var dashStrike := 0.0; var lastStand := 0.0; var poisonCloud := 0.0; var freeze := 0.0
var shieldInt := 0.0; var curdBurst := 0.0; var whey := 0.0; var aged := 0.0; var tempo := 0.0; var confetti := 0.0; var brindisi := 0.0
var orbitN := 0; var orbitDmg := 0.0
var dashCharges := 1; var ammo := 6
var dashT := 0.0; var dashRe := 0.0; var inv := 0.0; var atkCd := 0.0; var rangedCd := 0.0; var combo := 0; var comboT := 0.0
var swing = null; var slash: Array = []; var recoil := 0.0; var down := false; var ghost := false
var reviveProg := 0.0; var afterT := 0.0; var ammoAcc := 0.0; var lastShot := -9.0; var denyT := -9.0; var clock := 0.0; var lunge := 0.0
var revives := 0; var hurtFlash := 0.0; var dashBuffT := 0.0; var superE := 0.0; var sup = null; var holdM := 0.0; var holdR := 0.0
var muz := Vector3(30, 0, 22)   # bocca dell'arma a distanza: avanti, di lato, quota (la aggiorna la vista 3D)
var chg = null; var shieldT := 0.0; var orbA := 0.0; var orbHits := {}; var beatN := 0
var dashDir := 0.0; var dashFade := 0.0; var _trail = null; var yank = null
var sprite := ""
# arma in mano: l'altra sta a tracolla sulla schiena. Cambiarla richiede di riporla e di estrarre l'altra
const SWAP := 0.3
var hand := "melee"; var swapT := 0.0; var swapTo := ""; var bufM := 0.0; var bufR := 0.0

func _init(i: int, d: String) -> void:
	idx = i; dev = d; r = 16
	var s: Dictionary = STYLES[i]
	color = s.color; scarf = s.scarf; lens = s.lens; lensHex = s.lensHex; pname = s.name
	var lo = G.SAVE.loadout[i] if i < G.SAVE.loadout.size() else {melee = 0, ranged = 0}
	meleeIdx = int(lo.melee); rangedIdx = int(lo.ranged)
	reset_run()

var melee: Dictionary:
	get: return D.WEAPONS.melee[meleeIdx]
var ranged: Dictionary:
	get: return D.WEAPONS.ranged[rangedIdx]
var alive: bool:
	get: return not down

func reset_run() -> void:
	boons = {}
	maxHp = 0
	recalc()
	hp = maxHp; dashCharges = dashMax; ammo = ammoMax
	dashT = 0; dashRe = 0; inv = 0; atkCd = 0; rangedCd = 0; combo = 0; comboT = 0
	swing = null; slash = []; recoil = 0; flash = 0; down = false; ghost = false
	reviveProg = 0; afterT = 0; ammoAcc = 0; lastShot = -9; denyT = -9; clock = 0; lunge = 0
	revives = int(G.SAVE.perm.get("revive", 0)); hurtFlash = 0; dashBuffT = 0; superE = 0; sup = null; holdM = 0; holdR = 0; chg = null; shieldT = 0; orbA = 0; orbHits = {}; beatN = 0

func _boon(id_: String) -> Dictionary:
	for b in D.BOONS:
		if b.id == id_: return b
	return {}
func boon_sum(id_: String) -> float:
	if not boons.has(id_): return 0.0
	var b := _boon(id_)
	var s := 0.0
	for rr in boons[id_]: s += b.vals[rr]
	return s
func boon_count(id_: String) -> int: return boons[id_].size() if boons.has(id_) else 0

func recalc() -> void:
	var P: Dictionary = G.SAVE.perm
	var oldMax := maxHp
	maxHp = 100 + 15 * P.get("hp", 0) + boon_sum("maxHp")
	speed = 250 * (1 + 0.05 * P.get("speed", 0) + boon_sum("speed"))
	var dm: float = 1 + 0.08 * P.get("dmg", 0)
	meleeMul = dm * (1 + boon_sum("meleeDmg"))
	rangedMul = dm * (1 + boon_sum("rangedDmg"))
	defense = minf(0.7, 0.05 * P.get("def", 0) + boon_sum("defense"))
	atkSpd = 1 + boon_sum("atkSpeed")
	crit = 0.05 + boon_sum("crit")
	dashMax = 1 + int(P.get("dash", 0)) + boon_count("dashCharge")
	ammoMax = int(ranged.ammo + boon_sum("ammo"))
	reloadMul = 1 + 0.3 * boon_count("ammo")
	multishot = boon_count("multishot"); pierce = boon_count("pierce")
	lifesteal = boon_sum("lifesteal"); dashBomb = boon_sum("dashBomb"); burn = boon_sum("burn")
	chain = boon_sum("chain"); regen = boon_sum("regen"); thorns = boon_sum("thorns")
	execute = boon_sum("execute"); firstStrike = boon_sum("firstStrike"); dashStrike = boon_sum("dashStrike")
	lastStand = boon_sum("lastStand"); poisonCloud = boon_sum("poisonCloud"); freeze = minf(0.7, boon_sum("freeze"))
	if boons.has("shield"):
		var mn := 99.0
		for rr in boons.shield: mn = minf(mn, [12, 9, 6][rr])
		shieldInt = mn * pow(0.8, boons.shield.size() - 1)
	else: shieldInt = 0
	curdBurst = boon_sum("curdBurst"); whey = boon_sum("whey"); aged = boon_sum("aged")
	tempo = boon_sum("tempo"); confetti = boon_sum("confetti"); brindisi = boon_sum("brindisi")
	if boons.has("orbit"):
		orbitN = boons.orbit.size()
		var mx := 0.0
		for rr in boons.orbit: mx = maxf(mx, [8, 12, 18][rr])
		orbitDmg = mx
	else:
		orbitN = 0; orbitDmg = 0
	if oldMax > 0 and maxHp > oldMax: hp += maxHp - oldMax
	if hp > maxHp: hp = maxHp

func update(dt: float, c: Dictionary) -> void:
	if down:
		var m0 := U.hyp(c.mx, c.my)
		if m0 == 0: m0 = 1
		vx = lerpf(vx, c.mx / maxf(1, m0) * 150, 1 - exp(-10 * dt))
		vy = lerpf(vy, c.my / maxf(1, m0) * 150, 1 - exp(-10 * dt))
		x += vx * dt; y += vy * dt
		clamp_room()
		return
	clock += dt; inv = maxf(0, inv - dt); atkCd -= dt; rangedCd -= dt; comboT -= dt
	recoil = maxf(0, recoil - dt * 6); flash = maxf(0, flash - dt); hurtFlash = maxf(0, hurtFlash - dt)
	if regen > 0 and hp < maxHp: hp = minf(maxHp, hp + regen * dt)
	dashBuffT = maxf(0, dashBuffT - dt)
	if shieldInt > 0 and shieldT > 0:
		shieldT -= dt
		if shieldT <= 0: FX.ring_z(20, x, y, 50, "#cfd8e0", 0.3, 4)
	if orbitN > 0 and G.combatAllowed:
		orbA += dt * 3.2
		for i in orbitN:
			var o := orb_pos(i)
			for e in G.hittables():
				if U.hyp(e.x - o.x, e.y - 20 - o.y) > e.r + 14: continue
				var lastT: float = orbHits.get(e, -9.0)
				if G.time - lastT < 0.5: continue
				orbHits[e] = G.time
				G.damage_enemy(e, orbitDmg, self, {ang = U.ang_to(self, e), knock = 80, noCrit = true, orbit = true})
	if ammo < ammoMax and clock - lastShot > 0.35:
		ammoAcc += dt * (ammoMax / 1.8) * reloadMul
		while ammoAcc >= 1 and ammo < ammoMax:
			ammo += 1; ammoAcc -= 1
	if dashCharges < dashMax:
		dashRe -= dt
		if dashRe <= 0:
			dashCharges += 1; dashRe = 0.55
	var mm := U.hyp(c.mx, c.my)
	var ix: float = c.mx / mm if mm > 1 else c.mx
	var iy: float = c.my / mm if mm > 1 else c.my
	mm = minf(1, mm)
	if c.aim != null: aim = c.aim
	elif c.aimMouse:
		var w: Vector2 = G.screen_to_world(Inp.mouse.x, Inp.mouse.y)
		aim = atan2(w.y - (y - 10), w.x - x)
	else:
		if mm > 0.2: aim = atan2(iy, ix)
		var t = G.auto_aim_target(self, aim)
		if t != null and (c.melee or c.ranged or c.meleeP or c.rangedP): aim = U.ang_to(self, t)
	if c.superP and sup == null and superE >= 1 and G.combatAllowed and dashT <= 0:
		hand = "melee"; swapT = 0.0
		Supers.start_super(self)
	if sup != null:
		var S: Dictionary = Supers.get_def(sup.id)
		S.update.call(self, dt, sup, c); sup.t += dt
		if sup.t >= S.dur or not G.combatAllowed:
			if sup.t >= S.dur: Supers.finale(self, sup)
			sup = null
		x += vx * dt; y += vy * dt; moving = false
		U.collide_circle_obstacles(self, G.room.obstacles); clamp_room()
		_decay_slash(dt)
		return
	if c.dashP and dashCharges > 0 and dashT <= 0:
		dashCharges -= 1; dashRe = 0.55
		if dashStrike > 0: dashBuffT = 1.2
		dashT = 0.17; inv = maxf(inv, 0.26)
		dashDir = atan2(iy, ix) if mm > 0.2 else aim
		swing = null; chg = null; Sfx.play("dash")
		FX.burst_z(10, x, y, 10, "rgba(200,230,255,0.8)", 200, 0.35, 4, {type = "smoke", add = false})
		FXS.play("poof", x, y, {add = false, scale = 0.7, speed = 1.6, alpha = 0.85})
		if whey > 0: G.add_hazard(Hazard.new({type = "circle", kind = "puddle", x = x, y = y, r = 70, delay = 0, dur = 2.5, tick = 0.5, dmg = whey * meleeMul, team = "player", color = "#f4ecc0", owner = self, knock = 0, slow = 0.4}))
		if dashBomb > 0: G.add_hazard(Hazard.new({type = "circle", x = x, y = y, r = 75, delay = 0.05, dmg = dashBomb * meleeMul, team = "player", color = "#9fe8ff", owner = self}))
	if dashFade > 0: dashFade -= dt
	if dashT > 0:
		dashT -= dt
		if dashT <= 0:
			dashFade = 0.16; _trail = null
			FX.burst_z(30, x, y, 10, lensHex, 180, 0.35, 3, {type = "spark"}); FX.ring_z(25, x, y, 36, lensHex, 0.25, 3)
		vx = cos(dashDir) * 820; vy = sin(dashDir) * 820
		afterT -= dt
		if afterT <= 0:
			afterT = 0.025; G.afterimage(self)
	elif yank != null and yank.t > 0:
		yank.t -= dt
		var a := atan2(yank.y - y, yank.x - x)
		vx = cos(a) * 820; vy = sin(a) * 820; chg = null
		if U.hyp(yank.x - x, yank.y - y) < 70: yank.t = 0
	elif lunge > 0:
		lunge -= dt; vx = cos(aim) * 620; vy = sin(aim) * 620
	else:
		var sl := 0.35 if swing != null else ((0.4 if chg.full else 0.55) if chg != null else 1.0)
		var k := 1 - exp(-14 * dt)
		vx = lerpf(vx, ix * speed * sl, k); vy = lerpf(vy, iy * speed * sl, k)
	x += vx * dt; y += vy * dt
	moving = U.hyp(vx, vy) > 30
	if moving: walk += dt * U.hyp(vx, vy) * 0.045
	U.collide_circle_obstacles(self, G.room.obstacles)
	clamp_room()
	var hm: bool = c.melee or c.meleeP
	var hr: bool = c.ranged or c.rangedP
	holdM = holdM + dt if hm else 0.0
	holdR = holdR + dt if hr else 0.0
	# cambio d'arma: il colpo chiesto con l'altra arma parte appena è in mano (il tasto non va perso)
	bufM = SWAP + 0.15 if c.meleeP else maxf(0.0, bufM - dt)
	bufR = SWAP + 0.15 if c.rangedP else maxf(0.0, bufR - dt)
	if swapT > 0:
		swapT -= dt
		if swapT <= 0: hand = swapTo
	elif G.combatAllowed and swing == null and chg == null:
		var want := "melee" if (hm or bufM > 0) else ("ranged" if (hr or bufR > 0) else "")
		if want != "" and want != hand:
			swapTo = want; swapT = SWAP; Sfx.play("swing")
	var mP: bool = (c.meleeP or bufM > 0) and swapT <= 0 and hand == "melee"
	var rP: bool = (c.rangedP or bufR > 0) and swapT <= 0 and hand == "ranged"
	if not G.combatAllowed or dashT > 0: chg = null
	elif chg != null: update_charge(dt, hm if chg.kind == "melee" else hr)
	elif swapT > 0: pass
	else:
		if mP and atkCd <= 0: bufM = 0.0; start_swing()
		elif rP and rangedCd <= 0 and swing == null: bufR = 0.0; fire()
		elif holdM > D.CHARGE_DELAY and swing == null and hand == "melee": chg = {kind = "melee", t = holdM, full = false, tick = 0.0}
		elif holdR > D.CHARGE_DELAY and swing == null and hand == "ranged": chg = {kind = "ranged", t = holdR, full = false, tick = 0.0}
		elif hm and atkCd <= 0 and hand == "melee": start_swing()
	if swing != null: update_swing(dt)
	else: weaponAng = lerpf(weaponAng, weaponAng + angle_difference(weaponAng, aim + (0.5 if cos(aim) < 0 else -0.5)), 1 - exp(-14 * dt))
	_decay_slash(dt)

func _decay_slash(dt: float) -> void:
	var i := slash.size() - 1
	while i >= 0:
		slash[i].life -= dt
		if slash[i].life <= 0: slash.remove_at(i)
		i -= 1

func add_super(_dmg) -> void:
	if sup != null or superE >= 1: return
	var m := melee
	superE = minf(1, superE + 0.05 * clampf(m.cd / 0.36, 0.35, 1.4))
	if superE >= 1:
		Sfx.play("charged"); FX.text(x, y - 100, "SUPER PRONTA!", m.glow, 26, true); FX.ring_z(24, x, y, 110, m.glow, 0.45, 8); FX.burst_z(30, x, y, 24, m.glow, 380, 0.5, 4, {type = "spark"})

func charge_color() -> String: return ranged.color if chg != null and chg.kind == "ranged" else melee.glow

func update_charge(dt: float, held: bool) -> void:
	var ch = chg
	var col := charge_color()
	if not held:
		if ch.full:
			if ch.kind == "melee": charged_swing()
			else: charged_shot()
		chg = null
		return
	ch.t += dt
	var k := charge_k()
	if randf() < dt * (14 + k * 40):
		var a := randf_range(0, TAU); var d := randf_range(70, 130); var sp := randf_range(260, 360)
		FX.add({x = x + cos(a) * d, y = y + sin(a) * d * 0.7, z = 24, vx = -cos(a) * sp, vy = -sin(a) * sp * 0.7, life = d / sp, size = randf_range(2, 4), color = col, type = "spark", drag = 0.0})
	ch.tick -= dt
	if ch.tick <= 0 and not ch.full:
		ch.tick = 0.45 - k * 0.25; Sfx.charge_tick(k)
	if not ch.full and ch.t >= D.CHARGE_T:
		ch.full = true; Sfx.play("charged")
		FX.ring_z(24, x, y, 90, col, 0.4, 6); FX.ring_z(24, x, y, 60, "#ffffff", 0.25, 3)
		FX.burst_z(30, x, y, 22, col, 320, 0.45, 4, {type = "spark"})
		FX.text(x, y - 96, "CARICO!", col, 24, true)
	if ch.full and randf() < dt * 20:
		FX.add({x = x + randf_range(-18, 18), y = y, z = randf_range(5, 50), vy = randf_range(-140, -80), vx = randf_range(-20, 20), life = randf_range(0.3, 0.55), size = randf_range(2, 4), color = col, drag = 1.0})

func charge_k() -> float:
	return clampf((chg.t - D.CHARGE_DELAY) / (D.CHARGE_T - D.CHARGE_DELAY), 0, 1) if chg != null else 0.0

# ---------------------------------------------------------------- colpi caricati (uno per arma)
func _cswing(style: String, arc: float, dur: float, range_: float, dmg: float, knock: float, dir := 1.0) -> void:
	swing = {t = 0.0, dur = dur, fin = true, type = "thrust" if style == "thrust" else "arc", style = style, range = range_,
		a0 = aim - arc / 2 * dir, a1 = aim + arc / 2 * dir, aim = aim, arc = arc, hit = {}, dmg = dmg, knock = knock, charged = true}

func _phz(o: Dictionary) -> void:
	o.team = "player"; o.owner = self
	if not o.has("delay"): o.delay = 0.0
	G.add_hazard(Hazard.new(o))

func _charged_fx(col: String, big := 1.0) -> void:
	FX.kick(12 * big); FX.stop(0.06); FX.flash = 0.13; FX.flashColor = col
	Sfx.play("chargeblast")

func _charged_name(id: String, col: String) -> void:
	if D.CHARGED.has(id): FX.text(x, y - 100, D.CHARGED[id][0], col, 22, true)

func charged_swing() -> void:
	var m := melee
	var col: String = m.glow
	var dmg: float = m.dmg * m.finMul * 3 * meleeMul * take_dash_buff() * on_beat()
	var rg: float = m.range
	var me := self
	var fw := Vector2(cos(aim), sin(aim))
	atkCd = m.cd * 2 / atkSpd; comboT = 0
	_charged_name(m.id, col)
	match m.id:
		"badile":
			# badilata dall'alto: la terra si apre in avanti a tappe
			_cswing("smash", 0.5, 0.3, rg, dmg, m.knock * 1.8)
			for i in 5:
				var d := 70.0 + i * 62.0
				var px := x + fw.x * d; var py := y + fw.y * d
				G.later(0.16 + i * 0.06, func():
					me._phz({type = "circle", x = px, y = py, r = 46.0 + i * 5, dmg = dmg * 0.55, color = "#c8a070", knock = 380})
					FX.burst(px, py, 10, "#8a6a4a", 300, 0.6, 7, {type = "chunk", grav = 600.0})
					FX.burst(px, py, 6, "#c8b890", 160, 0.9, 16, {type = "smoke", add = false})
					FX.kick(5))
			_charged_fx(col)
		"forcone":
			# scatto lungo: chi sta sulla linea viene infilzato
			_cswing("thrust", 0.0, 0.3, rg * 2.6, dmg, m.knock * 2.4)
			lunge = 0.3
			_phz({type = "line", x = x, y = y, ang = aim, len = rg * 2.8, w = 64, dur = 0.3, dmg = dmg * 0.6, color = col, knock = 300})
			FXS.play("thrust_forcone", x, y, {follow = self, ang = aim, oy = 22, speed = 1.1, scale = rg * 2.6 / FXS.reach("thrust_forcone")})
			_charged_fx(col)
		"falce":
			# il turbine classico: giro completo e onda tagliente
			_cswing("spin", TAU, 0.38, rg * 1.75, dmg, m.knock * 2.6)
			_phz({type = "ring", x = x, y = y, spd = 1000, maxR = rg * 3.5, w = 50, delay = 0.06, dmg = dmg * 0.45, color = col, knock = 520})
			FX.ring(x, y - 10, rg * 3.3, col, 0.45, 10); FX.burst_z(20, x, y, 40, col, 620, 0.55, 5, {type = "spark"})
			FXS.play("spin_falce", x, y, {follow = self, ang = aim, oy = 4, speed = 1.1, scale = rg * 4.0 / 208})
			_charged_fx(col)
		"mestolo":
			# polentata: schianto e pozza gialla che rallenta
			_cswing("smash", 0.4, 0.34, rg, dmg, m.knock * 1.5)
			var px := x + fw.x * 60; var py := y + fw.y * 60
			G.later(0.22, func():
				me._phz({type = "circle", x = px, y = py, r = 150, dmg = dmg * 0.8, color = "#ffd24a", knock = 460})
				me._phz({type = "circle", kind = "puddle", x = px, y = py, r = 140, delay = 0.1, dur = 3.0, tick = 0.5, dmg = dmg * 0.06, slow = 0.55, color = "#ffd24a", knock = 0})
				FX.shock(px, py, 520, 1.0, 0.5); FX.kick(14)
				FX.burst(px, py, 30, "#ffe27a", 520, 0.6, 7, {type = "chunk", grav = 700.0}); Sfx.play("boom"))
			_charged_fx(col, 0.6)
		"motosega":
			# tritacarne: un secondo di tagli continui davanti
			_cswing("grind", 0.9, 0.9, rg * 1.2, dmg * 0.3, m.knock)
			for i in 11:
				G.later(i * 0.08, func():
					if me.down: return
					var f := Vector2(cos(me.aim), sin(me.aim))
					me._phz({type = "circle", x = me.x + f.x * 62, y = me.y + f.y * 62, r = 54, dmg = dmg * 0.11, color = col, knock = 70})
					FX.burst_z(26, me.x + f.x * 62, me.y + f.y * 62, 6, "#ffcf6a", 380, 0.25, 3, {type = "spark", ang = me.aim, spread = 1.2})
					FX.kick(3))
			_charged_fx(col, 0.5)
		"remo":
			# due remate larghissime, andata e ritorno
			_cswing("sweep", 4.4, 0.36, rg * 1.3, dmg * 0.7, m.knock * 2.8)
			G.later(0.4, func():
				if me.down: return
				me._cswing("sweep", 4.4, 0.36, rg * 1.3, dmg * 0.7, m.knock * 2.8, -1.0)
				me._phz({type = "ring", x = me.x, y = me.y, spd = 800, maxR = rg * 2.2, w = 44, dmg = dmg * 0.25, color = col, knock = 700})
				Sfx.play("swing2"); FX.kick(8))
			_charged_fx(col, 0.8)
		"mannaia":
			# balzo e squarcio: chi è vicino all'atterraggio sanguina
			lunge = 0.24
			_cswing("smash", 0.6, 0.3, rg, dmg, m.knock * 1.6)
			G.later(0.24, func():
				var f := Vector2(cos(me.aim), sin(me.aim))
				var px: float = me.x + f.x * 50; var py: float = me.y + f.y * 50
				me._phz({type = "circle", x = px, y = py, r = 120, dmg = dmg * 0.7, color = col, knock = 420, bleed = true, poison = m.get("bleed", 9) * 2.0})
				FX.burst(px, py, 26, "#c0202a", 420, 0.6, 6, {type = "chunk", grav = 600.0}); FX.shock(px, py, 420, 0.9, 0.45); FX.kick(12))
			_charged_fx(col, 0.6)
		"spino":
			# frullata: cagliata che schizza ovunque e rallenta
			_cswing("spin", TAU, 0.3, rg * 1.4, dmg * 0.6, m.knock * 2)
			for i in 16:
				var a := aim + i * TAU / 16
				G.add_proj(Proj.new({x = x, y = y, vx = cos(a) * 520, vy = sin(a) * 520, r = 11, dmg = dmg * 0.22, team = "player", life = 0.6, kind = "curd", color = "#fff8e0", owner = self, z = 26, pierce = 2, slowHit = 0.5}))
			FX.burst_z(20, x, y, 30, "#fff8e0", 480, 0.5, 5)
			_charged_fx(col, 0.7)
		"fisarmonica":
			# tre onde di liscio che respingono lontano
			_cswing("thrust", 0.0, 0.32, rg * 0.8, dmg * 0.5, m.knock * 2)
			for i in 3:
				G.later(i * 0.16, func():
					me._phz({type = "ring", x = me.x, y = me.y, spd = 720, maxR = 380.0 + i * 40, w = 46, dmg = dmg * 0.3, color = col, knock = 640})
					FX.ring_z(20, me.x, me.y, 120, col, 0.3, 6); FX.text(me.x + randf_range(-40, 40), me.y - 70, U.pick(["♪", "♫"]), col, 26)
					Sfx.play("boom"))
			_charged_fx(col, 0.8)
		_:
			_cswing("spin", TAU, 0.38, rg * 1.75, dmg, m.knock * 2.6)
			_phz({type = "ring", x = x, y = y, spd = 1000, maxR = rg * 3.5, w = 50, delay = 0.06, dmg = dmg * 0.45, color = col, knock = 520})
			_charged_fx(col)
	FX.ring_z(10, x, y, rg * 1.2, "#ffffff", 0.3, 5)
	FXS.play("zap", x, y, {scale = rg / 70, speed = 1.4, add = true, alpha = 0.9})

func _shot(o: Dictionary) -> Proj:
	var mp := muzzle()
	var d := {x = mp.x, y = mp.y, r = 7, team = "player", life = 1.0, owner = self, z = muz.z}
	d.merge(o, true)
	return G.add_proj(Proj.new(d))

func charged_shot() -> void:
	var w := ranged
	var col: String = w.color
	var a := aim
	var buff := take_dash_buff() * on_beat()
	var dmg: float = w.dmg * maxf(2, w.n) * 3.2 * rangedMul * buff
	var mp := muzzle()
	var me := self
	rangedCd = w.cd * 2 / atkSpd; recoil = 1; lastShot = clock
	_charged_name(w.id, col)
	var push := 380.0
	var big := "muzzle_big"
	match w.id:
		"fionda":
			_shot({vx = cos(a) * 980, vy = sin(a) * 980, r = 18, dmg = dmg, life = 1.2, kind = "stone", color = col, pierce = 4, knock = 900, explode = {r = 70, dmg = dmg * 0.3}, charged = true})
		"sparachiodi":
			push = 120
			for i in 14:
				G.later(i * 0.032, func():
					if me.down: return
					var aa: float = me.aim + randf_range(-0.07, 0.07)
					me._shot({vx = cos(aa) * 1250, vy = sin(aa) * 1250, r = 6, dmg = dmg * 0.13, life = 0.7, kind = "nail", color = col, pierce = 1})
					me.recoil = 1; me.lastShot = me.clock
					FXS.play("muzzle", me.muzzle().x, me.muzzle().y, {ang = me.aim, oy = me.muz.z, scale = 0.5, speed = 2.4})
					Sfx.play("nail"))
			big = "muzzle"
		"doppietta":
			push = 760
			for k in 2:
				G.later(k * 0.13, func():
					if me.down: return
					for i in 14:
						var aa: float = me.aim + (i / 13.0 - 0.5) * 1.0 + randf_range(-0.04, 0.04)
						me._shot({vx = cos(aa) * 820 * randf_range(0.9, 1.08), vy = sin(aa) * 820 * randf_range(0.9, 1.08), r = 6, dmg = dmg * 0.09, life = 0.42, kind = "pellet", color = col, knock = 120})
					me.recoil = 1; FX.kick(9); Sfx.play("shotgun")
					FXS.play("muzzle_big", me.muzzle().x, me.muzzle().y, {ang = me.aim, oy = me.muz.z, scale = 1.2, speed = 1.6}))
		"cotechini":
			# tre cotechini a parabola sul bersaglio
			var tx := x + cos(a) * 300; var ty := y + sin(a) * 300
			for i in 3:
				var off := Vector2(cos(a + PI / 2), sin(a + PI / 2)) * (i - 1) * 90 + Vector2(cos(a), sin(a)) * (i % 2) * 60
				var px := tx + off.x; var py := ty + off.y
				G.later(i * 0.1, func():
					G.lob(me.muzzle().x, me.muzzle().y, px, py, 0.6, 0, 0, "cotechino", col, me.muz.z)
					me._phz({type = "circle", x = px, y = py, r = 100, delay = 0.6, dmg = dmg * 0.45, color = "#ff9a6a", knock = 360}))
		"balestra":
			# dardo che passa la stanza da parte a parte
			_phz({type = "line", x = mp.x, y = mp.y, ang = a, len = 1600, w = 46, dur = 0.12, dmg = dmg, color = col, knock = 260, laser = true})
			_shot({vx = cos(a) * 2600, vy = sin(a) * 2600, r = 9, dmg = 0.0, life = 0.7, kind = "bolt", color = col, pierce = 99, noWall = true})
			FX.kick(9)
		"verderame":
			# nube che resta: avvelena chi ci passa
			var tx := x + cos(a) * 240; var ty := y + sin(a) * 240
			G.lob(mp.x, mp.y, tx, ty, 0.45, 0, 0, "acid", col, muz.z)
			_phz({type = "circle", kind = "gas", x = tx, y = ty, r = 130, delay = 0.45, dur = 3.8, tick = 0.45, dmg = dmg * 0.05, color = col, knock = 0, poison = w.poison * rangedMul * 2.5})
			G.later(0.45, func(): FX.burst(tx, ty, 18, col, 200, 1.2, 18, {type = "smoke", add = false}); Sfx.play("spray"))
			push = 120
		"lanciaforme":
			_shot({vx = cos(a) * 640, vy = sin(a) * 640, r = 36, dmg = dmg * 0.55, life = 2.2, kind = "wheelp", color = col, pierce = 99, noWall = true, knock = 520})
		"tromba":
			push = 200
			for i in 10:
				var aa := a + (i / 9.0 - 0.5) * 1.8
				_shot({vx = cos(aa) * 480, vy = sin(aa) * 480, r = 9, dmg = dmg * 0.16, life = 2.2, kind = "note", color = ["#ff8ae0", "#8ad8ff", "#ffe14a"][i % 3], homing = 7})
		_:
			_shot({vx = cos(a) * 1050, vy = sin(a) * 1050, r = 20, dmg = dmg, life = 1.3, kind = "charged", color = col, pierce = 99, explode = {r = 130, dmg = dmg * 0.6}, charged = true})
	vx -= cos(a) * push; vy -= sin(a) * push
	FX.kick(13); FX.stop(0.05); FX.flash = 0.12; FX.flashColor = col
	FX.burst_z(muz.z, mp.x, mp.y, 26, col, 520, 0.4, 5, {ang = a, spread = 0.5, type = "spark"})
	FX.ring_z(muz.z, mp.x, mp.y, 70, col, 0.3, 6)
	FXS.play(big, mp.x, mp.y, {ang = a, oy = muz.z, scale = 1.3, speed = 1.4})
	G.light_pulse(mp.x, mp.y, col, 220.0, 0.08, 1.6)
	Sfx.play("chargeblast")

func clamp_room() -> void:
	var R = G.room
	x = clampf(x, R.x0 + r, R.x1 - r); y = clampf(y, R.y0 + r, R.y1 - r)

func start_swing() -> void:
	var m := melee
	combo = (combo + 1) % 3 if comboT > 0 else 0
	var fin := combo == 2
	var arc: float = m.finArc if fin else m.arc
	var dir := 1.0 if combo % 2 == 0 else -1.0
	var range_: float = m.range * (m.finRange if fin else 1.0)
	swing = {t = 0.0, dur = m.dur * (1.4 if fin else 1.0) / sqrt(atkSpd), fin = fin, type = m.type, range = range_,
		a0 = aim - arc / 2 * dir, a1 = aim + arc / 2 * dir, aim = aim, arc = arc, hit = {},
		dmg = m.dmg * (m.finMul if fin else 1.0) * meleeMul * take_dash_buff() * on_beat(), knock = m.knock * (1.6 if fin else 1.0), charged = false}
	if fin and m.has("finSlam"):
		var sx := x + cos(aim) * 50; var sy := y + sin(aim) * 50
		var dmg: float = swing.dmg
		var me := self
		G.later(swing.dur * 0.7, func():
			G.add_hazard(Hazard.new({type = "circle", x = sx, y = sy, r = m.finSlam, delay = 0, dmg = dmg, team = "player", color = m.glow, owner = me}))
			FX.shock(sx, sy, m.finSlam * 3, 0.8, 0.4); FX.kick(9)
			FX.burst(sx, sy, 24, m.color, 420, 0.5, 5); FX.burst(sx, sy, 10, "#c8b890", 200, 0.8, 14, {type = "smoke", add = false})
		)
	var curds: int = (int(m.get("finCurds", 0)) + (6 if curdBurst > 0 else 0)) if fin else 0
	if curds > 0:
		var cd := maxf(curdBurst * meleeMul, m.dmg * 0.7 * meleeMul if m.has("finCurds") else 0.0)
		var me2 := self
		G.later(swing.dur * 0.6, func():
			for i in curds:
				var a: float = me2.aim + i * TAU / curds
				G.add_proj(Proj.new({x = me2.x, y = me2.y, vx = cos(a) * 440, vy = sin(a) * 440, r = 9, dmg = cd, team = "player", life = 0.45, kind = "curd", color = "#fff8e0", owner = me2, z = 22}))
		)
	if fin and m.has("finRing"):
		var dmg2: float = swing.dmg * 0.6
		var me3 := self
		G.later(swing.dur * 0.6, func():
			G.add_hazard(Hazard.new({type = "ring", x = me3.x, y = me3.y, spd = 650, maxR = m.finRing, w = 46, delay = 0, dmg = dmg2, team = "player", color = m.color, owner = me3, knock = 420}))
			FX.shock(me3.x, me3.y - 20, 600, 0.7, 0.4); Sfx.play("boom")
		)
	atkCd = m.cd * (1.5 if fin else 1.0) / atkSpd
	comboT = atkCd + 0.35
	if fin and m.id == "forcone": lunge = 0.12
	Sfx.play(m.snd if m.has("snd") and not fin else ("swing2" if fin else "swing"))
	var fxn: String
	if m.id == "forcone": fxn = "thrust_forcone"
	elif m.id == "falce" or m.id == "remo": fxn = "spin_falce" if fin else "reap_falce"
	else: fxn = "cleave_badile" if fin else "slash_badile"
	var spin := fxn == "spin_falce"
	FXS.play(fxn, x, y, {follow = self, ang = aim, flip = dir < 0, oy = 4 if spin else 22, speed = 1.15 if fin else 1.45, scale = range_ * 2.1 / 208 if spin else range_ * 1.3 / FXS.reach(fxn)})

func update_swing(dt: float) -> void:
	var s = swing
	s.t += dt
	var p := minf(1, s.t / s.dur)
	var e := 1 - pow(1 - p, 3)
	var cur: float = s.aim if s.type == "thrust" else lerpf(s.a0, s.a1, e)
	if s.get("style", "") == "grind": cur = aim + sin(s.t * 38.0) * s.arc / 2; s.aim = aim
	var reach: float = s.range * (0.35 + 0.65 * sin(minf(1, p * 1.4) * PI / 2)) if s.type == "thrust" else s.range
	weaponAng = cur
	slash.append({a = cur, r = reach, life = 0.32 if s.charged else 0.2, max = 0.32 if s.charged else 0.2, fin = s.fin, type = s.type, ch = s.charged})
	for e2 in G.targets():
		if s.hit.has(e2): continue
		var d := U.dist(self, e2)
		var ea := atan2(e2.y - y, e2.x - x)
		var ok := false
		if s.type == "thrust":
			var along := cos(ea - s.aim) * d
			var perp := absf(sin(ea - s.aim) * d)
			ok = along > -10 and along < reach + e2.r and perp < e2.r + 16
		elif d < s.range + e2.r:
			if d < e2.r + 20: ok = true
			else:
				var sign_ := 1.0 if s.a1 >= s.a0 else -1.0
				var tol := asin(minf(1, e2.r / d)) + 0.12
				var rel := angle_difference(s.a0, ea) * sign_
				if s.arc >= TAU - 0.01 and rel < -tol: rel += TAU
				ok = rel >= -tol and rel <= absf(s.a1 - s.a0) * e + tol
		if ok:
			s.hit[e2] = true
			if e2.prop != null:
				G.damage_prop(e2.prop, s.dmg, ea, self); continue
			G.damage_enemy(e2, s.dmg, self, {ang = ea, knock = s.knock, melee = true, fin = s.fin, charged = s.charged, poison = melee.get("bleed", 0), bleed = melee.has("bleed"), slow = melee.get("slowHit", 0)})
	if s.t >= s.dur: swing = null

# punto a terra sotto la bocca dell'arma (i proiettili nascono lì, alla quota muz.z)
func muzzle() -> Vector2:
	var f := clampf(muz.x, 18.0, 46.0)
	return Vector2(x + cos(aim) * f - sin(aim) * muz.y, y + sin(aim) * f + cos(aim) * muz.y)

func fire() -> void:
	if ammo < 1:
		lastShot = clock
		if clock - denyT > 0.3:
			denyT = clock; Sfx.play("deny"); FX.text(x, y - 70, "Ricarica...", "#aaa", 14)
		return
	var w := ranged
	ammo -= 1; lastShot = clock
	var buff := take_dash_buff() * on_beat()
	rangedCd = w.cd / atkSpd; recoil = 1
	var n: int = int(w.n) + multishot
	var sp: float = w.spread if w.n > 1 else maxf(w.spread, 0.14 * multishot if multishot > 0 else 0.0)
	for i in n:
		var jit := 0.06 if w.id == "sparachiodi" else (0.08 if w.id == "doppietta" else 0.0)
		var a := aim + ((float(i) / (n - 1) - 0.5) * sp if n > 1 else 0.0) + randf_range(-1, 1) * jit
		var mp := muzzle()
		var sx := mp.x; var sy := mp.y
		G.add_proj(Proj.new({x = sx, y = sy, vx = cos(a) * w.spd * randf_range(0.92, 1.05), vy = sin(a) * w.spd * randf_range(0.92, 1.05), r = w.r, dmg = w.dmg * rangedMul * buff, team = "player",
			life = w.life * (randf_range(0.8, 1.15) if w.has("poison") else 1.0), kind = w.kind, color = w.color, pierce = pierce + int(w.get("pierce", 0)), owner = self, z = muz.z,
			explode = {r = w.explode.r, dmg = w.explode.dmg * rangedMul * buff} if w.has("explode") else null, poison = w.poison * rangedMul if w.has("poison") else 0.0, noWall = w.get("noWall", false), homing = w.get("homing", 0)}))
	var m0 := muzzle()
	FX.burst_z(muz.z, m0.x, m0.y, 5, w.color, 260, 0.18, 3, {ang = aim, spread = 0.4, type = "spark"})
	var big: bool = w.id == "doppietta" or w.id == "cotechini"
	FXS.play("muzzle_big" if big else "muzzle", m0.x, m0.y, {ang = aim, oy = muz.z, scale = 0.75 if big else 0.55, speed = 1.6 if big else 2.2})
	G.light_pulse(m0.x, m0.y, "#ffd890", 160.0 if big else 110.0, 0.06, 1.4 if big else 0.9)
	var kb := 260.0 if w.id == "doppietta" else 30.0
	vx -= cos(aim) * kb; vy -= sin(aim) * kb
	Sfx.play(w.snd)
	if w.id == "doppietta": FX.kick(5)

func hurt(dmg, src = null, why = null) -> bool:
	if down or inv > 0 or dashT > 0 or G.mode != "run": return false
	if shieldInt > 0 and shieldT <= 0:
		shieldT = shieldInt; inv = 0.5
		FX.text(x, y - 70, "PARATO!", "#cfd8e0", 24); FX.ring_z(20, x, y, 70, "#cfd8e0", 0.35, 8); FX.burst_z(20, x, y, 14, "#e8f0ff", 300, 0.3, 3, {type = "spark"}); Sfx.play("hit")
		return false
	dmg = roundf(dmg * D.DIFF.dmg * (1 - defense))
	hp -= dmg; inv = 0.75; hurtFlash = 0.3
	FX.text(x, y - 60, "-%d" % dmg, "#ff4a4a", 26)
	FX.kick(10); FX.stop(0.07); FX.flash = 0.35; FX.flashColor = "#ff2020"
	Inp.rumble(dev, 0.5, 0.9, 0.25)
	FX.burst_z(20, x, y, 12, "#ff3a3a", 260, 0.4, 4)
	Sfx.play("hurt")
	if thorns > 0 and src != null and src is Ent and not src.dead and not (src is Player): G.damage_enemy(src, thorns, self, {ang = U.ang_to(self, src), knock = 200, noCrit = true})
	if hp <= 0:
		if revives > 0:
			revives -= 1; hp = roundf(maxHp * 0.5); inv = 2.5
			FX.text(x, y - 90, "MASCHERA DI SCORTA!", "#7fffd8", 30)
			FX.ring(x, y, 260, "#7fffd8", 0.6, 10); FX.shock(x, y, 900, 1, 0.6); Sfx.play("revive")
			for e in G.hittables():
				if U.dist(e, self) < 260: G.damage_enemy(e, 40, self, {ang = U.ang_to(self, e), knock = 600, noCrit = true})
			G.clear_enemy_shots(self, 300)
		else:
			hp = 0; down = true; ghost = true; swing = null; reviveProg = 0; G.note_down(self, src, why)
			FX.text(x, y - 80, "CONTAGIATO!", "#9fff6a", 30)
			FX.burst_z(20, x, y, 40, "#9fff6a", 300, 0.9, 6, {type = "smoke", add = false})
	return true

func on_beat() -> float:
	beatN += 1
	if tempo <= 0 or beatN % 4 != 0: return 1.0
	FX.text(x + randf_range(-10, 10), y - 90, "♪ A TEMPO!", "#ff8ae0", 20); FX.ring_z(20, x, y, 60, "#ff6ad0", 0.3, 5)
	return 1 + tempo

func take_dash_buff() -> float:
	if dashBuffT > 0 and dashStrike > 0:
		dashBuffT = 0; FX.text(x, y - 84, "CARICA!", "#7fe8ff", 20)
		return 1 + dashStrike
	return 1.0

func orb_pos(i: int) -> Vector2:
	var a := orbA + i * TAU / orbitN
	return Vector2(x + cos(a) * 62, y - 20 + sin(a) * 44)

func heal(v: float) -> void:
	if down: return
	var h := minf(maxHp - hp, v)
	if h > 0.5:
		hp += h; FX.text(x, y - 70, "+%d" % roundi(h), "#7aff7a", 22)
		if h >= 5: FXS.play("heal", x, y, {follow = self, scale = 1.1})
