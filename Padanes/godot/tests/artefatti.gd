extends Node
# Prova a lungo ogni arma (colpi, caricati, finali, super, spari) e segnala trasformazioni non finite
# o enormi su armi, ossa, scia, particelle e pericoli: le cause delle "bande" che tagliano lo schermo.
# Uso: godot --path . --resolution 1280x720 res://tests/artefatti.tscn
const PER := 260
var f := 0
var G
var P
var bad := 0
var seen := {}

func _ready() -> void:
	add_child(load("res://main.tscn").instantiate())

func _snap(name: String) -> void:
	get_viewport().get_texture().get_image().save_png("res://shots/%s.png" % name)

func _flag(what: String, info) -> void:
	bad += 1
	if seen.has(what): return
	seen[what] = true
	print("BAD f=%d %s %s" % [f, what, str(info)])
	_snap("art_%d" % f)

func _xf_ok(x: Transform3D, maxs := 30.0) -> bool:
	if not x.is_finite(): return false
	var s := x.basis.get_scale()
	return absf(s.x) < maxs and absf(s.y) < maxs and absf(s.z) < maxs and absf(x.basis.determinant()) > 1e-9 and x.origin.length() < 1e5

func _check(tag: String) -> void:
	var v = G.view
	for id in v.weapons:
		var w: Node3D = v.weapons[id]
		if is_instance_valid(w) and w.is_inside_tree() and not _xf_ok(w.global_transform, 5.0):
			_flag(tag + " weapon " + str(w.get_meta("key", "")), w.global_transform)
	for id in v.actors:
		var a = v.actors[id]
		if not is_instance_valid(a): continue
		for n in a.joints:
			var j: Node3D = a.joints[n]
			if is_instance_valid(j) and not _xf_ok(j.global_transform, 10.0): _flag(tag + " joint " + n, j.global_transform)
	if v.trail_im != null and v.trail_im.get_surface_count() > 0:
		var bb: AABB = v.trail_im.get_aabb()
		if not bb.size.is_finite() or bb.size.length() > 12.0: _flag(tag + " trail", bb)
	for p in FX.parts:
		for k in ["x", "y", "vx", "vy"]:
			var q: float = p[k]
			if is_nan(q) or is_inf(q) or absf(q) > 1e6: _flag(tag + " fx " + str(p.type) + " " + k, p); break
	for h in G.hazards:
		for k in ["x", "y", "ang", "len", "r", "w"]:
			if h.get(k) == null: continue
			var q: float = h.get(k)
			if is_nan(q) or is_inf(q) or (k == "len" and q > 4000): _flag(tag + " hazard " + str(h.type) + " " + k, q)
	for d in G.decals:
		if is_nan(float(d.x)) or is_nan(float(d.y)) or is_nan(float(d.get("r", 0))): _flag(tag + " decal", d)

func _process(_d: float) -> void:
	G = get_node("/root/G")
	f += 1
	if f == 5:
		G.players = [Player.new(0, "kb")]
		P = G.players[0]
		G.enter_hub()
	if f == 30: G.start_run()
	if f < 250 or G.mode != "run": return
	if G.menu != null and G.menu.type == "boon": G.pick_boon(G.menu.choices[0])
	P.hp = P.maxHp
	Inp.mouse.last = -100000
	G.cam.x = P.x; G.cam.y = P.y
	for e in G.enemies: e.hp = maxf(e.hp, 400.0)
	var nm: int = D.WEAPONS.melee.size()
	var nr: int = D.WEAPONS.ranged.size()
	var k := (f - 250) / PER
	var ph := (f - 250) % PER
	if k >= nm + nr:
		print("DONE bad=%d FPS %d" % [bad, Engine.get_frames_per_second()]); get_tree().quit(); return
	var melee: bool = k < nm
	var wid: String = D.WEAPONS.melee[k].id if melee else D.WEAPONS.ranged[k - nm].id
	if ph == 0:
		print("-- ", wid)
		P.x = (G.room.x0 + G.room.x1) / 2; P.y = (G.room.y0 + G.room.y1) / 2; P.swing = null; P.lunge = 0
		if melee: P.meleeIdx = k
		else: P.rangedIdx = k - nm
		P.hand = "melee" if melee else "ranged"; P.swapT = 0.0
	# gira la mira e corre in cerchio intorno al centro
	P.aim = fmod(f * 0.05, TAU) - PI
	P.vx = cos(f * 0.03) * 120; P.vy = sin(f * 0.03) * 120
	if melee:
		if ph == 150 or ph == 200: P.charged_swing()
		elif ph == 225 and P.sup == null:
			P.superE = 1.0; Supers.start_super(P)
		elif ph < 150 and P.swing == null and P.atkCd <= 0: P.start_swing()
	else:
		if ph == 150 or ph == 200: P.rangedCd = 0; P.charged_shot()
		elif ph < 150: P.ammo = 20; P.rangedCd = 0; P.fire()
		elif ph == 225 and P.sup == null:
			P.superE = 1.0; Supers.start_super(P)
	_check(wid)
