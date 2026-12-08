class_name Proj
extends Ent
# Proiettili (porting di class Proj)
var dmg := 10.0
var life := 2.0
var kind := "bullet"
var color = "#fff"
var pierce := 0
var t := 0.0
var hit := {}
var trail: Array = []
var owner = null
var explode = null
var poison := 0.0
var noWall := false
var homing := 0.0
var charged := false
var boomerang = null
var bleed := false
var boomed := false
var slowHit := 0.0
var knock := -1.0

func _init(o: Dictionary) -> void:
	r = 6; z = 22
	for k in o:
		if k in self: set(k, o[k])

func update(dt: float) -> void:
	t += dt; life -= dt
	if boomerang != null:
		if t > 0.55:
			var a := U.ang_to(self, boomerang)
			vx = lerpf(vx, cos(a) * 750, 0.1); vy = lerpf(vy, sin(a) * 750, 0.1)
			if U.dist(self, boomerang) < 40 and t > 0.8: dead = true
		else:
			vx *= exp(-1.5 * dt); vy *= exp(-1.5 * dt)
		if boomerang.dead: dead = true
	if homing > 0 and team == "player":
		var best = null
		var bd := 480.0
		for e in G.hittables():
			if hit.has(e): continue
			var d := U.dist(self, e)
			if d < bd:
				bd = d; best = e
		if best != null:
			var sp := U.hyp(vx, vy)
			var cur := atan2(vy, vx)
			var na := cur + clampf(angle_difference(cur, U.ang_to(self, best)), -homing * dt, homing * dt)
			vx = cos(na) * sp; vy = sin(na) * sp
	x += vx * dt; y += vy * dt
	trail.append(Vector2(x, y))   # la quota la mette chi disegna (z)
	if trail.size() > (16 if charged else 10): trail.pop_front()
	if charged and randf() < dt * 60: FX.add({x = x + randf_range(-8, 8), y = y + randf_range(-8, 8), z = z, vx = randf_range(-60, 60) - vx * 0.1, vy = randf_range(-60, 60) - vy * 0.1, life = randf_range(0.25, 0.45), size = randf_range(2, 5), color = color, type = "spark"})
	if life <= 0: dead = true
	var R = G.room
	if team == "player":
		for b in G.breakables():
			if hit.has(b) or U.dist(self, b) > r + b.r: continue
			hit[b] = true; G.damage_prop(b.prop, dmg, atan2(vy, vx), owner)
			if explode != null and not charged:
				dead = true; return
			pierce -= 1
			if pierce < 0:
				dead = true; FX.burst_z(z, x, y, 5, color, 160, 0.25, 3, {type = "spark"}); return
	if not noWall:
		if x < R.x0 or x > R.x1 or y < R.y0 - 20 or y > R.y1 or U.point_in_obstacle(x, y, R.obstacles, true) != null:
			dead = true; FX.burst_z(z, x, y, 5, color, 160, 0.25, 3, {type = "spark"})
	elif x < R.x0 - 200 or x > R.x1 + 200: dead = true
	if dead: return
	if team == "player":
		for e in G.hittables():
			if hit.has(e): continue
			if U.dist(self, e) < r + e.r:
				hit[e] = true
				G.damage_enemy(e, dmg, owner, {ang = atan2(vy, vx), knock = knock if knock >= 0.0 else (60.0 if kind == "pellet" or kind == "acidp" else 140.0), ranged = true, poison = poison, slow = slowHit})
				FX.burst_z(z, x, y, 6, color, 200, 0.25, 3, {type = "spark"})
				pierce -= 1
				if pierce < 0:
					dead = true; return
	else:
		for p in G.players:
			if not p.alive or hit.has(p): continue
			if U.dist(p, self) < r + p.r * 0.55:
				hit[p] = true
				if p.hurt(dmg, null, {proj = kind}) and pierce <= 0:
					dead = true; return
