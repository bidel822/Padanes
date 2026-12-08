extends Control
# ============================================================
#  HUD e menu: pannelli dei giocatori, Bèsi, zona, barra del boss, super, cartelli,
#  potenziamenti, bottega, pausa, dialoghi, armeria, fine spedizione, titolo.
# ============================================================
var pen: Pen
var W := 1600.0
var H := 900.0
var u := 1.0
var shown := {}          # salute mostrata (scia bianca) per giocatori e boss
var vig_tex: GradientTexture2D
var red_tex: GradientTexture2D
var sky: Array = []

func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	pen = Pen.new(self)
	vig_tex = _edge_tex(Color(0, 0, 0, 0.75), 0.45)
	red_tex = _edge_tex(Color(0.78, 0, 0, 0.9), 0.55)
	var x := 0.0
	while x < 1600:
		var w := randf_range(60, 160)
		var win := []
		for i in 6: win.append(randf() < 0.25)
		sky.append({x = x, w = w, h = randf_range(60, 180), type = "tree" if randf() < 0.15 else "house", win = win})
		x += w + randf_range(-10, 20)

func _edge_tex(col: Color, inner: float) -> GradientTexture2D:
	var g := Gradient.new()
	g.set_color(0, Color(col, 0)); g.set_color(1, col)
	g.set_offset(0, inner)
	var t := GradientTexture2D.new()
	t.gradient = g; t.fill = GradientTexture2D.FILL_RADIAL
	t.fill_from = Vector2(0.5, 0.5); t.fill_to = Vector2(1.05, 0.5)
	t.width = 256; t.height = 256
	return t

func _process(_d: float) -> void: queue_redraw()

func _mouse() -> Vector2: return Vector2(Inp.mouse.x, Inp.mouse.y)

func _in(x: float, y: float, w: float, h: float) -> bool:
	var m := _mouse()
	return Inp.mouse_active() and m.x > x and m.x < x + w and m.y > y and m.y < y + h

func _draw() -> void:
	var vs := get_viewport_rect().size
	W = vs.x; H = vs.y
	u = minf(W / 1600.0, H / 900.0)
	pen.alpha = 1.0
	if G.mode == "title" or G.mode == "titleout":
		_title(); _trans(); return
	if G.room == null:
		_trans(); return
	_vignette()
	if FX.flash > 0: pen.rect(0, 0, W, H, Color("#ff2020" if FX.flashColor == "#ff2020" else "#ffffff", FX.flash * 0.25))
	_hud()
	_card()
	if G.menu != null: _menu()
	if G.mode == "dead" or G.mode == "win": _end()
	_trans()

# testo con contorno nero, come nel gioco originale
func _t(s: String, x: float, y: float, size: float, col, align := 0, serif := true, outline := 0.0) -> float:
	return pen.text(s, x, y, size * u, col, align, "#000" if outline > 0 else null, outline * u, serif, true)

func _tn(s: String, x: float, y: float, size: float, col, align := 0, serif := false, bold := false) -> float:
	return pen.text(s, x, y, size * u, col, align, null, 0, serif, bold)

func _vignette() -> void:
	draw_texture_rect(vig_tex, Rect2(-W * 0.1, -H * 0.35, W * 1.2, H * 1.7), false)
	var low: bool = G.mode == "run" and G.players.any(func(p): return p.alive and p.hp / p.maxHp < 0.3)
	if low: draw_texture_rect(red_tex, Rect2(-W * 0.1, -H * 0.35, W * 1.2, H * 1.7), false, Color(1, 1, 1, 0.25 + sin(G.time * 5) * 0.12))

func _trans() -> void:
	var t = G.trans
	if t == null: return
	var k: float = t.t / t.dur if t.t < t.dur else 1 - (t.t - t.dur) / t.dur
	pen.rect(0, 0, W, H, Color(0, 0, 0, clampf(k, 0, 1)))

# ---------------------------------------------------------------- HUD
func _hud() -> void:
	for i in G.players.size():
		var p = G.players[i]
		_panel(p, 24 * u if i == 0 else W - 24 * u - 380 * u, H - 120 * u)
	# Bèsi
	var bp: float = 1 + G.besiPulse
	var bx := W - 40 * u
	var by := 46 * u
	draw_set_transform(Vector2(bx, by), 0, Vector2(bp, bp))
	pen.text(str(G.SAVE.besi), -36 * u, 0, 30 * u, "#ffd23a", 1, "#000", 6 * u, true)
	pen.circ(-14 * u, 0, 14 * u, "#ffcf2a"); pen.ring(-14 * u, 0, 14 * u, "#140b16", 2)
	pen.text("B", -14 * u, 1 * u, 16 * u, "#a87a10", 0, null, 0, true)
	draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
	_tn("Bèsi", W - 40 * u, 78 * u, 14, "#c8b890", 1)
	if G.run != null:
		var z = D.SECRET_ZONE if G.room.kind == "secret" else D.ZONES[G.run.zone]
		_t(z.name, 28 * u, 44 * u, 24, z.accent, -1, true, 5)
		var RPZ: int = G.ROOMS_PER_ZONE
		var cur: int = G.run.zone * RPZ + G.run.room
		for k in D.ZONES.size():
			for r in RPZ:
				var idx: int = k * RPZ + r
				var xx := 30 * u + idx * 15 * u
				var yy := 66 * u
				var col := "#ffe9a0" if idx < cur else ("#ffffff" if idx == cur else "#3a3440")
				if r == RPZ - 1: pen.poly(PackedVector2Array([Vector2(xx, yy - 6 * u), Vector2(xx + 6 * u, yy), Vector2(xx, yy + 6 * u), Vector2(xx - 6 * u, yy)]), col)
				else: pen.circ(xx, yy, 4 * u, col)
		var tm := int(G.run.time)
		_tn("%d:%02d  ·  Abbattuti: %d" % [tm / 60, tm % 60, G.run.kills], 28 * u, 92 * u, 14, "#aaaaaa", -1)
	elif G.mode == "hub":
		_t("Villa Angeli", 28 * u, 46 * u, 26, "#ffe9a0", -1, true, 5)
		_tn("Ultimo avamposto della resistenza", 28 * u, 70 * u, 15, "#c8b890", -1)
		var lines := [
			"Tastiera: WASD muovi · Mouse mira · Clic SX mischia · Clic DX distanza · tieni premuto un attacco 2 s: colpo caricato · Q super · SPAZIO schivata · E interagisci · ESC pausa · M audio",
			"Joypad: Stick SX muovi · Stick DX mira · X/RB mischia · Y/RT distanza · tieni premuto 2 s: caricato · LT super · A/LB schivata · B interagisci · START pausa",
			"COOP: premi START/A su un altro joypad, oppure INVIO del tastierino o VIRGOLA (giocatore 2 su frecce + , . -)" if G.players.size() < 2 else "Coop attiva! Uscite dal cancello di Villa Angeli per partire."]
		for k in lines.size():
			var yy := H - 170 * u + k * 22 * u
			var w := pen.text_w(lines[k], 14 * u, false, false) + 20 * u
			pen.rect(W / 2 - w / 2, yy - 11 * u, w, 21 * u, Color(0, 0, 0, 0.55))
			_tn(lines[k], W / 2, yy, 14, "#7fffd8" if k == 2 else "#e8dcc0")
	_super_banner()
	var b = G.boss
	if b != null and not b.dead:
		var bw := 640 * u
		var x0 := W / 2 - bw / 2
		var y0 := 40 * u
		_t(b.name, W / 2, y0 - 6 * u, 24, "#ffe9a0", 0, true, 5)
		pen.rect(x0 - 4 * u, y0 + 4 * u, bw + 8 * u, 22 * u, Color(0, 0, 0, 0.75))
		var id: int = b.get_instance_id()
		shown[id] = lerpf(shown.get(id, b.hp), b.hp, 0.06)
		pen.rect(x0, y0 + 8 * u, bw * maxf(0, shown[id] / b.maxHp), 14 * u, "#ffffff")
		pen.rect(x0, y0 + 8 * u, bw * maxf(0, b.hp / b.maxHp), 7 * u, "#ff5a3a")
		pen.rect(x0, y0 + 15 * u, bw * maxf(0, b.hp / b.maxHp), 7 * u, "#c02a2a")
		for q in ([0.66, 0.33] if b.id == "sindaco" else [0.5]): pen.rect(x0 + bw * q - 1, y0 + 6 * u, 3 * u, 18 * u, "#000")
		_tn(b.title, W / 2, y0 + 44 * u, 14, "#c8b890", 0, true)

func _super_banner() -> void:
	var b = G.superBanner
	if b == null: return
	var kin := minf(1.0, b.t / 0.18)
	var kout: float = (b.t - 1.1) / 0.3 if b.t > 1.1 else 0.0
	var ease := 1 - pow(1 - kin, 3)
	var y := H * 0.3
	var hg := 74 * u
	var off := (1 - ease) * W - kout * W
	pen.alpha = 1 - kout
	var pts := PackedVector2Array([Vector2(off, y - hg / 2 + 12 * u), Vector2(off + W, y - hg / 2 - 12 * u), Vector2(off + W, y + hg / 2 - 12 * u), Vector2(off, y + hg / 2 + 12 * u)])
	pen.poly(pts, Color(0.03, 0.02, 0.055, 0.82))
	pts.append(pts[0])
	pen.polyline(pts, b.col, 4 * u)
	var fs := 44 * u
	var tw := pen.text_w(b.name, fs)
	if tw > W * 0.9: fs *= W * 0.9 / tw
	pen.text(b.name, off + W / 2, y - 4 * u, fs, b.col, 0, "#000", 8 * u, true)
	pen.text("SUPER · " + b.sub, off + W / 2, y + 26 * u, 15 * u, b.get("col2", "#e8dcc0"))
	pen.alpha = 1

func _panel(p, x: float, y: float) -> void:
	pen.rrect(x, y, 380 * u, 100 * u, 14 * u, Color(0.03, 0.02, 0.055, 0.7), U.col(p.lensHex, 0.6), 2 * u)
	# ritratto
	var cx := x + 50 * u
	var cy := y + 50 * u
	pen.circ(cx, cy, 38 * u, p.color); pen.ring(cx, cy, 38 * u, "#140b16", 3 * u)
	var key: String = p.sprite if p.sprite != "" else "giocatore%d" % (p.idx + 1)
	var m = SPR.meta(key)
	if m != null:
		var a = m.anims.get("down" if p.down else "idle", m.anims.values()[0])
		var i := posmod(int(G.time * 7), int(a[1]))
		# metà superiore del fotogramma (busto), dentro il medaglione
		var sw: float = m.fw * 0.62
		var sh: float = m.fh * 0.5
		var sc: float = 70 * u / maxf(sw, sh)
		draw_texture_rect_region(SPR.tex(key), Rect2(cx - sw * sc / 2, cy - sh * sc / 2 - 2 * u, sw * sc, sh * sc), Rect2(i * m.fw + (m.fw - sw) / 2, a[0] * m.fh + m.fh * 0.06, sw, sh), Color(1, 1, 1, 0.45 if p.down else 1.0))
	if G.mode == "run" and not p.down:
		var col: String = p.melee.glow
		var full: bool = p.superE >= 1
		pen.ring(cx, cy, 43 * u, Color(0, 0, 0, 0.6), 6 * u)
		var k: float = 0.0 if p.sup != null else p.superE
		if k > 0: pen.arc(cx, cy, 43 * u, PI / 2, PI / 2 + TAU * k, ("#ffffff" if sin(G.time * 10) > 0 else col) if full else col, 5 * u)
		if full:
			var kk := "Q" if p.dev == "kb" else ("Ò" if p.dev == "kb2" else "LT")
			var txt := "SUPER [" + kk + "]"
			var w := pen.text_w(txt, 13 * u) + 10 * u
			pen.rect(cx - w / 2, cy + 36 * u, w, 17 * u, Color(0.03, 0.02, 0.055, 0.9))
			pen.rect_stroke(cx - w / 2, cy + 36 * u, w, 17 * u, col, 1.5)
			pen.text(txt, cx, cy + 45 * u, 13 * u, col)
	# salute
	var hx := x + 100 * u
	var hy := y + 16 * u
	var hw := 262 * u
	var hh := 22 * u
	pen.rect(hx, hy, hw, hh, "#1a0a10")
	var id: int = p.get_instance_id()
	shown[id] = lerpf(shown.get(id, p.hp), p.hp, 0.08)
	pen.rect(hx, hy, hw * clampf(shown[id] / p.maxHp, 0, 1), hh, "#ffe0e0")
	var k2 := clampf(p.hp / p.maxHp, 0, 1)
	if p.down: pen.rect(hx, hy, hw * k2, hh, "#4a6a3a")
	else:
		pen.rect(hx, hy, hw * k2, hh / 2, "#ff5a5a"); pen.rect(hx, hy + hh / 2, hw * k2, hh / 2, "#d02a3a")
	pen.rect_stroke(hx, hy, hw, hh, "#000", 2)
	pen.text("CONTAGIATO" if p.down else "%d / %d" % [ceili(p.hp), int(p.maxHp)], hx + hw / 2, hy + hh / 2 + 1, 15 * u, "#ffffff")
	# schivate
	for i in p.dashMax:
		var dx: float = hx + 10 * u + i * 22 * u
		var dy: float = hy + 38 * u
		var pts := PackedVector2Array([Vector2(dx, dy - 8 * u), Vector2(dx + 8 * u, dy), Vector2(dx, dy + 8 * u), Vector2(dx - 8 * u, dy)])
		pen.poly(pts, "#7fe8ff" if i < p.dashCharges else "#2a3a44")
		pts.append(pts[0]); pen.polyline(pts, "#000", 1.5)
	# munizioni
	var am: int = p.ammoMax
	var aw := minf(10 * u, (hw - 80 * u) / maxf(1, am))
	for i in am: pen.rect(hx + 80 * u + i * aw, hy + 32 * u, aw - 2 * u, 12 * u, p.ranged.color if i < p.ammo else "#2a2a30")
	if p.revives > 0: pen.text("♥".repeat(p.revives), hx + hw, hy + 38 * u, 12 * u, "#7fffd8", 1)
	# potenziamenti
	var bx := hx
	var ids: Array = p.boons.keys()
	for bid in ids:
		var bd = D.BOONS[D.BOONS.find_custom(func(q): return q.id == bid)]
		var col: String = D.PATRONS[bd.patron].color
		var lv: int = p.boons[bid].size()
		var by := hy + 64 * u
		pen.circ(bx + 10 * u, by, 10 * u, U.col(col, 0.85))
		pen.ring(bx + 10 * u, by, 10 * u, D.RARITY[p.boons[bid].max()].color, 2)
		if SPR.has("i_" + bid):
			pen.icon("i_" + bid, bx + 10 * u, by, 17 * u)
			if lv > 1: pen.text(str(lv), bx + 17 * u, hy + 71 * u, 9 * u, "#ffffff", 0, "#000", 3)
		else: pen.text(bd.name.substr(0, 1) + (str(lv) if lv > 1 else ""), bx + 10 * u, by + 1, 11 * u, "#000")
		bx += 24 * u
		if bx > hx + hw - 10 * u: break
	if ids.is_empty(): _tn("%s · %s" % [p.melee.name, p.ranged.name], hx, hy + 64 * u, 12, "#8a8070", -1)

func _card() -> void:
	var c = G.card
	if c == null: return
	var k: float = c.t / c.max
	pen.alpha = clampf(minf((1 - k) * 5, k * 3), 0, 1)
	var y := H * 0.3
	draw_texture_rect(Pen.radial(), Rect2(-W * 0.2, y - 70 * u, W * 1.4, 140 * u), false, Color(0, 0, 0, 0.65 * pen.alpha))
	pen.text(c.title, W / 2, y - 6 * u, (58 if c.get("boss", false) else 52) * u, "#ff8a4a" if c.get("boss", false) else "#f4c86a", 0, "#000", 8 * u, true)
	pen.text(c.sub, W / 2, y + 40 * u, 22 * u, "#e8dcc0", 0, null, 0, true, false)
	var lw := 300 * u * minf(1, (1 - k) * 3)
	pen.line(W / 2 - lw, y + 62 * u, W / 2 + lw, y + 62 * u, Color(1, 0.9, 0.63, 0.6), 2)
	pen.alpha = 1

# ---------------------------------------------------------------- menu
func _menu() -> void:
	var m: Dictionary = G.menu
	pen.rect(0, 0, W, H, Color(0.016, 0.008, 0.03, 0.72))
	m.hover = -1
	match m.type:
		"arms": _arms(m)
		"talk": _talk(m)
		"boon": _boon(m)
		"shop": _shop(m)
		"pause": _pause(m)

func _boon(m: Dictionary) -> void:
	_tn("Un aiuto da Villa Angeli", W / 2, H * 0.14, 40, "#ffe9a0", 0, true, true)
	var who: String = m.p.pname + " — " if G.players.size() > 1 else ""
	_tn(who + "scegli un potenziamento (vale solo per questa spedizione)", W / 2, H * 0.14 + 40 * u, 20, m.p.lensHex, 0, true)
	var cw := 330 * u
	var chh := 440 * u
	var gap := 36 * u
	var n: int = m.choices.size()
	var total := n * cw + (n - 1) * gap
	for i in n:
		var c = m.choices[i]
		var pat = D.PATRONS[c.b.patron]
		var rar = D.RARITY[c.rar]
		var sel: bool = i == m.sel
		var x := W / 2 - total / 2 + i * (cw + gap)
		var y := H * 0.25 + (-14 * u if sel else 0.0)
		if _in(x, y, cw, chh): m.hover = i
		var appear := minf(1, m.t * 4 - i * 0.3)
		if appear <= 0: continue
		pen.alpha = appear
		y += (1 - appear) * 40 * u
		if sel: pen.glow(x + cw / 2, y + chh / 2, cw * 0.9, U.col(pat.color, 0.35))
		pen.rrect(x, y, cw, chh, 18 * u, "#1a1220", rar.color if sel else U.col(pat.color, 0.5), (5 if sel else 2) * u)
		pen.rrect(x + 3 * u, y + 3 * u, cw - 6 * u, 107 * u, 16 * u, U.col(pat.color, 0.25))
		if SPR.has("i_" + c.b.id):
			pen.glow(x + cw / 2, y + 58 * u, 70 * u, U.col(pat.color, 0.55 if sel else 0.35))
			pen.icon("i_" + c.b.id, x + cw / 2, y + 56 * u + sin(m.t * 3 + i) * 3 * u, (100 if sel else 92) * u)
			patron_icon(pat.icon, x + 30 * u, y + 30 * u, 15 * u, pat.color)
		else: patron_icon(pat.icon, x + cw / 2, y + 58 * u, 34 * u, pat.color)
		_tn(pat.name, x + cw / 2, y + 132 * u, 16, pat.color, 0, false, true)
		_tn(c.b.name, x + cw / 2, y + 176 * u, 28, "#fff4e0", 0, true, true)
		_tn(rar.name.to_upper(), x + cw / 2, y + 208 * u, 15, rar.color, 0, false, true)
		var lines := pen.wrap(c.b.desc.call(c.rar), 19 * u, cw - 40 * u)
		for k in lines.size(): _tn(lines[k], x + cw / 2, y + 252 * u + k * 26 * u, 19, "#e8dcc0")
		var lv: int = m.p.boons.get(c.b.id, []).size()
		_tn("Già posseduto: livello %d → %d" % [lv, lv + 1] if lv else "Nuovo!", x + cw / 2, y + 360 * u, 14, "#8a8070")
		_tn(pat.motto, x + cw / 2, y + 400 * u, 14, U.col(pat.color, 0.9), 0, true)
		pen.alpha = 1
	_tn("◀ ▶ scegli  ·  A / INVIO / clic per confermare", W / 2, H * 0.25 + chh + 50 * u, 16, "#aaaaaa")

func _shop(m: Dictionary) -> void:
	var pw := 980 * u
	var ph := 700 * u
	var px := W / 2 - pw / 2
	var py := H / 2 - ph / 2
	pen.rrect(px, py, pw, ph, 20 * u, "#1a1210", "#c8a060", 3 * u)
	_tn("La Bottega di Nonna Ines", W / 2, py + 44 * u, 36, "#ffe9a0", 0, true, true)
	_tn("\"I Bèsi non vanno sprecati! Ti preparo qualcosa che dura.\"  — potenziamenti permanenti", W / 2, py + 80 * u, 16, "#c8b890", 0, true)
	_tn("%d Bèsi" % G.SAVE.besi, px + pw - 30 * u, py + 44 * u, 24, "#ff5a5a" if m.get("err", 0.0) > 0 else "#ffd23a", 1, true, true)
	var rh := 60 * u
	var ry0 := py + 110 * u
	for i in D.PERMS.size():
		var P = D.PERMS[i]
		var y := ry0 + i * rh
		var lvl: int = G.SAVE.perm.get(P.id, 0)
		var mx: bool = lvl >= P.costs.size()
		var cost: int = 0 if mx else P.costs[lvl]
		var afford: bool = not mx and G.SAVE.besi >= cost
		if _in(px, y, pw, rh - 6 * u): m.hover = i
		var sel: bool = i == m.sel
		pen.rect(px + 20 * u, y, pw - 40 * u, rh - 6 * u, Color(1, 0.86, 0.55, 0.16) if sel else Color(1, 1, 1, 0.03))
		if sel: pen.rect_stroke(px + 20 * u, y, pw - 40 * u, rh - 6 * u, "#ffe9a0", 2)
		_tn(P.name, px + 40 * u, y + 18 * u, 20, "#9a9080" if mx else "#fff4e0", -1, true, true)
		_tn(P.desc, px + 40 * u, y + 40 * u, 15, "#c8b890", -1)
		for k in P.costs.size(): pen.circ(px + 600 * u + k * 22 * u, y + 27 * u, 7 * u, "#ffd23a" if k < lvl else "#3a3030")
		_tn("MASSIMO" if mx else "%d B" % cost, px + pw - 40 * u, y + 27 * u, 20, "#7fffd8" if mx else ("#ffd23a" if afford else "#7a5a4a"), 1, true, true)
	_tn("▲ ▼ scegli  ·  A / INVIO / clic compra  ·  B / ESC esci", W / 2, py + ph - 24 * u, 15, "#aaaaaa")
	if m.get("bought", 0.0) > 0:
		pen.alpha = m.bought / 0.4
		_tn("Comprato!", W / 2, H / 2, 40, "#7fffd8", 0, true, true)
		pen.alpha = 1

func _pause(m: Dictionary) -> void:
	_tn("PAUSA", W / 2, H * 0.3, 48, "#ffe9a0", 0, true, true)
	var opts: Array = G.pause_options()
	for i in opts.size():
		var y := H * 0.42 + i * 56 * u
		var sel: bool = i == m.sel
		var w := 520 * u
		if _in(W / 2 - w / 2, y - 22 * u, w, 44 * u): m.hover = i
		pen.rect(W / 2 - w / 2, y - 22 * u, w, 44 * u, Color(1, 0.86, 0.55, 0.2) if sel else Color(1, 1, 1, 0.05))
		_tn(opts[i].label, W / 2, y, 22, "#fff4e0" if sel else "#a89880", 0, true, true)
	if G.run != null:
		for i in G.players.size():
			var p = G.players[i]
			var parts: Array = []
			for bid in p.boons.keys():
				var bd = D.BOONS[D.BOONS.find_custom(func(q): return q.id == bid)]
				parts.append("%s %d" % [bd.name, p.boons[bid].size()])
			var list: String = " · ".join(parts) if parts.size() else "nessun potenziamento"
			_tn("%s: %s" % [p.pname, list], W / 2, H * 0.78 + i * 24 * u, 15, "#c8b890")

func _talk(m: Dictionary) -> void:
	var n: Dictionary = m.npc
	var S: Dictionary = G.SOPRAVVISSUTI[n.id]
	var bw := minf(W - 40 * u, 1240 * u)
	var bh := 300 * u
	var bx := W / 2 - bw / 2
	var by := H - bh - 30 * u
	pen.rrect(bx, by, 215 * u, bh, 18 * u, Color(0.07, 0.047, 0.08, 0.94), S.scarf, 3 * u)
	pen.glow(bx + 107 * u, by + bh * 0.45, 120 * u, U.col(S.scarf, 0.35))
	var key := "npc%d" % n.seed
	var mm = SPR.meta(key)
	if mm != null:
		var a = mm.anims.get("idle", mm.anims.values()[0])
		var i := posmod(int(G.time * 7), int(a[1]))
		var sc: float = (bh - 40 * u) / mm.fh
		var dw: float = mm.fw * sc
		draw_texture_rect_region(SPR.tex(key), Rect2(bx + 107 * u - mm.fx * sc, by + bh - 14 * u - mm.fy * sc, dw, mm.fh * sc), Rect2(i * mm.fw, a[0] * mm.fh, mm.fw, mm.fh))
	pen.rrect(bx + 230 * u, by, bw - 230 * u, bh, 18 * u, Color(0.07, 0.047, 0.08, 0.94), S.scarf, 3 * u)
	var nw := pen.text_w(n.name, 26 * u, true) + 36 * u
	pen.rrect(bx + 250 * u, by - 22 * u, nw, 44 * u, 10 * u, S.scarf)
	_tn(n.name, bx + 268 * u, by, 26, "#1a1018", -1, true, true)
	var tx := bx + 260 * u
	var tw := bw - 640 * u
	var lines := pen.wrap(m.text, 21 * u, tw, true)
	var left := int(m.shown)
	for i in lines.size():
		if left <= 0: break
		_tn(lines[i].substr(0, left), tx, by + 52 * u + i * 30 * u, 21, "#f4ead8", -1, true)
		left -= lines[i].length() + 1
	var opts: Array = G.talk_options(m)
	var ox := bx + bw - 360 * u
	var oy := by + 40 * u
	for i in opts.size():
		var y := oy + i * 48 * u
		var sel: bool = i == m.sel
		var w := 340 * u
		if _in(ox, y - 20 * u, w, 40 * u): m.hover = i
		pen.rrect(ox, y - 20 * u, w, 40 * u, 8 * u, U.col(S.scarf, 0.28) if sel else Color(1, 1, 1, 0.05), S.scarf if sel else null, 2)
		_tn(("▶ " if sel else "   ") + opts[i].label, ox + 12 * u, y, 17, "#fff4e0" if sel else "#b8a890", -1, false, true)
	_tn("▲ ▼ scegli  ·  A / INVIO / clic conferma  ·  B / ESC chiudi", bx + 230 * u + (bw - 230 * u) / 2, by + bh - 18 * u, 14, "#8a8070")

func _arms(m: Dictionary) -> void:
	var list: Array = D.WEAPONS[m.kind]
	var p = m.p
	var mel: bool = m.kind == "melee"
	var pw := minf(W - 30 * u, 1260 * u)
	var ph := minf(H - 30 * u, 760 * u)
	var px := W / 2 - pw / 2
	var py := H / 2 - ph / 2
	var acc := "#e85a3a" if mel else "#4aa8ff"
	pen.rrect(px, py, pw, ph, 20 * u, "#1a1210", acc, 3 * u)
	_tn("L'Armeria di Tullio" if mel else "Tiro a Segno di Ivano", W / 2, py + 40 * u, 34, "#ffe9a0", 0, true, true)
	_tn("\"Scegli l’attrezzo giusto: il badile non tradisce mai, ma non è l’unico.\"" if mel else "\"Da lontano gli zombi mordono meno. Scegli il tuo ferro.\"", W / 2, py + 74 * u, 16, "#c8b890", 0, true)
	var lx := px + 24 * u
	var lw := 380 * u
	var rh := minf(64 * u, (ph - 150 * u) / list.size())
	var ly := py + 104 * u
	var cur: int = p.meleeIdx if mel else p.rangedIdx
	for i in list.size():
		var w: Dictionary = list[i]
		var y := ly + i * rh
		var ok: bool = G.weapon_ok(w)
		var sel: bool = i == m.sel
		if _in(lx, y, lw, rh - 4 * u): m.hover = i
		pen.rrect(lx, y, lw, rh - 6 * u, 10 * u, U.col(acc, 0.25) if sel else Color(1, 1, 1, 0.04), acc if sel else null, 2)
		if SPR.has("w_" + w.id): pen.icon("w_" + w.id, lx + 36 * u, y + (rh - 6 * u) / 2, rh - 12 * u, 0, Color(1, 1, 1, 1.0 if ok else 0.3))
		_tn(w.name if ok else "??? (bloccata)", lx + 74 * u, y + (rh - 6 * u) / 2, 18, ("#fff4e0" if sel else "#d8c8a8") if ok else "#6a6058", -1, true, true)
		if i == cur: _tn("IN USO", lx + lw - 12 * u, y + (rh - 6 * u) / 2, 13, "#7fffd8", 1, false, true)
	var w: Dictionary = list[m.sel]
	var ok: bool = G.weapon_ok(w)
	var cx := px + lw + 50 * u
	var cw := pw - lw - 74 * u
	var ix := cx + 150 * u
	var iy := py + 250 * u
	pen.glow(ix, iy, 150 * u, U.col(w.color if ok else "#555555", 0.35))
	if SPR.has("w_" + w.id):
		draw_set_transform(Vector2(ix, iy), sin(m.t * 1.5) * 0.08, Vector2.ONE)
		pen.icon("w_" + w.id, 0, 0, 250 * u, 0, Color.WHITE if ok else Color(0, 0, 0, 0.6))
		draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
	var sx := cx + 310 * u
	var sw := cw - 320 * u
	_tn(w.name if ok else "Arma bloccata", sx, py + 130 * u, 28, w.get("glow", "#ffe9a0") if ok else "#8a8070", -1, true, true)
	var dl := pen.wrap(w.desc if ok else G.unlock_hint(w), 16 * u, sw, true)
	for i in dl.size(): _tn(dl[i], sx, py + 168 * u + i * 22 * u, 16, "#d8ccb4", -1, true)
	if ok:
		var st: Array = G.weapon_stats(w, m.kind)
		for i in st.size():
			var y := py + 250 * u + i * 30 * u
			_tn(st[i][0], sx, y, 15, "#c8b890", -1, false, true)
			var bx := sx + 96 * u
			var bw := sw - 100 * u
			pen.rect(bx, y - 7 * u, bw, 14 * u, Color(1, 1, 1, 0.08))
			pen.rect(bx, y - 7 * u, bw * clampf(st[i][1], 0.06, 1), 14 * u, w.color)
		_tn("Effetti", cx, py + 420 * u, 16, "#ffe9a0", -1, true, true)
		var ef: Array = G.weapon_effects(w, m.kind)
		for i in ef.size(): _tn("• " + ef[i], cx + 10 * u, py + 450 * u + i * 24 * u, 15, "#e8dcc0", -1)
		# la super dipende dalla coppia: arma scelta + l'altra arma che hai in uso
		var mid: String = w.id if mel else p.melee.id
		var rid: String = p.ranged.id if mel else w.id
		if Supers.S.has(mid):
			var y := py + 450 * u + 7 * 24 * u + 4 * u
			var sl := pen.wrap(Supers.combo_desc(mid, rid), 13 * u, cw - 28 * u)
			var hb := 32 * u + sl.size() * 17 * u
			pen.rrect(cx, y - 18 * u, cw, hb, 10 * u, U.col(w.color, 0.15))
			var mw: Dictionary = p.melee if not mel else w
			_tn("SUPER: " + Supers.combo_name(mid, rid), cx + 14 * u, y, 16, mw.get("glow", "#ffe9a0"), -1, true, true)
			_tn("con " + (p.ranged.name if mel else p.melee.name), cx + cw - 14 * u, y, 13, "#c8b890", 1, false, true)
			for i in sl.size(): _tn(sl[i], cx + 14 * u, y + 22 * u + i * 17 * u, 13, "#e8dcc0", -1)
	_tn("▲ ▼ scegli  ·  A / INVIO / clic equipaggia  ·  B / ESC esci", W / 2, py + ph - 22 * u, 15, "#aaaaaa")
	if m.get("ok", 0.0) > 0:
		pen.alpha = m.ok / 0.6; _tn("Equipaggiata!", ix, iy + 150 * u, 40, "#7fffd8", 0, true, true); pen.alpha = 1
	if m.get("err", 0.0) > 0:
		pen.alpha = m.err / 0.5; _tn("Ancora bloccata!", ix, iy + 150 * u, 30, "#ff5a5a", 0, true, true); pen.alpha = 1

func _end() -> void:
	var win: bool = G.mode == "win"
	pen.alpha = minf(1, G.deathT * 1.5)
	pen.rect(0, 0, W, H, Color(0.08, 0.063, 0.016, 0.8) if win else Color(0.024, 0.055, 0.016, 0.82))
	var title := "L'ANTIDOTO È VOSTRO!" if win else "SEI STATO CONTAGIATO"
	pen.text(title, W / 2, H * 0.3, 70 * u, "#f4d070" if win else "#8ad05a", 0, "#000", 8 * u, true)
	_tn("Pegognaga può respirare di nuovo... almeno fino alla prossima nebbia." if win else "La maschera ha ceduto. Villa Angeli ti rimette in piedi: si riparte.", W / 2, H * 0.3 + 60 * u, 24, "#e8dcc0", 0, true)
	if G.run != null:
		var r = G.run
		var tm := int(r.time)
		_tn("Zona raggiunta: " + D.ZONES[r.zone].name, W / 2, H * 0.5, 22, "#ffffff")
		_tn("Zombi abbattuti: %d   ·   Tempo: %d:%02d" % [r.kills, tm / 60, tm % 60], W / 2, H * 0.5 + 36 * u, 22, "#ffffff")
		_tn("Bèsi raccolti: %d  (totale: %d)" % [r.besi, G.SAVE.besi], W / 2, H * 0.5 + 72 * u, 22, "#ffd23a")
		_tn("I potenziamenti della spedizione sono perduti, ma i Bèsi restano: spendili da Nonna Ines.", W / 2, H * 0.5 + 112 * u, 17, "#c8b890")
	if G.deathT > 1.2:
		pen.alpha = 0.6 + sin(G.time * 4) * 0.4
		_tn("Premi A / INVIO per tornare a Villa Angeli", W / 2, H * 0.8, 22, "#ffe9a0", 0, false, true)
	pen.alpha = 1

# ---------------------------------------------------------------- titolo
func _title() -> void:
	var t: float = G.time
	for i in 24:
		var k := i / 24.0
		var c := Color("#0a0614").lerp(Color("#2a1a2a"), clampf(k / 0.55, 0, 1)) if k < 0.55 else Color("#2a1a2a").lerp(Color("#4a3a1a"), (k - 0.55) / 0.45)
		pen.rect(0, H * k, W, H / 24.0 + 1, c)
	var mx := W * 0.75
	var my := H * 0.22
	pen.glow(mx, my, 260 * u, Color(0.78, 1, 0.59, 0.5))
	pen.circ(mx, my, 70 * u, "#d8ffb0")
	var base := H * 0.72
	var sc := W / 1600.0
	var dark := Color("#0c0810")
	for e in sky:
		var x: float = e.x * sc
		var w: float = e.w * sc
		var h: float = e.h * u
		if e.type == "tree":
			pen.circ(x + w / 2, base - h * 0.6, w * 0.5, dark); pen.rect(x + w / 2 - 4, base - h * 0.5, 8, h * 0.5, dark)
		else:
			pen.rect(x, base - h, w, h, dark)
			pen.poly(PackedVector2Array([Vector2(x - 6, base - h), Vector2(x + w / 2, base - h - 30 * u), Vector2(x + w + 6, base - h)]), dark)
			for i in 6:
				if e.win[i]: pen.rect(x + 12 + (i % 3) * (w / 3.4), base - h + 20 * u + (i / 3) * 34 * u, 12 * u, 16 * u, Color(1, 0.78, 0.39, 0.6 + sin(t * 2 + i + e.x) * 0.2))
	pen.rect(W * 0.3, base - 360 * u, 70 * u, 360 * u, dark)
	pen.poly(PackedVector2Array([Vector2(W * 0.3 - 8 * u, base - 360 * u), Vector2(W * 0.3 + 35 * u, base - 450 * u), Vector2(W * 0.3 + 78 * u, base - 360 * u)]), dark)
	pen.rect(W * 0.3 + 22 * u, base - 330 * u, 26 * u, 36 * u, Color(1, 0.78, 0.39, 0.7))
	for i in 3:
		pen.rect(W * 0.08 + i * 60 * u, base - 260 * u, 50 * u, 260 * u, dark)
		pen.circ(W * 0.08 + i * 60 * u + 25 * u, base - 260 * u, 25 * u, dark)
	pen.rect(0, base, W, H - base, "#100a08")
	for i in 8:
		var fx := fposmod(i * 300 + t * 20 * (1 if i % 2 else -1), W + 600) - 300
		var fy := base - 40 * u + sin(t * 0.3 + i) * 30 * u
		pen.glow(fx, fy, 300 * u, Color(0.59, 0.78, 0.47, 0.18))
	# sopravvissuto in primo piano
	var m = SPR.meta("giocatore1")
	if m != null:
		var a = m.anims.get("idle", m.anims.values()[0])
		var i := posmod(int(t * 7), int(a[1]))
		var s: float = (U.K / m.ppm) * 3.2 * u * G.CHAR_SCALE
		draw_texture_rect_region(SPR.tex("giocatore1"), Rect2(W * 0.5 - m.fx * s, H * 0.92 - m.fy * s, m.fw * s, m.fh * s), Rect2(i * m.fw, a[0] * m.fh, m.fw, m.fh))
	pen.glow(W / 2, H * 0.2, 380 * u, Color(1, 0.63, 0.24, 0.25))
	pen.text("PADANES", W / 2, H * 0.2, 120 * u, "#e8b04a", 0, "#140a08", 12 * u, true)
	pen.text("L'Ultima Maschera", W / 2, H * 0.2 + 84 * u, 36 * u, "#9fff6a", 0, "#140a08", 6 * u, true)
	_tn("Pegognaga, bassa padana. Il virus è nell'aria. Il Sindaco ha l'antidoto. Villa Angeli resiste.", W / 2, H * 0.2 + 134 * u, 20, "#e8dcc0", 0, true)
	pen.alpha = 0.6 + sin(t * 3) * 0.4
	_tn("Premi INVIO / SPAZIO o A sul joypad", W / 2, H * 0.62, 26, "#ffe9a0", 0, false, true)
	pen.alpha = 1
	_tn("Bèsi in cassaforte: %d   ·   Spedizioni: %d   ·   Antidoti: %d" % [G.SAVE.besi, G.SAVE.runs, G.SAVE.wins], W / 2, H * 0.62 + 40 * u, 15, "#a89880")
	_vignette()

# ---------------------------------------------------------------- icone dei benefattori
func patron_icon(icon: String, x: float, y: float, r: float, col: String) -> void:
	pen.glow(x, y, r * 1.6, U.col(col, 0.4))
	if SPR.has("i_pat_" + icon):
		pen.icon("i_pat_" + icon, x, y, r * 2); return
	var ink := "#140b16"
	match icon:
		"heart":
			pen.circ(x - r * 0.35, y - r * 0.25, r * 0.45, col); pen.circ(x + r * 0.35, y - r * 0.25, r * 0.45, col)
			pen.poly(PackedVector2Array([Vector2(x - r * 0.78, y - r * 0.1), Vector2(x + r * 0.78, y - r * 0.1), Vector2(x, y + r * 0.75)]), col)
		"gear":
			for i in 8:
				var a := i * TAU / 8
				pen.circ(x + cos(a) * r * 0.8, y + sin(a) * r * 0.8, r * 0.18, col)
			pen.circ(x, y, r * 0.7, col); pen.ring(x, y, r * 0.7, ink, 3); pen.circ(x, y, r * 0.28, "#1a1220")
		"cross":
			pen.rect(x - r * 0.2, y - r * 0.9, r * 0.4, r * 1.8, col); pen.rect(x - r * 0.65, y - r * 0.45, r * 1.3, r * 0.4, col)
		"bottle":
			pen.rrect(x - r * 0.35, y - r * 0.3, r * 0.7, r * 1.1, 6, col, ink, 3); pen.rect(x - r * 0.14, y - r * 0.9, r * 0.28, r * 0.65, col)
		"cheese":
			pen.ell(x, y + r * 0.15, r * 0.9, r * 0.55, col); pen.ell(x, y - r * 0.05, r * 0.9, r * 0.45, "#fff0b0")
			pen.text("PR", x, y - r * 0.05, r * 0.4, Color(0.55, 0.35, 0.12, 0.7))
		"note":
			pen.ell(x - r * 0.25, y + r * 0.5, r * 0.4, r * 0.3, col, -0.4); pen.rect(x + r * 0.08, y - r * 0.9, r * 0.2, r * 1.4, col)
		"flask":
			pen.poly(PackedVector2Array([Vector2(x - r * 0.2, y - r * 0.9), Vector2(x + r * 0.2, y - r * 0.9), Vector2(x + r * 0.2, y - r * 0.3), Vector2(x + r * 0.75, y + r * 0.75), Vector2(x - r * 0.75, y + r * 0.75), Vector2(x - r * 0.2, y - r * 0.3)]), col)
		_: pen.circ(x, y, r * 0.7, col)
