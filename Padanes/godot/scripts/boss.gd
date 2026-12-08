class_name Boss
extends Ent
# Boss (porting di class Boss di js/entities.js); i cervelli sono in brains.gd
var name := ""
var title := ""
var phase := 1
var act = null
var next := 2.0
var spin := 0.0
var speech = null
var last := ""
var spd := 90.0
var contact := 8.0
var noCollide := false
var kids: Array = []
var spinSpd := 0.0
var tgt = null

func _init(bid: String, px: float, py: float) -> void:
	var info: Dictionary = D.BOSS_INFO[bid]
	id = bid; isBoss = true; x = px; y = py; r = info.r; name = info.name; title = info.title
	maxHp = roundf(info.hp * D.DIFF.bossHp * (1.6 if G.players.size() > 1 else 1.0)); hp = maxHp
	face = PI / 2; state = "boss"
	Brains.init_boss(self)
	say(U.pick(D.BOSS_LINES[bid]))

func say(txt: String) -> void: speech = {txt = txt, t = 2.4}

func update(dt: float) -> void:
	flash = maxf(0, flash - dt)
	if speech != null:
		speech.t -= dt
		if speech.t <= 0: speech = null
	if burnT > 0:
		burnT -= dt; hp -= burnDps * dt
		if randf() < 0.3: FX.add({x = x + randf_range(-20, 20), y = y, z = randf_range(10, 60), vy = -60.0, life = 0.4, size = 5.0, color = "#ff8a2a"})
	if hp <= 0:
		G.kill_boss(self); return
	var thresholds := [0.66, 0.33] if id in ["sindaco", "verro", "liscio"] else [0.5]
	if phase - 1 < thresholds.size() and hp < maxHp * thresholds[phase - 1]:
		phase += 1; say(U.pick(D.BOSS_LINES[id])); FX.kick(14); FX.shock(x, y - 30, 1400, 1.4, 0.9); FX.ring_z(30, x, y, 300, "#ff3a3a", 0.6, 12)
		Sfx.play("whistle"); next = 0.6
		for p in G.players:
			if p.alive and U.dist(p, self) < 220:
				var a := U.ang_to(self, p)
				p.vx += cos(a) * 900; p.vy += sin(a) * 900
	var k := exp(-8 * dt)
	x += kx * dt; y += ky * dt; kx *= k; ky *= k
	moving = false; windup = false
	var t = G.nearest_player(self)
	if t == null: return
	tgt = t
	if act != null:
		var a = act
		a.t += dt
		a.step.call(self, dt, a, t)
		if a.t >= a.dur:
			act = null
			next = (a.rest if a.rest != null else 0.9) * (0.65 if phase > 1 else 1.0) * (0.8 if phase > 2 else 1.0)
	else:
		Brains.move(self, dt, t)
		next -= dt
		if next <= 0:
			var list := []
			for q in Brains.attacks(id):
				if q.name != last and (not q.has("phase") or phase >= q.phase): list.append(q)
			var atk = U.pick(list)
			last = atk.name
			act = {t = 0.0, k = 0, dur = atk.dur.call(self), step = atk.step, rest = atk.get("rest"), name = atk.name}
			if randf() < 0.35: say(U.pick(D.BOSS_LINES[id]))
	if moving: walk += dt * 7
	if not noCollide: U.collide_circle_obstacles(self, G.room.obstacles, id == "polpo")
	var R = G.room
	x = clampf(x, R.x0 + r, R.x1 - r); y = clampf(y, R.y0 + r, R.y1 - r)
	for p in G.players:
		if p.alive and U.dist(self, p) < r * 0.8 + p.r * 0.5:
			if p.hurt(contact, self):
				var a2 := U.ang_to(self, p)
				p.vx += cos(a2) * 500; p.vy += sin(a2) * 500
