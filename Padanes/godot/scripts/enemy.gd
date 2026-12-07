class_name Enemy
extends Ent
# Nemici (porting di class Enemy + AI di js/entities.js)
var type := ""
var ai := ""
var dmg := 0.0
var spd := 0.0
var cd := 0.0
var seed := 0.0
var strafe := 1.0
var orbit := 0.0
var avoidT := 0.0; var avoidSide := 0.0; var avoidAng := 0.0
var striking := 0.0
var cAng := 0.0; var hitSet := {}; var charging := false
var castAng := 0.0; var cast := false; var castHz = null
var fuse := 0.0; var noReward := false
var jx := 0.0; var jy := 0.0; var sx := 0.0; var sy := 0.0
var spinning := false; var hitT := 0.0
var aimA := 0.0; var laser = null
var drop := 0.0

func _init(t: String, px: float, py: float, lvl := 0.0) -> void:
	var d: Dictionary = D.ENEMIES[t]
	type = t; def = d; x = px; y = py; r = d.r; ai = d.ai; look = d.look; flying = d.get("flying", false)
	var m := 1 + lvl * 0.13
	maxHp = roundf(d.hp * m * D.DIFF.hp * (1.35 if G.players.size() > 1 else 1.0)); hp = maxHp
	dmg = d.dmg * (1 + lvl * 0.08); spd = d.spd * (1 + lvl * 0.015)
	state = "spawn"; st = 0.7; cd = randf_range(0.6, 1.6); face = 0; walk = randf_range(0, 6); seed = randf_range(0, 100)
	strafe = 1.0 if randf() < 0.5 else -1.0; orbit = randf_range(0, TAU)

func update(dt: float) -> void:
	flash = maxf(0, flash - dt); squash *= exp(-10 * dt)
	if state == "spawn":
		st -= dt
		if st <= 0: state = "move"
		return
	if burnT > 0:
		burnT -= dt; hp -= burnDps * dt
		if randf() < 0.3:
			var c = U.pick(["#ff2a3a", "#c0101a"]) if bleeding else (U.pick(["#5aff8a", "#b0ff6a"]) if poisoned else U.pick(["#ff8a2a", "#ffcf4a"]))
			FX.add({x = x + randf_range(-10, 10), y = y - randf_range(10, 40), vy = -60.0, life = 0.4, size = 4.0, color = c})
		if hp <= 0:
			G.kill_enemy(self, burnSrc); return
	cd -= dt; st -= dt
	if slowT > 0:
		slowT -= dt
		if randf() < 0.15: FX.add({x = x + randf_range(-12, 12), y = y - randf_range(10, 40), vy = 20.0, life = 0.5, size = 3.0, color = "#bfe8ff"})
	var t = G.nearest_player(self)
	var k := exp(-8 * dt)
	x += kx * dt; y += ky * dt; kx *= k; ky *= k
	windup = false; moving = false
	if stunT > 0:
		stunT -= dt; squash = sin(G.time * 18 + seed) * 0.18; face += dt * 6
		if randf() < dt * 3: FX.text(x, y - 60, U.pick(["♪", "♫"]), "#ff8ae0", 18)
	elif t != null: call("ai_" + ai, dt, t)
	if moving: walk += dt * 9
	if not flying and not air:
		_hitWall = false; U.collide_circle_obstacles(self, G.room.obstacles)
	var R = G.room
	x = clampf(x, R.x0 + r, R.x1 - r); y = clampf(y, R.y0 + r, R.y1 - r)

func _blocked(an: float, lk: float) -> bool:
	return U.point_in_obstacle(x + cos(an) * lk, y + sin(an) * lk, G.room.obstacles) != null

func move_to(tx: float, ty: float, s: float, dt: float) -> void:
	var a := atan2(ty - y, tx - x)
	if not flying and not air:
		var lk := r + 34
		if _blocked(a, lk):
			if avoidT > 0: a += avoidSide * avoidAng
			else:
				for step in [0.5, 0.9, 1.3, 1.8, 2.4]:
					if not _blocked(a + step * strafe, lk):
						avoidSide = strafe; avoidAng = step; break
					if not _blocked(a - step * strafe, lk):
						avoidSide = -strafe; avoidAng = step; break
				avoidT = 0.6; a += (avoidSide if avoidSide != 0 else 1.0) * (avoidAng if avoidAng != 0 else 1.0)
		avoidT -= dt
	if slowT > 0: s *= 1 - slow
	x += cos(a) * s * dt; y += sin(a) * s * dt; face = a; moving = true

func _hit_players(rng: float) -> void:
	for p in G.players:
		if p.alive and U.dist(self, p) < rng: p.hurt(dmg, self)

func ai_chaser(dt: float, t) -> void:
	var d := U.dist(self, t)
	var reach: float = r + t.r + 26
	if state == "move":
		move_to(t.x, t.y, spd, dt)
		if d < reach and cd <= 0:
			state = "wind"; st = 0.4
	elif state == "wind":
		windup = true; face = U.ang_to(self, t)
		if st <= 0:
			state = "recover"; st = 0.35; cd = randf_range(0.9, 1.3); striking = 0.2; squash = -0.2
			x += cos(face) * 14; y += sin(face) * 14
			_hit_players(reach + 18)
	elif state == "recover":
		if st <= 0: state = "move"
	striking = maxf(0, striking - dt)

func ai_charger(dt: float, t) -> void:
	var d := U.dist(self, t)
	if state == "move":
		if d > 280: move_to(t.x, t.y, spd, dt)
		else: face = U.ang_to(self, t)
		if cd <= 0 and d < 420:
			state = "wind"; st = 0.6; cAng = U.ang_to(self, t)
			G.add_hazard(Hazard.new({type = "line", x = x, y = y, ang = cAng, len = def.chargeSpd * 0.5, w = r * 2, delay = 0.6, dmg = 0, tele = true, follow = self}))
	elif state == "wind":
		windup = true; squash = 0.12; face = cAng
		if st <= 0:
			state = "charge"; st = 0.5; hitSet = {}; charging = true
	elif state == "charge":
		x += cos(cAng) * def.chargeSpd * dt; y += sin(cAng) * def.chargeSpd * dt; moving = true
		if randf() < 0.5: FX.add({x = x, y = y, vx = randf_range(-30, 30), vy = randf_range(-30, 0), life = 0.4, size = 8.0, type = "smoke", color = "#a89a80", add = false})
		for p in G.players:
			if p.alive and not hitSet.has(p) and U.dist(self, p) < r + p.r + 4:
				hitSet[p] = true; p.hurt(dmg, self)
		if st <= 0 or _hitWall:
			state = "recover"; st = 0.7; cd = randf_range(1.4, 2.4); charging = false
			if _hitWall:
				FX.kick(4); squash = 0.3
	elif state == "recover":
		if st <= 0: state = "move"

func _keep_range(dt: float, t, far: float, near: float, a: float, slowk := 0.6, back := 50.0) -> void:
	var d := U.dist(self, t)
	if d > far: move_to(t.x, t.y, spd, dt)
	elif d < near: move_to(x - cos(a) * back, y - sin(a) * back, spd, dt)
	else:
		move_to(x + cos(a + strafe * 1.57) * 50, y + sin(a + strafe * 1.57) * 50, spd * slowk, dt)
		if randf() < dt * 0.4: strafe *= -1

func ai_fisher(dt: float, t) -> void:
	var d := U.dist(self, t)
	if state == "move":
		var a := U.ang_to(self, t)
		_keep_range(dt, t, 430, 250, a)
		face = a
		if cd <= 0 and d < 560:
			state = "wind"; st = 0.75; castAng = a; cast = d < 480 and randf() < 0.6
			if cast: castHz = G.add_hazard(Hazard.new({type = "line", x = x, y = y - 30, ang = a, len = 520, w = 26, delay = 0.75, dmg = 0, tele = true, color = "#c8e8ff"}))
	elif state == "wind":
		windup = true; face = castAng
		if st <= 0:
			state = "recover"; st = 0.5; cd = def.shot.cd * randf_range(0.85, 1.25); squash = -0.15
			if cast:
				G.add_hazard(Hazard.new({type = "line", kind = "lenza", x = x, y = y - 30, ang = castAng, len = 520, w = 26, delay = 0, dur = 0.15, dmg = dmg, color = "#e8f4ff", pull = self}))
				G.add_proj(Proj.new({x = x, y = y - 8, vx = cos(castAng) * 1300, vy = sin(castAng) * 1300, r = 8, dmg = 0, team = "enemy", life = 0.4, kind = "hook", color = "#c8d8e8", z = 22, pierce = 99}))
				Sfx.play("swing")
			else:
				G.enemy_shot(x, y - 30, U.ang_to(self, t), 380, dmg, {kind = "fish", color = U.pick(D.FISH_COLS), r = 11})
				Sfx.play("eshoot")
	elif state == "recover":
		if st <= 0: state = "move"

func ai_shooter(dt: float, t) -> void:
	var d := U.dist(self, t)
	var sh: Dictionary = def.shot
	if state == "move":
		var a := U.ang_to(self, t)
		_keep_range(dt, t, 400, 230, a)
		face = a
		if cd <= 0 and d < 620:
			state = "wind"; st = 0.5
	elif state == "wind":
		windup = true; face = U.ang_to(self, t)
		if st <= 0:
			state = "recover"; st = 0.3; cd = sh.cd * randf_range(0.85, 1.2); squash = -0.15
			if sh.get("lob", false): G.lob(x, y - 30, t.x, t.y, 0.9, 50, dmg, sh.kind, sh.color)
			else:
				var base := U.ang_to(self, t)
				var n: int = sh.n
				for i in n:
					var a2: float = base + ((float(i) / (n - 1) - 0.5) * sh.spread if n > 1 else 0.0)
					G.enemy_shot(x, y - 24, a2, sh.spd, dmg, {kind = sh.kind, color = sh.color})
			Sfx.play("eshoot")
	elif state == "recover":
		if st <= 0: state = "move"

func ai_flyer(dt: float, t) -> void:
	orbit += dt * 1.2 * strafe
	var tx: float = t.x + cos(orbit) * 210
	var ty: float = t.y + sin(orbit) * 160
	move_to(tx + sin(G.time * 5 + seed) * 40, ty, spd, dt); face = U.ang_to(self, t)
	if cd <= 0 and state == "move":
		state = "wind"; st = 0.45
	if state == "wind":
		windup = true
		if st <= 0:
			state = "move"; cd = def.shot.cd * randf_range(0.8, 1.3)
			G.enemy_shot(x, y - 30, atan2(t.y - 20 - (y - 30), t.x - x), def.shot.spd, dmg, {kind = def.shot.kind, color = def.shot.color}); Sfx.play("eshoot")

func ai_bomber(dt: float, t) -> void:
	var d := U.dist(self, t)
	if state == "move":
		move_to(t.x + sin(G.time * 3 + seed) * 30, t.y, spd, dt)
		if d < r + t.r + 50:
			state = "fuse"; fuse = 0.85; Sfx.play("tele")
			G.add_hazard(Hazard.new({type = "circle", x = x, y = y, r = 80, delay = 0.85, dmg = 0, tele = true, follow = self}))
	elif state == "fuse":
		fuse -= dt; windup = true
		if fuse <= 0:
			G.add_hazard(Hazard.new({type = "circle", kind = "bomb", x = x, y = y, r = 80, delay = 0, dmg = dmg, color = "#ffd21a" if look.kind == "duck" else "#ff4f8a"}))
			noReward = false; G.kill_enemy(self, null, true)

func ai_jumper(dt: float, t) -> void:
	if state == "move":
		move_to(t.x, t.y, spd, dt)
		if cd <= 0 and U.dist(self, t) < 460:
			state = "crouch"; st = 0.5; jx = t.x + t.vx * 0.3; jy = t.y + t.vy * 0.3
			var R = G.room
			jx = clampf(jx, R.x0 + 40, R.x1 - 40); jy = clampf(jy, R.y0 + 40, R.y1 - 40)
			G.add_hazard(Hazard.new({type = "circle", kind = "jump", x = jx, y = jy, r = 72, delay = 1.1, dmg = dmg, color = "#ff8a3a"}))
	elif state == "crouch":
		windup = true; squash = 0.25
		if st <= 0:
			state = "air"; st = 0.6; air = true; sx = x; sy = y
	elif state == "air":
		var p := 1 - st / 0.6
		x = lerpf(sx, jx, p); y = lerpf(sy, jy, p); z = sin(p * PI) * 120
		if st <= 0:
			air = false; z = 0; state = "recover"; st = 0.6; cd = randf_range(1.6, 2.6); squash = -0.3
			FX.kick(6); FX.burst(x, y, 14, "#bba", 220, 0.5, 6, {type = "smoke", add = false})
	elif state == "recover":
		if st <= 0: state = "move"

func ai_spinner(dt: float, t) -> void:
	var d := U.dist(self, t)
	if state == "move":
		move_to(t.x, t.y, spd, dt)
		if d < 170 and cd <= 0:
			state = "wind"; st = 0.55
			G.add_hazard(Hazard.new({type = "circle", x = x, y = y, r = 82, delay = 0.55, dmg = 0, tele = true, follow = self, color = "#9aff4a"})); Sfx.play("tele")
	elif state == "wind":
		windup = true; squash = 0.15; face = U.ang_to(self, t)
	elif state == "spin":
		spinning = true; face += dt * 22
		var a := U.ang_to(self, t)
		var sl := (1 - slow) if slowT > 0 else 1.0
		x += cos(a) * spd * 0.85 * dt * sl; y += sin(a) * spd * 0.85 * dt * sl; moving = true
		hitT -= dt
		if hitT <= 0:
			for p in G.players:
				if p.alive and U.dist(self, p) < 82 + p.r * 0.3:
					p.hurt(dmg, self); hitT = 0.45
		if randf() < 0.6: FX.add({x = x + randf_range(-60, 60), y = y + randf_range(-30, 10), vx = randf_range(-200, 200), vy = randf_range(-200, -40), life = 0.4, size = 3.0, color = U.pick(["#5aa83a", "#8ad04a"]), add = false, grav = 500.0})
		if st <= 0:
			spinning = false; state = "recover"; st = 0.9; cd = randf_range(2.2, 3)
	elif state == "recover":
		windup = false
		if st <= 0: state = "move"
	if state == "wind" and st <= 0:
		state = "spin"; st = 1.5; Sfx.play("saw")

func ai_sniper(dt: float, t) -> void:
	var d := U.dist(self, t)
	var sh: Dictionary = def.shot
	var a := U.ang_to(self, t)
	if state == "move":
		_keep_range(dt, t, 620, 380, a, 0.5, 60)
		face = a
		if cd <= 0 and d < 950:
			state = "aim"; st = 1.05; aimA = atan2(t.y - 20 - (y - 30), t.x - x)
			laser = G.add_hazard(Hazard.new({type = "line", x = x, y = y - 30, ang = aimA, len = 1500, w = 10, delay = 1.05, dmg = 0, tele = true, color = "#ff2a2a"}))
	elif state == "aim":
		windup = true
		if st > 0.35: aimA += angle_difference(aimA, atan2(t.y - 20 - (y - 30), t.x - x)) * minf(1, dt * 6)
		face = aimA
		if laser != null:
			laser.x = x; laser.y = y - 30; laser.ang = aimA
		if st <= 0:
			state = "recover"; st = 0.5; cd = sh.cd * randf_range(0.85, 1.2); squash = -0.2; kx -= cos(aimA) * 160; ky -= sin(aimA) * 160
			G.enemy_shot(x + cos(aimA) * 30, y - 30 + sin(aimA) * 30 - 22, aimA, sh.spd, dmg, {kind = "bullet", color = sh.color, r = 7}); Sfx.play("shotgun"); FX.kick(3)
	elif state == "recover":
		if st <= 0: state = "move"

func ai_brute(dt: float, t) -> void:
	var d := U.dist(self, t)
	if state == "move":
		move_to(t.x, t.y, spd, dt)
		if d < 175 and cd <= 0:
			state = "wind"; st = 1.0; face = U.ang_to(self, t)
			G.add_hazard(Hazard.new({type = "circle", x = x + cos(face) * 60, y = y + sin(face) * 60, r = 95, delay = 1.0, dmg = dmg, color = "#ff4a4a"})); Sfx.play("tele")
	elif state == "wind":
		windup = true; squash = 0.18
		if st <= 0:
			state = "recover"; st = 1.0; cd = randf_range(2.0, 2.6); striking = 0.3; squash = -0.3
	elif state == "recover":
		if st <= 0: state = "move"
	striking = maxf(0, striking - dt)

func ai_trailer(dt: float, t) -> void:
	orbit += dt * 0.8 * strafe
	var tx: float = t.x + cos(orbit) * 90
	var ty: float = t.y + sin(orbit) * 70
	move_to(tx + sin(G.time * 2 + seed) * 40, ty, spd, dt)
	drop -= dt
	if drop <= 0:
		drop = 0.75
		G.add_hazard(Hazard.new({type = "circle", kind = "puddle", x = x, y = y, r = 42, delay = 0.35, dur = 3.2, tick = 0.6, dmg = roundf(dmg * 0.6), color = "#c86aff"}))
	if cd <= 0 and U.dist(self, t) < r + t.r + 6:
		t.hurt(dmg, self); cd = 1.0

func ai_swarm(dt: float, t) -> void:
	var a := U.ang_to(self, t) + sin(G.time * 6 + seed) * 0.7
	x += cos(a) * spd * dt; y += sin(a) * spd * dt; face = a; moving = true
	if cd <= 0 and U.dist(self, t) < r + t.r + 4:
		t.hurt(dmg, self); cd = 0.9; kx = -cos(a) * 350; ky = -sin(a) * 350
