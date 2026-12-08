extends Node
# Colpi caricati di tutte le armi, con due istantanee ciascuno.
# Uso: godot --path . --resolution 1600x900 res://tests/charged.tscn
var f := 0
var G
var P
const STEP := 46

func _ready() -> void:
	add_child(load("res://main.tscn").instantiate())

func _snap(name: String) -> void:
	get_viewport().get_texture().get_image().save_png("res://shots/%s.png" % name)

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
	G.view.debug_zoom = 0.8
	if (f - 250) % STEP < 4: G.cam.x = P.x; G.cam.y = P.y
	for e in G.enemies: e.hp = maxf(e.hp, 80.0)
	var k := (f - 250) / STEP
	var ph := (f - 250) % STEP
	var nm: int = D.WEAPONS.melee.size()
	var nr: int = D.WEAPONS.ranged.size()
	if k >= nm + nr:
		print("DONE FPS ", Engine.get_frames_per_second()); get_tree().quit(); return
	var melee: bool = k < nm
	var w: Dictionary = D.WEAPONS.melee[k] if melee else D.WEAPONS.ranged[k - nm]
	if ph == 0:
		P.x = (G.room.x0 + G.room.x1) / 2; P.y = (G.room.y0 + G.room.y1) / 2 + 100; P.vx = 0; P.vy = 0
		P.swing = null; P.lunge = 0
		if melee: P.meleeIdx = k
		else: P.rangedIdx = k - nm
		P.hand = "melee" if melee else "ranged"; P.swapT = 0.0
		var i := 0
		var dir := Vector2(cos(P.aim), sin(P.aim))
		for e in G.enemies:
			var q: Vector2 = Vector2(P.x, P.y) + dir * (170 + (i % 3) * 80) + Vector2(-dir.y, dir.x) * ((i / 3) * 70 - 35)
			e.x = q.x; e.y = q.y; i += 1
	if ph == 4:
		if melee: P.charged_swing()
		else: P.charged_shot()
	if ph == 10: _snap("k_%s_a" % w.id)
	if ph == 22: _snap("k_%s_b" % w.id)
