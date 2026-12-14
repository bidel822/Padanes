extends Node
# Personaggi del primo livello in gioco: hub (giocatore a viso scoperto e NPC), poi tutti i nemici del
# quartiere residenziale e il Super-Poliziotto in primo piano.
# Uso: godot --path . --resolution 1600x900 res://tests/livello1.tscn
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
	if f == 60: _snap("l1_hub")
	if f == 70: G.start_run()
	if f < 160 or G.mode != "run": return
	if G.menu != null and G.menu.type == "boon": G.pick_boon(G.menu.choices[0])
	P.hp = P.maxHp; P.inv = 1.0
	if f == 160:
		for e in G.enemies.duplicate(): e.hp = 0
		var cx: float = (G.room.x0 + G.room.x1) / 2
		var cy: float = (G.room.y0 + G.room.y1) / 2
		P.x = cx; P.y = cy + 180
		var kinds := ["ciabattone", "cane", "postino", "giardiniere", "cane"]
		for i in kinds.size(): G.spawn_enemy(kinds[i], cx - 260 + i * 120, cy - 40 + (i % 2) * 80)
		G.boss = Boss.new("poliziotto", cx + 60, cy - 200)
	G.view.debug_zoom = 0.55
	G.cam.x = P.x; G.cam.y = P.y - 140
	for e in G.enemies: e.hp = maxf(e.hp, 80.0)
	if G.boss: G.boss.hp = maxf(G.boss.hp, 300.0)
	if f == 215: _snap("l1_a")
	if f == 245: _snap("l1_b")
	if f == 290: _snap("l1_c")
	if f == 300: print("FPS ", Engine.get_frames_per_second()); get_tree().quit()
