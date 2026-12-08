extends Node
# Prova di combattimento con primi piani: camminata, fendenti, affondo, botta dall'alto, spari, zombi.
# Uso: godot --path . --resolution 1600x900 res://tests/combat.tscn
var f := 0
var G
var P

func _ready() -> void:
	add_child(load("res://main.tscn").instantiate())

func _snap(name: String) -> void:
	var img := get_viewport().get_texture().get_image()
	img.save_png("res://shots/%s.png" % name)
	print("SHOT ", name)

func _process(_d: float) -> void:
	G = get_node("/root/G")
	f += 1
	if f == 5:
		G.players = [Player.new(0, "kb")]
		P = G.players[0]
		G.enter_hub()
	if f == 30: G.start_run()
	if f < 60 or G.mode != "run": return
	if G.menu != null and G.menu.type == "boon": G.pick_boon(G.menu.choices[0])
	P.hp = P.maxHp
	G.view.debug_zoom = 0.5
	Inp.mouse.last = -100000
	if f == 265:
		P.x = (G.room.x0 + G.room.x1) / 2; P.y = (G.room.y0 + G.room.y1) / 2 + 120
		for e in G.enemies: e.x = P.x + 300; e.y = P.y - 300
	for e in G.enemies: e.hp = maxf(e.hp, 50.0)
	match f:
		270: Inp.keys["KeyD"] = true
		292: _snap("c_walk_a")
		297: _snap("c_walk_b")
		310: Inp.keys.erase("KeyD")
		320: P.meleeIdx = 0
		325: P.start_swing()
		328: _snap("c_slash_a")
		331: _snap("c_slash_b")
		350: P.meleeIdx = 1
		355: P.start_swing()
		358: _snap("c_thrust")
		375: P.meleeIdx = 3; P.combo = 1; P.comboT = 1.0
		380: P.start_swing()
		384: _snap("c_smash_a")
		389: _snap("c_smash_b")
		405: P.hand = "ranged"
		410: P.ammo = 20; P.fire()
		413: P.fire(); _snap("c_shoot_a")
		416: _snap("c_shoot_b")
		440: P.rangedIdx = 2; P.ammo = 10; P.rangedCd = 0; P.fire()
		443: _snap("c_shotgun")
		460: P.hand = "melee"; P.meleeIdx = 2; P.combo = 1; P.comboT = 1.0; P.start_swing()
		468: _snap("c_spin")
		530: _snap("c_enemies")
		545: _snap("c_enemies_b")
		560:
			print("FPS ", Engine.get_frames_per_second())
			get_tree().quit()
