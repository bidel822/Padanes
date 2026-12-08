extends Node
# Cambio d'arma con i tasti veri: K (distanza) con la mischia in mano, poi J (mischia). Stampa i tempi.
# Uso: godot --headless --path . res://tests/swap.tscn
var f := 0
var G
var P
var tK := -1.0
var tJ := -1.0
var shots0 := 0.0

func _ready() -> void:
	add_child(load("res://main.tscn").instantiate())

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
	P.hp = P.maxHp
	match f:
		250:
			P.ammo = 9; P.rangedCd = 0.0; shots0 = P.lastShot
			Inp.keys["KeyK"] = true; Inp.kp["KeyK"] = true; tK = P.clock
			print("K premuto: in mano ", P.hand)
		254: Inp.keys.erase("KeyK")
		320:
			Inp.keys["KeyJ"] = true; Inp.kp["KeyJ"] = true; tJ = P.clock
			print("J premuto: in mano ", P.hand)
		324: Inp.keys.erase("KeyJ")
		400:
			print("FINE in mano ", P.hand); get_tree().quit()
	if tK >= 0 and P.lastShot > shots0 and P.lastShot >= tK:
		print("sparo dopo %.2f s (in mano %s)" % [P.lastShot - tK, P.hand]); tK = -1.0
	if tJ >= 0 and P.swing != null:
		print("fendente dopo %.2f s (in mano %s)" % [P.clock - tJ, P.hand]); tJ = -1.0
