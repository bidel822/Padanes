extends Node
# Prova automatica: titolo -> Villa Angeli -> spedizione, ripulendo le stanze e attraversando le porte.
# Uso: godot --headless --path . res://tests/smoke.tscn
var f := 0
var G
var rooms := 0
var shots := false

func _ready() -> void:
	shots = OS.get_cmdline_user_args().has("--shots")
	add_child(load("res://main.tscn").instantiate())

func _snap(name: String) -> void:
	if not shots: return
	var img := get_viewport().get_texture().get_image()
	img.save_png("res://shots/%s.png" % name)
	print("SHOT ", name)

func _process(_d: float) -> void:
	G = get_node("/root/G")
	f += 1
	if f == 5:
		G.players = [Player.new(0, "pad0" if OS.get_cmdline_user_args().has("--pad") else "kb")]
		print("PADS ", Input.get_connected_joypads(), " ", Inp.slots, " ", Inp.pad_names)
		G.enter_hub()
	if f == 40: G.view.debug_zoom = 2.1
	if f == 46: _snap("hub_wide")
	if f == 50: G.view.debug_zoom = 1.0
	if f == 60: _snap("hub")
	if f == 61 or f == 400: print("FPS ", Engine.get_frames_per_second())
	if f == 70:
		G.start_run()
	if f > 70 and G.mode == "run" and G.trans == null:
		if G.menu != null and G.menu.type == "boon":
			G.pick_boon(G.menu.choices[0])
		elif f % 40 == 0 and not G.enemies.is_empty():
			if rooms == 0 and f < 400: pass
			else:
				for e in G.enemies.duplicate(): G.damage_enemy(e, 9999.0, G.players[0])
		if G.boss != null and not G.boss.dead and f % 60 == 0:
			G.boss.hp = 1.0
		if f == 300: _snap("room1")
		# panoramica (facciate) e primo piano (modelli), poi di nuovo la vista normale
		if f == 320: G.view.debug_zoom = 2.1
		if f == 326: _snap("wide")
		if f == 330: G.view.debug_zoom = 0.42
		if f == 336: _snap("close")
		if f == 340: G.view.debug_zoom = 1.0
		if G.roomCleared and G.menu == null and G.pickups.is_empty() and f % 30 == 0 and not G.room.doors.is_empty():
			rooms += 1
			print("ROOM ", rooms, " ", G.room.kind, " ", G.room.zone.id if G.room.zone else "")
			if rooms == 3: _snap("room3")
			G.use_door(G.room.doors[0])
		elif G.roomCleared and not G.pickups.is_empty() and f % 30 == 0:
			for pk in G.pickups.duplicate():
				G.players[0].x = pk.x; G.players[0].y = pk.y
	if G.players.size() > 0: G.players[0].hp = G.players[0].maxHp
	if f > 3000 or rooms >= 9:
		print("END frames=", f, " rooms=", rooms, " mode=", G.mode)
		get_tree().quit()
