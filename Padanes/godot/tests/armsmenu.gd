extends Node
# Pannello dell'armeria con la super della coppia di armi. Uso: godot --path . --resolution 1600x900 res://tests/armsmenu.tscn
var f := 0
func _ready() -> void: add_child(load("res://main.tscn").instantiate())
func _process(_d: float) -> void:
	var G = get_node("/root/G")
	f += 1
	if f == 5:
		G.players = [Player.new(0, "kb")]
		G.enter_hub()
	if f == 60:
		G.players[0].rangedIdx = 3
		G.menu = {type = "arms", kind = "melee", p = G.players[0], dev = "kb", sel = 4, ok = 0.0, err = 0.0, t = 0.0, hover = -1}
	if f == 90: get_viewport().get_texture().get_image().save_png("res://shots/armeria_super.png")
	if f == 95:
		G.menu = {type = "arms", kind = "ranged", p = G.players[0], dev = "kb", sel = 4, ok = 0.0, err = 0.0, t = 0.0, hover = -1}
	if f == 125: get_viewport().get_texture().get_image().save_png("res://shots/tiro_super.png"); get_tree().quit()
