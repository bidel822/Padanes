extends Node
# Primo piano dei postini zombi in gioco (quartiere residenziale): cammino, carica e colpo.
# Uso: godot --path . --resolution 1600x900 res://tests/postino.tscn
var f := 0
var G
var P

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
	if f < 120 or G.mode != "run": return
	if G.menu != null and G.menu.type == "boon": G.pick_boon(G.menu.choices[0])
	P.hp = P.maxHp; P.inv = 1.0
	if f == 120:
		for e in G.enemies.duplicate(): e.hp = 0
		var cx: float = (G.room.x0 + G.room.x1) / 2
		var cy: float = (G.room.y0 + G.room.y1) / 2
		P.x = cx; P.y = cy + 160
		for i in 4: G.spawn_enemy("postino", cx - 150 + i * 100, cy - 60 + (i % 2) * 70)
	G.view.debug_zoom = 0.45
	G.cam.x = P.x; G.cam.y = P.y - 120
	for e in G.enemies: e.hp = maxf(e.hp, 80.0)
	if f == 170: _snap("postino_a")
	if f == 200: _snap("postino_b")
	if f == 240: _snap("postino_c")
	if f == 245: get_tree().quit()
