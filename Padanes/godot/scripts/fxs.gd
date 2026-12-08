extends Node
# Effetti a fogli di sprite (assets/fx/<nome>.png + fx.json). Se esiste res://effects/<nome>.efkefc
# (creato con l'editor di Effekseer) viene riprodotto anche quello nella scena 3D.
var defs := {}
const MODES := {
	slash_badile = "arc", cleave_badile = "arc", reap_falce = "arc", spin_falce = "ground",
	thrust_forcone = "dir", hit = "dir", crit = "dir", impact = "dir", muzzle = "dir", muzzle_big = "dir",
	zap = "ground", explosion = "ground", acid = "ground", poof = "ground", heal = "ground", besi = "ground", splash = "ground",
}
var efk := {}
const BLADE := ["slash_badile", "cleave_badile", "reap_falce", "thrust_forcone"]

func _ready() -> void:
	var man = JSON.parse_string(FileAccess.get_file_as_string("res://assets/fx/fx.json"))
	if man == null: return
	for name in man:
		var d: Dictionary = man[name]
		var tex: Texture2D = load("res://assets/fx/%s.png" % name)
		if tex == null: continue
		d.tex = tex
		d.mode = MODES.get(name, "ground")
		_analyse(d)
		defs[name] = d
		var ep := "res://effects/%s.efkefc" % name
		if ResourceLoader.exists(ep): efk[name] = load(ep)

func _analyse(d: Dictionary) -> void:
	var img: Image = d.tex.get_image()
	if img == null:
		d.cx = d.px + d.w * 0.25; d.cy = d.py - d.h * 0.3; d.base = atan2(d.cy - d.py, d.cx - d.px); d.ext = d.w / 2.0
		return
	if img.is_compressed(): img.decompress()
	var sx := 0.0; var sy := 0.0; var sw := 0.0; var ext := 0.0
	var n: int = d.n; var cols: int = d.cols; var w: int = d.w; var h: int = d.h
	for i in range(0, n, 2):
		var ox := (i % cols) * w; var oy := (i / cols) * h
		for yy in range(0, h, 4):
			for xx in range(0, w, 4):
				var a := img.get_pixel(ox + xx, oy + yy).a * 255.0
				if a > 40: sx += xx * a; sy += yy * a; sw += a
				if a > 140: ext = maxf(ext, Vector2(xx - d.px, yy - d.py).length())
	d.cx = sx / sw if sw > 0 else float(d.px)
	d.cy = sy / sw if sw > 0 else float(d.py)
	d.base = atan2(d.cy - d.py, d.cx - d.px)
	d.ext = ext if ext > 0 else w / 2.0

func play(name: String, x: float, y: float, o := {}):
	if not defs.has(name): return null
	var d: Dictionary = defs[name]
	var speed: float = o.get("speed", 1.0)
	# fendenti di chi ha un modello 3D: la scia la disegna la vista seguendo la lama vera
	if name in BLADE and o.get("follow") != null and G.view != null and G.view.has_method("has_actor") and G.view.has_actor(o.follow): return null
	if efk.has(name): G.view.play_efk(efk[name], x, y, o)
	return FX.add({type = "sheet", sheet = d, x = x, y = y, vx = o.get("vx", 0.0), vy = o.get("vy", 0.0), drag = o.get("drag", 0.0),
		life = d.n / (d.fps * speed), speed = speed, ang = o.get("ang", 0.0), scale = o.get("scale", 1.0), flip = -1.0 if o.get("flip", false) else 1.0,
		add = o.get("add", false), follow = o.get("follow", null), oy = o.get("oy", 0.0), alpha = o.get("alpha", 1.0), size = 0.0})

func draw_part(pen: Pen, p: Dictionary) -> void:
	var d: Dictionary = p.sheet
	var f := mini(d.n - 1, int(floor((p.max - p.life) * d.fps * p.speed)))
	var sx: int = (f % int(d.cols)) * d.w
	var sy: int = (f / int(d.cols)) * d.h
	var x: float = p.x; var y: float = p.y
	if p.follow != null:
		x = p.follow.x; y = p.follow.y
	var s: float = p.scale
	var off: Vector2
	var xf: Transform2D
	if d.mode == "ground":
		# a terra: segue il piano del pavimento
		xf = pen.base * Transform2D.IDENTITY.translated(Vector2(x, y)) * Transform2D(0, Vector2(s * (-1.0 if p.flip < 0 else 1.0), s), 0, Vector2.ZERO)
		off = Vector2(-d.px, -d.py)
	else:
		# rivolto alla camera, all'altezza oy, orientato come la direzione a terra
		var sp: Vector2 = pen.proj.call(x, y, p.oy * FX.ZK) if pen.proj.is_valid() else Vector2(x, y - p.oy)
		var a: float = p.ang
		if pen.proj.is_valid(): a = pen.base.basis_xform(Vector2(cos(p.ang), sin(p.ang))).angle()
		s *= pen.pxs
		xf = Transform2D.IDENTITY.translated(sp) * Transform2D(a, Vector2.ZERO)
		if d.mode == "dir":
			xf = xf * Transform2D(0, Vector2(s, s * (-1.0 if cos(a) < 0 else 1.0) * p.flip), 0, Vector2.ZERO)
			off = Vector2(-d.px, -d.cy)
		else:
			xf = xf * Transform2D(0, Vector2(s, s * p.flip), 0, Vector2.ZERO) * Transform2D(-d.base, Vector2.ZERO)
			off = Vector2(-d.px, -d.py)
	pen.ci.draw_set_transform_matrix(xf)
	pen.ci.draw_texture_rect_region(d.tex, Rect2(off.x, off.y, d.w, d.h), Rect2(sx, sy, d.w, d.h), Color(1, 1, 1, p.alpha * pen.alpha))
	pen.reset()

func reach(name: String) -> float:
	return defs[name].ext if defs.has(name) else 1.0
