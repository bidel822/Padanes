class_name Models
# ============================================================
#  Modelli 3D esportati da Blender (tools/glb_export.py): personaggi, nemici, boss, oggetti, armi.
#  Ogni chiave ha un .glb in assets/modelli e una voce in assets/modelli/index.json
#  (animazioni, pose, ingombro in metri, strati "_top" per le chiome).
# ============================================================

const DIR := "res://assets/modelli/"
static var _index := {}
static var _scenes := {}
static var _ready := false

static func _load() -> void:
	if _ready: return
	_ready = true
	var p := DIR + "index.json"
	if FileAccess.file_exists(p):
		var d = JSON.parse_string(FileAccess.get_file_as_string(p))
		if d is Dictionary: _index = d

static func info(key: String) -> Dictionary:
	_load()
	return _index.get(key, {})

static func has(key: String) -> bool:
	_load()
	return _index.has(key) and ResourceLoader.exists(DIR + key + ".glb")

# ingombro a terra in unità di gioco: Vector2(larghezza x, profondità y); zero se sconosciuto
static func footprint(key: String) -> Vector2:
	var b: Array = info(key).get("bbox", [])
	if b.size() < 6: return Vector2.ZERO
	return Vector2((b[3] - b[0]) * U.K, (b[4] - b[1]) * U.K)

static func height(key: String) -> float:
	var b: Array = info(key).get("bbox", [])
	return (b[5] - b[2]) if b.size() >= 6 else 1.8

static func scene(key: String) -> PackedScene:
	if _scenes.has(key): return _scenes[key]
	var ps: PackedScene = load(DIR + key + ".glb")
	_scenes[key] = ps
	if ps != null: _tune(ps.instantiate(), info(key).get("kind", "prop"))
	return ps

# ritocca una volta sola i materiali condivisi del modello (le risorse sono comuni a tutte le istanze)
static func _tune(root: Node, kind: String) -> void:
	var living: bool = kind in ["mask", "zombie", "creature", "boss"]
	for mi in root.find_children("*", "MeshInstance3D", true, false):
		var m: Mesh = (mi as MeshInstance3D).mesh
		if m == null: continue
		for i in m.get_surface_count():
			var mat := m.surface_get_material(i) as StandardMaterial3D
			if mat == null or mat.has_meta("tuned"): continue
			mat.set_meta("tuned", true)
			mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
			if living:
				# controluce leggera: stacca le sagome dal fondo scuro senza appiattirle
				mat.rim_enabled = true
				mat.rim = 0.35
				mat.rim_tint = 0.55
				mat.roughness = clampf(mat.roughness, 0.35, 0.95)
			if mat.emission_enabled:
				mat.emission_energy_multiplier = maxf(mat.emission_energy_multiplier, 1.0) * (1.6 if living else 1.0)
			if mat.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
				mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	root.free()

static func instance(key: String) -> Node3D:
	var ps := scene(key)
	return ps.instantiate() as Node3D if ps != null else null
