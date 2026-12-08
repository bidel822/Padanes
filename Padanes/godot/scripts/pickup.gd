class_name Pickup
extends Ent
# Raccoglibili (porting di class Pickup)
var type := ""
var val := 1.0
var t := 0.0

func _init(ty: String, px: float, py: float, v := 1.0) -> void:
	type = ty; x = px; y = py; val = v
	vx = randf_range(-160, 160); vy = randf_range(-160, 160)
	r = 8 if ty == "coin" else (11 if ty == "cura" else 26)

func still() -> Pickup:
	vx = 0; vy = 0
	return self

func update(dt: float) -> void:
	t += dt
	var k := exp(-5 * dt)
	vx *= k; vy *= k; x += vx * dt; y += vy * dt
	if type == "coin":
		var best = null
		var bd := 1e9
		for p in G.players:
			if p.alive:
				var d := U.dist(p, self)
				if d < bd:
					bd = d; best = p
		if best != null and (bd < 170 or G.roomCleared) and t > 0.4:
			var a := U.ang_to(self, best)
			var s := 900.0 if G.roomCleared else 520.0
			x += cos(a) * s * dt; y += sin(a) * s * dt
		if best != null and bd < best.r + 10:
			dead = true; G.add_besi(val); Sfx.play("coin"); FXS.play("besi", x, y, {scale = 0.45, speed = 1.5}); FX.burst_z(10, x, y, 4, "#ffd23a", 120, 0.3, 3)
	elif type == "cura":
		var best2 = null
		var bd2 := 1e9
		for p in G.players:
			if p.alive and p.hp < p.maxHp:
				var d2 := U.dist(p, self)
				if d2 < bd2:
					bd2 = d2; best2 = p
		if best2 != null and bd2 < 150 and t > 0.4:
			var a2 := U.ang_to(self, best2)
			x += cos(a2) * 420 * dt; y += sin(a2) * 420 * dt
		if best2 != null and bd2 < best2.r + r:
			dead = true; best2.heal(val); Sfx.play("heal"); FX.burst_z(10, x, y, 8, "#ff7a8a", 160, 0.4, 3)
	else:
		for p in G.players:
			if p.alive and U.dist(p, self) < p.r + r:
				G.collect_reward(self, p); break
