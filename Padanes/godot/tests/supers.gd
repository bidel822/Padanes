extends Node
# Super combinate (mischia + distanza): una coppia per ogni arma da mischia, due istantanee ciascuna
# (durante la mossa e subito dopo il finale dell'arma a distanza).
# Uso: godot --path . --resolution 1600x900 res://tests/supers.tscn
var f := 0
var G
var P
const PAIRS := [["badile", "cotechini"], ["forcone", "balestra"], ["falce", "tromba"], ["mestolo", "verderame"],
	["motosega", "doppietta"], ["remo", "lanciaforme"], ["mannaia", "sparachiodi"], ["spino", "fionda"], ["fisarmonica", "fionda"]]
var k := -1
var st := 0      # 0 = da preparare, 1 = in corso, 2 = finita
var t0 := 0

func _ready() -> void:
	add_child(load("res://main.tscn").instantiate())

func _snap(name: String) -> void:
	get_viewport().get_texture().get_image().save_png("res://shots/%s.png" % name)

func _idx(list: Array, id: String) -> int:
	for i in list.size():
		if list[i].id == id: return i
	return 0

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
	G.view.debug_zoom = 0.75
	G.cam.x = P.x; G.cam.y = P.y
	for e in G.enemies: e.hp = maxf(e.hp, 400.0)
	if st == 0:
		k += 1
		if k >= PAIRS.size():
			print("DONE FPS ", Engine.get_frames_per_second()); get_tree().quit(); return
		P.meleeIdx = _idx(D.WEAPONS.melee, PAIRS[k][0]); P.rangedIdx = _idx(D.WEAPONS.ranged, PAIRS[k][1])
		P.x = (G.room.x0 + G.room.x1) / 2; P.y = (G.room.y0 + G.room.y1) / 2 + 100; P.vx = 0; P.vy = 0
		P.swing = null; P.lunge = 0; P.aim = -PI / 2
		var i := 0
		for e in G.enemies:
			var a := i * TAU / maxf(1, G.enemies.size()) + 0.3
			e.x = P.x + cos(a) * (180 + (i % 3) * 90); e.y = P.y + sin(a) * (180 + (i % 3) * 90); i += 1
		P.superE = 1.0
		Supers.start_super(P)
		print(G.superBanner.name, "  |  ", G.superBanner.sub)
		st = 1; t0 = f
	elif st == 1:
		if f - t0 == 22: _snap("s_%s_%s_a" % PAIRS[k])
		if P.sup == null: st = 2; t0 = f
	elif st == 2:
		if f - t0 == 10: _snap("s_%s_%s_b" % PAIRS[k])
		if f - t0 >= 50:
			G.projs.clear(); G.hazards.clear()
			st = 0
