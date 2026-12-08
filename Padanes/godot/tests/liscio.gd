extends Node
# Arena del Re del Liscio: palco e orchestra. Uso: godot --path . res://tests/liscio.tscn  (salva shots/liscio*.png)
var f := 0
var G

func _ready() -> void:
	add_child(load("res://main.tscn").instantiate())

func _snap(name: String) -> void:
	get_viewport().get_texture().get_image().save_png("res://shots/%s.png" % name)
	print("SHOT ", name)

func _process(_d: float) -> void:
	G = get_node("/root/G")
	f += 1
	if f == 5:
		G.players = [Player.new(0, "kb")]
		G.start_run()
	if f == 20:
		var zi := -1
		for i in D.ZONES.size():
			if D.ZONES[i].id == "sagra": zi = i
		G.run.zone = zi; G.run.room = G.ROOMS_PER_ZONE - 1
		G.enter_room()
		var n := 0
		for o in G.room.props:
			if o.type in ["palco", "musico"]: n += 1
		print("PALCO props ", n)
	if G.players.size() > 0: G.players[0].hp = G.players[0].maxHp
	if f > 60 and f < 300: G.players[0].x = 520; G.players[0].y = 330
	if f == 260: _snap("liscio")
	if f == 270: G.view.debug_zoom = 1.8
	if f == 278: _snap("liscio_wide")
	if f == 280: G.view.debug_zoom = 0.55
	if f == 290: _snap("liscio_close")
	if f == 300:
		print("BOSS ", G.boss != null)
		get_tree().quit()
