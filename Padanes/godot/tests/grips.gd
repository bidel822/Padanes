extends Node
# Impugnature e cambio d'arma da vicino: per ogni arma da mischia (con una a distanza) quattro istantanee:
# in mano a riposo, a metà cambio, arma a distanza in mira, corsa con l'arma a distanza.
# Uso: godot --path . --resolution 1600x900 res://tests/grips.tscn [-- solo=badile]
var f := 0
var G
var P
var k := -1
var t0 := 0
const L := 70
var solo := ""
var home := Vector2.INF

func _ready() -> void:
	add_child(load("res://main.tscn").instantiate())
	for a in OS.get_cmdline_user_args():
		if a.begins_with("solo="): solo = a.substr(5)

func _snap(name: String) -> void:
	get_viewport().get_texture().get_image().save_png("res://shots/g_%s.png" % name)

func _process(_d: float) -> void:
	G = get_node("/root/G")
	f += 1
	if f == 5:
		G.players = [Player.new(0, "kb")]
		P = G.players[0]
		G.enter_hub()
	if f == 30: G.start_run()
	if f < 240 or G.mode != "run": return
	if G.menu != null and G.menu.type == "boon": G.pick_boon(G.menu.choices[0])
	P.hp = P.maxHp; P.inv = 0.0
	Inp.mouse.last = -100000
	G.view.debug_zoom = 0.28
	for e in G.enemies: e.x = P.x + 900; e.y = P.y + 900; e.hp = maxf(e.hp, 999.0)
	if home == Vector2.INF: home = Vector2(P.x, P.y)
	var ph := f - t0
	if k < 0 or ph >= L:
		k += 1; t0 = f; ph = 0
		var nm: int = D.WEAPONS.melee.size()
		while k < nm and solo != "" and D.WEAPONS.melee[k].id != solo: k += 1
		if k >= nm:
			print("DONE"); get_tree().quit(); return
		P.meleeIdx = k; P.rangedIdx = k % D.WEAPONS.ranged.size()
		P.hand = "melee"; P.swapT = 0.0; P.swing = null; P.chg = null
		P.x = home.x; P.y = home.y; P.vx = 0; P.vy = 0
		P.aim = 0.0
	G.cam.x = P.x; G.cam.y = P.y
	var id: String = P.melee.id
	match ph:
		14: _snap(id + "_1mano")
		16: P.swapTo = "ranged"; P.swapT = Player.SWAP
		20: _snap(id + "_2riponi")
		27: _snap(id + "_3prendi")
		40: P.ammo = 9; P.rangedCd = 0; P.fire()
		43: _snap(id + "_4mira")
		50: Inp.keys["KeyD"] = true
		62: _snap(id + "_5corsa")
		64: Inp.keys.erase("KeyD")
