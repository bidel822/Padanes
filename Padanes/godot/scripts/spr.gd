extends Node
# Fogli di sprite renderizzati in Blender (assets/<cartella>/<chiave>.webp + index.json)
var idx := {}
var texs := {}
var folder := {}

func _ready() -> void:
	for f in ["personaggi", "oggetti", "icone", "armi"]:
		var p := "res://assets/%s/index.json" % f
		if not FileAccess.file_exists(p): continue
		var d = JSON.parse_string(FileAccess.get_file_as_string(p))
		if d == null: continue
		for k in d:
			idx[k] = d[k]; folder[k] = f

func has(k: String) -> bool: return idx.has(k)
func meta(k: String):
	return idx.get(k)
func tex(k: String) -> Texture2D:
	if texs.has(k): return texs[k]
	var t: Texture2D = load("res://assets/%s/%s.webp" % [folder.get(k, "oggetti"), k])
	texs[k] = t
	return t
