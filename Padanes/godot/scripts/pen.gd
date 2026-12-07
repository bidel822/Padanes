class_name Pen
extends RefCounted
# Piccolo "contesto 2D" sopra un CanvasItem, per tradurre quasi alla lettera il disegno su canvas del JS
var ci: CanvasItem
var alpha := 1.0
# vista isometrica: base = mondo (pixel di gioco a terra) -> schermo; proj(x, y, h) = punto 3D -> schermo;
# pxs = pixel di schermo per pixel di gioco sugli oggetti rivolti alla camera (sprite, testi)
var base := Transform2D.IDENTITY
var proj: Callable
var pxs := 1.0
static var fonts := {}
static var radial_tex: Texture2D

func _init(c: CanvasItem) -> void:
	ci = c

static func font(bold := true, serif := false) -> Font:
	var k := "%s%s" % [bold, serif]
	if fonts.has(k): return fonts[k]
	var f := SystemFont.new()
	f.font_names = PackedStringArray(["Georgia", "Times New Roman", "serif"] if serif else ["Trebuchet MS", "Segoe UI", "Arial", "sans-serif"])
	f.font_weight = 800 if bold else 400
	f.antialiasing = TextServer.FONT_ANTIALIASING_GRAY
	fonts[k] = f
	return f

static func radial() -> Texture2D:
	if radial_tex: return radial_tex
	var g := Gradient.new()
	g.set_color(0, Color(1, 1, 1, 1)); g.set_color(1, Color(1, 1, 1, 0))
	g.add_point(0.5, Color(1, 1, 1, 0.45))
	var t := GradientTexture2D.new()
	t.gradient = g; t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5); t.fill_to = Vector2(1, 0.5)
	t.width = 128; t.height = 128
	radial_tex = t
	return t

func c(col, a := 1.0) -> Color:
	var cc: Color = U.col(col)
	cc.a *= a * alpha
	return cc

func reset() -> void: ci.draw_set_transform_matrix(base)

func ell(x: float, y: float, rx: float, ry: float, col, rot := 0.0) -> void:
	rx = maxf(0.1, rx); ry = maxf(0.1, ry)
	ci.draw_set_transform_matrix(base * Transform2D(rot, Vector2(1, ry / rx), 0, Vector2(x, y)))
	ci.draw_circle(Vector2.ZERO, rx, c(col))
	reset()

func ell_stroke(x: float, y: float, rx: float, ry: float, col, w := 2.0, rot := 0.0) -> void:
	rx = maxf(0.1, rx); ry = maxf(0.1, ry)
	var pts := PackedVector2Array()
	var n := clampi(int(rx / 3), 16, 72)
	for i in n + 1:
		var a := TAU * i / n
		pts.append(Vector2(x, y) + Vector2(cos(a) * rx, sin(a) * ry).rotated(rot))
	ci.draw_polyline(pts, c(col), w, true)

func dashed_ell(x: float, y: float, rx: float, ry: float, col, w: float, dash: float, gap: float, off := 0.0) -> void:
	var per := rx * TAU
	var n := maxi(4, int(per / (dash + gap)))
	for i in n:
		var a0 := (float(i) / n) * TAU + off / maxf(1.0, rx)
		var a1 := a0 + TAU / n * dash / (dash + gap)
		var pts := PackedVector2Array()
		for k in 5:
			var a := lerpf(a0, a1, k / 4.0)
			pts.append(Vector2(x + cos(a) * rx, y + sin(a) * ry))
		ci.draw_polyline(pts, c(col), w)

func circ(x: float, y: float, r: float, col) -> void:
	ci.draw_circle(Vector2(x, y), maxf(0.1, r), c(col))

func ring(x: float, y: float, r: float, col, w := 2.0) -> void:
	ci.draw_arc(Vector2(x, y), maxf(0.1, r), 0, TAU, clampi(int(r / 2), 16, 96), c(col), w, true)

func arc(x: float, y: float, r: float, a0: float, a1: float, col, w := 2.0) -> void:
	ci.draw_arc(Vector2(x, y), maxf(0.1, r), a0, a1, clampi(int(absf(a1 - a0) * r / 6), 6, 96), c(col), w, true)

func line(x1: float, y1: float, x2: float, y2: float, col, w := 2.0) -> void:
	ci.draw_line(Vector2(x1, y1), Vector2(x2, y2), c(col), w, true)

func polyline(pts: PackedVector2Array, col, w := 2.0) -> void:
	if pts.size() >= 2: ci.draw_polyline(pts, c(col), w, true)

func poly(pts: PackedVector2Array, col) -> void:
	if pts.size() < 3: return
	var area := 0.0
	for i in pts.size():
		var a := pts[i]
		var b := pts[(i + 1) % pts.size()]
		area += a.x * b.y - b.x * a.y
	if absf(area) < 0.5: return
	if Geometry2D.triangulate_polygon(pts).is_empty(): return
	ci.draw_colored_polygon(pts, c(col))

func rect(x: float, y: float, w: float, h: float, col) -> void:
	ci.draw_rect(Rect2(x, y, w, h), c(col))

func rect_stroke(x: float, y: float, w: float, h: float, col, lw := 2.0) -> void:
	ci.draw_rect(Rect2(x, y, w, h), c(col), false, lw)

func rrect(x: float, y: float, w: float, h: float, r: float, col, border = null, bw := 2.0) -> void:
	var sb := StyleBoxFlat.new()
	sb.bg_color = c(col)
	sb.set_corner_radius_all(int(r))
	sb.anti_aliasing = true
	if border != null:
		sb.border_color = c(border); sb.set_border_width_all(int(bw))
	ci.draw_style_box(sb, Rect2(x, y, w, h))

func glow(x: float, y: float, r: float, col) -> void:
	var t := radial()
	ci.draw_texture_rect(t, Rect2(x - r, y - r, r * 2, r * 2), false, c(col))

func glow_ell(x: float, y: float, rx: float, ry: float, col) -> void:
	ci.draw_texture_rect(radial(), Rect2(x - rx, y - ry, rx * 2, ry * 2), false, c(col))

# testo: align -1 sinistra, 0 centro, 1 destra; y = linea centrale del testo
func text(s: String, x: float, y: float, size: float, col, align := 0, outline = null, ow := 0.0, serif := false, bold := true) -> float:
	var f := font(bold, serif)
	var fs := maxi(6, int(size))
	var w := f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var px := x - w / 2.0 if align == 0 else (x - w if align == 1 else x)
	var py := y + (f.get_ascent(fs) - f.get_descent(fs)) / 2.0
	if outline != null and ow > 0:
		ci.draw_string_outline(f, Vector2(px, py), s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, int(ow), c(outline))
	ci.draw_string(f, Vector2(px, py), s, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, c(col))
	return w

func text_w(s: String, size: float, serif := false, bold := true) -> float:
	return font(bold, serif).get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, maxi(6, int(size))).x

# va a capo entro maxW; restituisce le righe
func wrap(s: String, size: float, maxw: float, serif := false) -> PackedStringArray:
	var out := PackedStringArray()
	var cur := ""
	for wd in s.split(" "):
		var t := wd if cur == "" else cur + " " + wd
		if text_w(t, size, serif, false) > maxw and cur != "":
			out.append(cur); cur = wd
		else: cur = t
	if cur != "": out.append(cur)
	return out

# sprite di Blender (SPR): fotogramma f dell'animazione anim
func spr(key: String, anim: String, f: float, x: float, y: float, size := 1.0, flip := false, mod := Color.WHITE) -> void:
	var m = SPR.meta(key)
	if m == null: return
	var a = m.anims.get(anim)
	if a == null: a = m.anims.values()[0]
	var n: int = a[1]
	var i := posmod(int(floor(f)), n)
	var s: float = (U.K / m.ppm) * size
	if proj.is_valid():
		var sp: Vector2 = proj.call(x, y, 0.0)
		s *= pxs
		ci.draw_set_transform(sp, 0, Vector2(-s if flip else s, s))
	else: ci.draw_set_transform_matrix(base * Transform2D(0, Vector2(-s if flip else s, s), 0, Vector2(x, y)))
	ci.draw_texture_rect_region(SPR.tex(key), Rect2(-m.fx, -m.fy, m.fw, m.fh), Rect2(i * m.fw, a[0] * m.fh, m.fw, m.fh), Color(mod.r, mod.g, mod.b, mod.a * alpha))
	reset()

func icon(key: String, x: float, y: float, s: float, f := 0.0, mod := Color.WHITE) -> void:
	var m = SPR.meta(key)
	if m == null: return
	var a = m.anims.get("idle")
	if a == null: a = m.anims.values()[0]
	var i := posmod(int(floor(f)), a[1])
	var sc: float = s / maxf(m.fw, m.fh)
	ci.draw_texture_rect_region(SPR.tex(key), Rect2(x - m.fw * sc / 2, y - m.fh * sc / 2, m.fw * sc, m.fh * sc), Rect2(i * m.fw, a[0] * m.fh, m.fw, m.fh), Color(mod.r, mod.g, mod.b, mod.a * alpha))
