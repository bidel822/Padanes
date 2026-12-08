extends Node3D
# Anteprima dei modelli GLB da quattro lati (fronte, fianco destro, retro, tre quarti).
# Uso: godot --path . --resolution 1600x700 res://tests/modelli.tscn -- vigile postino ...
# Salva shots/m_<chiave>.png
var keys: Array = []
var f := 0
var cur: Node3D
var cam: Camera3D

func _ready() -> void:
	keys = OS.get_cmdline_user_args().duplicate()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR; env.background_color = Color(0.32, 0.33, 0.36)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.ambient_light_color = Color(0.75, 0.75, 0.8); env.ambient_light_energy = 0.9
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	var we := WorldEnvironment.new(); we.environment = env; add_child(we)
	var sun := DirectionalLight3D.new(); sun.rotation_degrees = Vector3(-40, 60, 0); sun.light_energy = 1.4; add_child(sun)
	cam = Camera3D.new(); cam.projection = Camera3D.PROJECTION_ORTHOGONAL; add_child(cam); cam.current = true

func _process(_d: float) -> void:
	f += 1
	if f % 6 == 1:
		if cur: cur.queue_free(); cur = null
		if keys.is_empty(): get_tree().quit(); return
		var k: String = keys.pop_front()
		cur = Node3D.new(); cur.name = k; add_child(cur)
		var ps: PackedScene = load("res://assets/modelli/%s.glb" % k)
		var aabb := AABB()
		for i in 4:
			var m: Node3D = ps.instantiate()
			m.rotation_degrees.y = [0.0, 90.0, 180.0, 45.0][i]
			cur.add_child(m)
			m.set_meta("i", i)
		var h := 2.2
		for n in cur.find_children("*", "MeshInstance3D", true, false):
			var mi := n as MeshInstance3D
			var b: AABB = mi.global_transform * mi.get_aabb()
			h = maxf(h, b.end.y)
		var sp := h * 0.75
		for m in cur.get_children(): m.position.z = -m.get_meta("i") * sp
		cam.size = h * 1.15
		cam.position = Vector3(10, h * 0.5, -1.5 * sp)
		cam.look_at(Vector3(0, h * 0.5, -1.5 * sp))
		cur.set_meta("k", k)
	elif f % 6 == 5 and cur:
		get_viewport().get_texture().get_image().save_png("res://shots/m_%s.png" % cur.get_meta("k"))
