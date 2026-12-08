class_name Hazard
extends Ent
# Pericoli telegrafati: cerchi, linee, anelli, raggi (porting di class Hazard)
var type := "circle"
var kind := ""
var delay := 0.8
var dur := 0.12
var dmg := 10.0
var color = "#ff3a3a"
var t := 0.0
var w := 40.0
var len := 400.0
var ang := 0.0
var spd := 0.0
var maxR := 0.0
var tele := false
var follow = null
var rot := 0.0
var tick := 0.0
var owner = null
var knock = null
var pull = null
var laser := false
var hit := {}
var fired := false
var bleed := false
var poison := 0.0

func _init(o: Dictionary) -> void:
	team = "enemy"; r = 60
	for k in o:
		if k == "slow": slow = o[k]
		elif k in self: set(k, o[k])

var active: bool:
	get: return t >= delay

func update(dt: float) -> void:
	t += dt
	if follow != null and not active:
		if follow.dead:
			dead = true; return
		x = follow.x; y = follow.y
		if type == "line" and follow is Enemy: ang = follow.cAng
	if rot != 0 and active: ang += rot * dt
	if type == "ring" and active: r = (t - delay) * spd
	if active and not fired:
		fired = true
		if not tele:
			if type == "circle":
				FX.ring(x, y, r, color, 0.35, 8)
				if kind != "ink" and kind != "puddle":
					var splash: bool = (G.room != null and G.room.zone != null and G.room.zone.id == "piscina") or kind == "fishrain"
					FXS.play("splash" if splash else "explosion", x, y, {add = false, scale = maxf(0.45, r / 95), speed = 2.2})
					FX.shock(x, y, r * 3.2, 0.35 if team == "player" else 0.7, 0.45)
					FX.burst(x, y, 18, color, r * 4, 0.45, 5); FX.burst(x, y, 8, "#8a7a6a", 140, 0.7, 14, {type = "smoke", add = false})
					FX.kick(3 if team == "player" else 7); Sfx.play("boom")
			elif type == "line" and rot == 0:
				for i in 14:
					var d := len * i / 14.0
					FX.burst(x + cos(ang) * d, y + sin(ang) * d, 2, color, 160, 0.35, 5)
				FX.kick(5); Sfx.play("laser" if laser else "boom")
	if active and not tele and dmg > 0:
		var targets: Array = G.targets() if team == "player" else G.players.filter(func(p): return p.alive)
		for tg in targets:
			if hit.has(tg) and (tick <= 0 or t - hit[tg] < tick): continue
			if touches(tg):
				hit[tg] = t
				if team == "player" and tg.prop != null: G.damage_prop(tg.prop, dmg, U.ang_to(self, tg), owner)
				elif team == "player": G.damage_enemy(tg, dmg, owner, {ang = U.ang_to(self, tg), knock = knock if knock != null else 260, noCrit = true, slow = slow, poison = poison, bleed = bleed})
				elif tg.hurt(dmg, null, {haz = kind}) and pull != null and not pull.dead:
					tg.yank = {x = pull.x, y = pull.y, t = 0.32}; FX.text(tg.x, tg.y - 80, "AGGANCIATO!", "#c8e8ff", 20)
	var lifeT := delay + maxR / spd if type == "ring" else delay + dur + 0.25
	if t >= lifeT: dead = true

func touches(p) -> bool:
	if type == "circle": return U.dist(self, p) < r + p.r * 0.3
	if type == "ring": return absf(U.dist(self, p) - r) < w / 2 + p.r * 0.3
	if type == "line":
		if t > delay + dur: return false
		var dx: float = p.x - x
		var dy: float = p.y - y
		var c := cos(ang); var s := sin(ang)
		var along := dx * c + dy * s
		var perp := absf(-dx * s + dy * c)
		return along > -p.r * 0.5 and along < len + p.r * 0.5 and perp < w / 2 + p.r * 0.35
	return false
