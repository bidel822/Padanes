extends Node
# ============================================================
#  PADANES: L'ULTIMA MASCHERA — logica di gioco (porting di js/game.js + js/hub.js)
#  Coordinate di gioco in "pixel" JS (stanza 1600×1000, 35 px = 1 m): la vista 3D le converte.
# ============================================================
# i test automatici (scena tests/smoke.tscn) usano un salvataggio a parte, per non toccare quello del giocatore
var SAVE_PATH := "user://save_test.json" if " ".join(OS.get_cmdline_args()).contains("res://tests/") else "user://save.json"
const ROOM_W := 1600.0
const ROOM_H := 1000.0
const ROOMS_PER_ZONE := 4
const CHAR_SCALE := 1.18

var SAVE := {besi = 0, perm = {}, runs = 0, wins = 0, best = 0, loadout = [{melee = 0, ranged = 0}, {melee = 1, ranged = 1}]}

var mode := "title"
var time := 0.0
var dt := 0.0
var players: Array = []
var enemies: Array = []
var projs: Array = []
var hazards: Array = []
var pickups: Array = []
var lobs: Array = []
var timers: Array = []
var bolts: Array = []
var decals: Array = []
var superFx: Array = []
var superBanner = null
var boss = null
var room = null
var run = null
var menu = null
var card = null
var trans = null
var cam := {x = 800.0, y = 500.0, z = 1.0}
var timeScale := 1.0
var combatAllowed := false
var roomCleared := false
var interact: Array = []
var npcs: Array = []
var deathT := 0.0
var pendingBoons: Array = []
var waves: Array = []
var waveIdx := 0
var waveDelay := 0.0
var hatch = null
var besiPulse := 0.0
var warnT := -99.0
var lastDown = null
var forceSecret := false
var _lastLayout := ""
var room_serial := 0   # cambia a ogni stanza nuova: la vista ricostruisce il livello
var view = null        # View3D (imposta sé stessa)

# ---------------- oggetti del livello (forme di collisione da js/draw.js PROPS) ----------------
const PROPS := {
	car = {shape = "rect", w = 130, h = 62}, hedge = {shape = "rect", w = 150, h = 42}, bin = {shape = "rect", w = 56, h = 42},
	tree = {shape = "circle", r = 22, over = true}, lamp = {shape = "circle", r = 9, light = true, over = true},
	cone = {shape = "circle", r = 13, low = true}, barrier = {shape = "rect", w = 120, h = 22, low = true},
	bench = {shape = "rect", w = 96, h = 30, low = true}, scaffold = {shape = "rect", w = 130, h = 70},
	table = {shape = "circle", r = 24, low = true}, slide = {shape = "rect", w = 60, h = 140}, swing = {shape = "rect", w = 150, h = 26},
	sandbox = {shape = "rect", w = 160, h = 110, walkable = true, floor = true}, pond = {shape = "circle", r = 130, water = true, floor = true},
	reeds = {shape = "circle", r = 14, low = true, walkable = true}, log = {shape = "rect", w = 120, h = 30, low = true},
	shelf = {shape = "rect", w = 230, h = 46}, freezer = {shape = "rect", w = 150, h = 64}, pallet = {shape = "rect", w = 72, h = 72},
	checkout = {shape = "rect", w = 140, h = 52}, pool = {shape = "rect", w = 520, h = 250, water = true, floor = true},
	chair = {shape = "circle", r = 18}, deckchair = {shape = "rect", w = 44, h = 86, low = true}, umbrella = {shape = "circle", r = 8, over = true},
	desk = {shape = "rect", w = 120, h = 60}, cabinet = {shape = "rect", w = 64, h = 44}, column = {shape = "circle", r = 28},
	plant = {shape = "circle", r = 16}, fountain = {shape = "circle", r = 72}, torch = {shape = "circle", r = 10, light = true, fire = true},
	rack = {shape = "rect", w = 90, h = 34}, negozio = {shape = "rect", w = 148, h = 40}, shopdesk = {shape = "rect", w = 160, h = 50},
	wheelrack = {shape = "rect", w = 210, h = 44}, vat = {shape = "circle", r = 54}, milkcan = {shape = "circle", r = 14},
	wheel = {shape = "circle", r = 26, low = true}, stand = {shape = "rect", w = 180, h = 56}, longtable = {shape = "rect", w = 200, h = 40, low = true},
	speaker = {shape = "rect", w = 60, h = 46}, crate = {shape = "rect", w = 60, h = 50}, bus = {shape = "rect", w = 320, h = 60},
	edicola = {shape = "rect", w = 130, h = 60}, monumento = {shape = "circle", r = 58, over = true}, fontanella = {shape = "circle", r = 12},
	fioriera = {shape = "rect", w = 140, h = 36}, gazebo = {shape = "circle", r = 84, light = true, over = true}, roccia = {shape = "circle", r = 36},
	capanno = {shape = "rect", w = 135, h = 60}, pressa = {shape = "rect", w = 140, h = 40}, piramide = {shape = "circle", r = 30},
	bagnino = {shape = "rect", w = 60, h = 40}, botti = {shape = "rect", w = 110, h = 40}, cuccagna = {shape = "circle", r = 18, over = true},
	barile = {shape = "circle", r = 17}, silos = {shape = "circle", r = 55},
	palco = {shape = "rect", w = 400, h = 230}, musico = {shape = "circle", r = 16},
}
const STRUTTURE := {
	"resid": {centro = "bus", cy = 520, sparse = ["edicola", "fontanella", "fioriera"], n = [1, 2]},
	"piazza": {centro = "monumento", cy = 500, sparse = ["edicola", "fontanella", "fioriera", "fioriera"], n = [2, 3]},
	"florida": {centro = "gazebo", cy = 500, sparse = ["fontanella", "fioriera", "roccia"], n = [1, 2]},
	"sanlorenzo": {sparse = ["capanno", "roccia", "roccia", "fontanella"], n = [2, 3]},
	"caseificio": {centro = "pressa", cy = 520, sparse = ["pressa"], n = [0, 1]},
	"super": {centro = "piramide", cy = 520, sparse = ["piramide"], n = [1, 2]},
	"piscina": {sparse = ["bagnino", "fioriera"], n = [2, 3]},
	"sagra": {centro = "cuccagna", cy = 520, sparse = ["botti", "botti"], n = [1, 2]},
	"comune": {centro = "monumento", cy = 500, extra = {sindaco = true}, sparse = ["fioriera", "fioriera"], n = [1, 2]},
	"porcilaia": {sparse = ["silos", "roccia"], n = [2, 2]},
}
const CAR_COLS := ["#b03a2a", "#2a5ab0", "#d8d8d0", "#2a8a5a", "#d0a020", "#555a66"]
# chiave del foglio di sprite (assets/oggetti) di un oggetto
func prop_key(o: Dictionary) -> String:
	match o.type:
		"car": return "p_car_burnt" if o.get("burnt", false) else "p_car_%d" % maxi(0, CAR_COLS.find(o.get("color", "")))
		"hedge": return "p_hedge_long" if o.w > 200 else "p_hedge"
		"shelf": return "p_shelf_%d" % (o.seed % 2)
		"negozio": return "p_negozio_" + o.get("v", "armeria")
		"wheelrack": return "p_wheelrack_%d" % (o.seed % 2)
		"stand": return "p_stand_%d" % (o.seed % 3)
		"pool": return "p_pool_boss" if o.w > 600 else "p_pool"
		"monumento": return "p_monumento_sindaco" if o.get("sindaco", false) else "p_monumento"
		"barile": return "p_barile_" + o.get("variant", "bidone")
		"musico": return "p_musico_" + o.get("v", "sax")
	return "p_" + o.type

const GRADES := {
	"title": [1.08, 1.0, 0.92], "hub": [1.1, 1.0, 0.86], "resid": [1.04, 0.98, 1.02], "piazza": [1.1, 0.98, 0.88], "florida": [1.06, 0.94, 1.06],
	"sanlorenzo": [0.92, 1.06, 1.0], "super": [0.96, 1.0, 1.06], "piscina": [0.9, 1.02, 1.1], "comune": [1.1, 0.95, 0.86], "porcilaia": [1.02, 1.08, 0.84], "caseificio": [1.06, 1.02, 0.9], "sagra": [1.1, 0.94, 1.06],
}
const AMBIENT := {
	"hub": [["firefly", 3], ["ember", 4]], "resid": [["ash", 8], ["ember", 3]], "piazza": [["dust", 12], ["ember", 4]],
	"florida": [["petal", 8], ["firefly", 3]], "sanlorenzo": [["firefly", 5], ["spore", 2]], "super": [["dust", 10], ["spark", 1.5]],
	"piscina": [["bubble", 10], ["dust", 4]], "comune": [["ember", 8], ["ash", 8]], "porcilaia": [["spore", 7], ["ash", 4]],
	"caseificio": [["dust", 9], ["bubble", 2]], "sagra": [["petal", 10], ["ember", 4]],
}

func spawn_ambient(kind: String, x: float, y: float) -> void:
	match kind:
		"firefly": FX.add({x = x, y = y, vx = randf_range(-25, 25), vy = randf_range(-25, 25), life = randf_range(2.5, 4.5), size = randf_range(3, 4.2), color = U.pick(["#d8ff6a", "#aaff5a", "#fff08a"]), drag = 0.0, wander = 60.0})
		"ember": FX.add({x = x, y = y, vx = randf_range(-15, 15), vy = randf_range(-50, -20), life = randf_range(2, 3.5), size = randf_range(1.5, 2.6), color = U.pick(["#ffb04a", "#ff7a2a", "#ffd88a"]), drag = 0.0, wander = 40.0})
		"ash": FX.add({x = x, y = y, vx = randf_range(10, 35), vy = randf_range(15, 35), life = randf_range(3, 5), size = randf_range(1.5, 2.5), color = "rgba(200,190,180,0.6)", drag = 0.0, add = false, wander = 20.0})
		"dust": FX.add({x = x, y = y, vx = randf_range(-8, 8), vy = randf_range(-8, 8), life = randf_range(3, 5), size = randf_range(1, 2), color = "rgba(255,240,200,0.35)", drag = 0.0, add = false, wander = 10.0})
		"petal": FX.add({x = x, y = y, vx = randf_range(15, 45), vy = randf_range(20, 45), life = randf_range(3, 5), size = randf_range(3, 5), color = U.pick(["#ff9ac8", "#ffd0e8", "#ffe14a"]), drag = 0.0, add = false, type = "chunk", wander = 50.0})
		"spore": FX.add({x = x, y = y, vx = randf_range(-10, 10), vy = randf_range(-20, -5), life = randf_range(3, 5), size = randf_range(1.5, 2.5), color = "rgba(160,255,140,0.6)", drag = 0.0, wander = 30.0})
		"bubble": FX.add({x = x, y = y, vx = randf_range(-6, 6), vy = randf_range(-40, -20), life = randf_range(2, 3.5), size = randf_range(2, 4), color = "rgba(170,240,255,0.55)", drag = 0.0, type = "ring", r0 = 3.0, r1 = 6.0, wander = 20.0})
		"spark":
			for i in 8: FX.add({x = x, y = y, z = 120, vx = randf_range(-120, 120), vy = randf_range(-60, 80), grav = 500.0, life = randf_range(0.4, 0.8), size = 2.0, color = "#e8f4ff", type = "spark", drag = 1.0})

# ============================================================
#  SALVATAGGIO
# ============================================================
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	if FileAccess.file_exists(SAVE_PATH):
		var s = JSON.parse_string(FileAccess.get_file_as_string(SAVE_PATH))
		if s is Dictionary:
			for k in s: SAVE[k] = s[k]
	# i numeri del JSON tornano float: riportali interi dove servono
	for k in ["besi", "runs", "wins", "best"]: SAVE[k] = int(SAVE.get(k, 0))
	for k in SAVE.perm.keys(): SAVE.perm[k] = int(SAVE.perm[k])
	for l in SAVE.loadout:
		l.melee = int(l.melee); l.ranged = int(l.ranged)

func save_game() -> void:
	var f := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if f: f.store_string(JSON.stringify(SAVE))

func weapon_ok(w: Dictionary) -> bool:
	if not w.has("unlock") or w.unlock == null or w.unlock == "": return true
	if SAVE.has("beaten") and SAVE.beaten.get(w.unlock, false): return true
	return w.unlock == "verro" and int(SAVE.get("secret", 0)) > 0

func later(t: float, fn: Callable) -> void: timers.append({t = t, fn = fn})

func screen_to_world(sx: float, sy: float) -> Vector2:
	if view: return view.screen_to_world(Vector2(sx, sy))
	return Vector2(cam.x, cam.y)

# ============================================================
#  STANZE
# ============================================================
func _center(o: Dictionary) -> Vector2:
	return Vector2(o.x + o.w / 2, o.y + o.h / 2) if o.shape == "rect" else Vector2(o.x, o.y)

func _rad_of(type: String) -> float:
	var P: Dictionary = PROPS[type]
	return maxf(P.w, P.h) / 2.0 if P.shape == "rect" else (40.0 if type == "tree" else float(P.r))

func build_room(kind: String, zi: int, ri: int) -> Dictionary:
	var zone = D.SECRET_ZONE if kind == "secret" else (D.ZONES[zi] if zi >= 0 else null)
	var R := {kind = kind, zi = zi, ri = ri, zone = zone, x0 = 0.0, y0 = 0.0, x1 = ROOM_W, y1 = ROOM_H, obstacles = [], props = [], doors = [], lights = [], fog = [], pool = null, seed = randi_range(1, 9999), layout = ""}
	R.floor_kind = "villa" if kind == "hub" else zone.floor
	R.fv = (ri + int(run.get("fOff", 0))) % 3 if kind == "combat" and run != null else 0
	var add := func(type: String, x: float, y: float, extra := {}) -> Dictionary:
		var P: Dictionary = PROPS[type]
		var o := {type = type, shape = P.shape, low = P.get("low", false), water = P.get("water", false), walkable = P.get("walkable", false), isFloor = P.get("floor", false), light = P.get("light", false), fire = P.get("fire", false), seed = randi_range(0, 99)}
		o.merge(extra, true)
		if P.shape == "rect":
			o.w = float(extra.get("w", P.w)); o.h = float(extra.get("h", P.h)); o.x = x - o.w / 2; o.y = y - o.h / 2
		else:
			o.r = float(extra.get("r", P.r)); o.x = x; o.y = y
			if type == "tree": o.canopy = randf_range(60, 85)
		if type == "car":
			o.color = U.pick(CAR_COLS); o.burnt = randf() < 0.4
		# collisione grande quanto il modello 3D: niente personaggi dentro le fiancate di autobus e chioschi
		if P.shape == "rect" and not o.isFloor and not extra.has("h"):
			var fp := Models.footprint(prop_key(o))
			if fp.y > o.h * 1.15:
				var cy: float = o.y + o.h / 2
				o.h = minf(fp.y, o.h * 2.4); o.y = cy - o.h / 2
		R.props.append(o); R.obstacles.append(o)
		if o.light:
			var lc: String = "#ffa040" if type == "torch" else (zone.light if zone != null else "#ffd28a")
			R.lights.append({x = o.x, y = o.y - (108.0 if type == "lamp" else 66.0), r = 320.0 if type == "lamp" else 240.0, color = lc, flicker = o.fire, prop = o})
		return o
	var overlaps := func(x: float, y: float, rad: float) -> bool:
		if U.hyp(x - ROOM_W / 2, y - ROOM_H - 40) < 240: return true
		if y < 230 and (absf(x - ROOM_W * 0.33) < 140 or absf(x - ROOM_W * 0.67) < 140 or absf(x - ROOM_W / 2) < 140): return true
		for o in R.obstacles:
			var c := _center(o)
			var orr: float = maxf(o.w, o.h) / 2.0 if o.shape == "rect" else o.r
			if U.hyp(x - c.x, y - c.y) < rad + orr + 50: return true
		return false
	var scatter := func(types: Array, n: int, center_free := 230.0) -> void:
		var tries := 0
		while n > 0 and tries < 300:
			tries += 1
			var type: String = U.pick(types)
			var rad := _rad_of(type)
			var x := randf_range(140, ROOM_W - 140)
			var y := randf_range(240, ROOM_H - 150)
			if U.hyp(x - ROOM_W / 2, y - ROOM_H / 2) < center_free: continue
			if overlaps.call(x, y, rad): continue
			add.call(type, x, y); n -= 1
	if kind == "hub":
		add.call("fountain", 800, 540)
		add.call("negozio", 270, 400, {v = "armeria"}); add.call("negozio", 1330, 400, {v = "tiro"})
		add.call("negozio", 300, 790, {v = "bottega"})
		for q in [[560, 330], [1040, 330], [560, 860], [1040, 860]]: add.call("torch", q[0], q[1])
		add.call("hedge", 150, 950, {w = 300}); add.call("hedge", 1450, 950, {w = 300})
		add.call("tree", 120, 640); add.call("tree", 1480, 660); add.call("tree", 1500, 880)
		add.call("crate", 1250, 800); add.call("crate", 1310, 830); add.call("bench", 1000, 940)
		R.doors.append({x = ROOM_W / 2, reward = "start", open = true})
		return R
	if kind == "secret":
		for q in [[300, 330], [1300, 330], [300, 780], [1300, 780]]: add.call("crate", q[0], q[1])
		add.call("log", 520, 560); add.call("log", 1080, 560)
		for q in [[160, 250], [1440, 250], [160, 900], [1440, 900]]: add.call("torch", q[0], q[1])
		for i in 6: R.fog.append({x = randf_range(0, ROOM_W), y = randf_range(0, ROOM_H), r = randf_range(220, 380), vx = randf_range(-14, 14), vy = randf_range(-6, 6), a = randf_range(0.07, 0.12)})
		return R
	var props: Array = zone.props
	var zid: String = zone.id
	match zid:
		"super":
			for x in [200, 1400]: R.lights.append({x = x, y = 180.0, r = 420.0, color = "#e8f4ff"})
			R.lights.append({x = 800.0, y = 500.0, r = 500.0, color = "#e8f4ff"})
		"piscina": R.lights.append({x = 800.0, y = 480.0, r = 520.0, color = "#9fe8ff"})
		"caseificio":
			for q in [[180, 230], [1420, 230]]: R.lights.append({x = q[0], y = q[1], r = 380.0, color = "#fff0c0"})
		"sagra":
			for i in 7: R.lights.append({x = 140.0 + i * 220, y = 160.0 + (i % 2) * 40, r = 300.0, color = ["#ff8ae0", "#8ad8ff", "#ffe14a"][i % 3]})
	var ST = STRUTTURE.get(zid)
	var try_add := func(type: String, x: float, y: float, extra := {}):
		var P: Dictionary = PROPS[type]
		var hw: float = P.w / 2.0 if P.shape == "rect" else float(P.r)
		if x - hw < 110 or x + hw > ROOM_W - 110 or y < 240 or y > ROOM_H - 140 or overlaps.call(x, y, _rad_of(type) * 0.75): return null
		return add.call(type, x, y, extra)
	var no_lamp := props.filter(func(p): return p != "lamp")
	if kind == "boss":
		match zid:
			"super":
				for y in [330, 520, 710]:
					for x in [330, 1270]:
						if randf() < 0.85: add.call("shelf", x, y)
			"piscina":
				R.pool = add.call("pool", 800, 470, {w = 760, h = 380}); scatter.call(["deckchair", "umbrella", "chair", "deckchair"], 4, 420)
			"caseificio":
				for q in [[260, 330], [1340, 330], [260, 800], [1340, 800]]: add.call("vat", q[0], q[1])
			"sagra":
				# palco dell'orchestra (scenografia): pedana fino al muro, tre musicisti che suonano
				add.call("palco", 400, 115, {w = 400.0, h = 230.0})
				for q in [["sax", -112.0], ["cantante", 0.0], ["basso", 112.0]]: add.call("musico", 400 + q[1], 118, {v = q[0]})
				R.lights.append({x = 400.0, y = 150.0, r = 360.0, color = "#ff8ae0"})
				add.call("speaker", 1180, 250); add.call("longtable", 300, 800); add.call("longtable", 1300, 800)
			"comune":
				for q in [[350, 330], [1250, 330], [350, 760], [1250, 760]]: add.call("column", q[0], q[1])
			"sanlorenzo":
				add.call("pond", 1250, 330, {r = 110}); add.call("tree", 250, 300); add.call("tree", 300, 800); add.call("tree", 1350, 820)
			_: scatter.call(no_lamp, 4, 380)
	else:
		var fills := {"super": ["shelf", "shelf", "freezer", "pallet", "checkout"], "caseificio": ["wheelrack", "vat", "milkcan", "wheel", "milkcan", "vat"], "sagra": ["stand", "longtable", "longtable", "speaker"],
			"piscina": ["deckchair", "umbrella", "chair", "deckchair"], "sanlorenzo": ["tree", "tree", "reeds", "log", "bench", "reeds"]}
		var fill: Array = fills.get(zid, no_lamp)
		if zid == "piscina":
			R.pool = add.call("pool", U.pick([560, 800, 1040]), randf_range(470, 560), {w = U.pick([520, 440, 600]), h = U.pick([230, 260, 200])})
		if zid == "sanlorenzo":
			add.call("pond", U.pick([randf_range(420, 640), randf_range(960, 1180)]), randf_range(430, 640), {r = randf_range(110, 150)})
		var blocked := zid == "piscina" or zid == "sanlorenzo"
		var all_l := ["centro", "corridoio", "isole", "anello", "diagonale", "lati"].filter(func(k): return not (blocked and (k == "centro" or k == "anello")) and k != _lastLayout)
		var lay: String = U.pick(all_l)
		R.layout = lay; _lastLayout = lay
		var pts := []
		var C := Vector2(ROOM_W / 2, 540)
		match lay:
			"corridoio":
				var step := randf_range(190, 240)
				for y in [randf_range(320, 390), randf_range(690, 770)]:
					var gap := randi_range(1, 4)
					var i := 0
					var x := 220 + randf_range(0, 60)
					while x < ROOM_W - 200:
						if i != gap and randf() > 0.15: pts.append(Vector2(x, y + randf_range(-20, 20)))
						x += step; i += 1
			"isole":
				var anchors := []
				var want := randi_range(3, 4)
				for t in 200:
					if anchors.size() >= want: break
					var a := Vector2(randf_range(300, ROOM_W - 300), randf_range(330, ROOM_H - 230))
					if anchors.all(func(b): return a.distance_to(b) > 400): anchors.append(a)
				for a in anchors:
					pts.append(a)
					for k in randi_range(1, 2):
						var an := randf_range(0, TAU)
						pts.append(a + Vector2(cos(an) * 140, sin(an) * 95))
			"anello":
				var n := randi_range(8, 10)
				var skip := [randi_range(0, n - 1), randi_range(0, n - 1)]
				var off := randf_range(0, TAU)
				for i in n:
					if i in skip: continue
					var a := off + i * TAU / n
					pts.append(C + Vector2(cos(a) * randf_range(430, 500), sin(a) * randf_range(250, 290)))
			"diagonale":
				var dir := 1 if randf() < 0.5 else -1
				var x0 := 260.0 if dir > 0 else ROOM_W - 260
				var x1 := ROOM_W - x0
				var t := 0.0
				while t <= 1.001:
					if randf() > 0.2 and absf(t - 0.5) > 0.08: pts.append(Vector2(lerpf(x0, x1, t) + randf_range(-30, 30), lerpf(300, 820, t) + randf_range(-25, 25)))
					t += randf_range(0.12, 0.16)
				for k in 2:
					pts.append(Vector2(randf_range(1050, 1350) if dir > 0 else randf_range(250, 550), randf_range(300, 420)))
					pts.append(Vector2(randf_range(250, 550) if dir > 0 else randf_range(1050, 1350), randf_range(700, 820)))
			"lati":
				for x in [randf_range(250, 340), ROOM_W - randf_range(250, 340)]:
					var y := 300 + randf_range(0, 40)
					while y < ROOM_H - 170:
						if randf() > 0.2: pts.append(Vector2(x + randf_range(-30, 30), y))
						y += randf_range(140, 180)
		if lay == "centro": scatter.call(fill, randi_range(7, 10))
		else:
			for q in pts:
				for t in 4:
					if try_add.call(U.pick(fill), q.x, q.y) != null: break
			if R.props.size() < 5: scatter.call(fill, 5 - R.props.size(), 0.0)
		if zid == "comune" and lay != "lati":
			try_add.call("column", 450, 300); try_add.call("column", 1150, 300)
		if ST != null and ST.has("centro") and (lay == "centro" or lay == "anello"):
			var free := true
			for o in R.obstacles:
				var c := _center(o)
				if U.hyp(c.x - ROOM_W / 2, c.y - ST.cy) < 190: free = false
			if free: add.call(ST.centro, ROOM_W / 2 + randf_range(-30, 30), ST.cy, ST.get("extra", {}))
	# strutture renderizzate in Blender, sparse
	if ST != null:
		var sparse: Array = ST.sparse.duplicate()
		if ST.has("centro") and kind != "boss" and not (R.layout in ["centro", "anello"]) and randf() < 0.5: sparse.append(ST.centro)
		var n: int = mini(1, ST.n[0]) if kind == "boss" else randi_range(ST.n[0], ST.n[1])
		var tries := 0
		while n > 0 and tries < 250:
			tries += 1
			var type: String = U.pick(sparse)
			var x := randf_range(170, ROOM_W - 170)
			var y := randf_range(270, ROOM_H - 170)
			if U.hyp(x - ROOM_W / 2, y - ROOM_H / 2) < (380.0 if kind == "boss" else 250.0) or overlaps.call(x, y, _rad_of(type)): continue
			add.call(type, x, y, ST.get("extra", {}) if type == ST.get("centro", "") else {}); n -= 1
	# barili esplosivi
	if kind != "boss" and randf() < 0.55:
		var vars: Array = BARILI.get(zid, ["bidone"])
		var n2: int = U.pick([1, 2, 2, 3])
		var tries2 := 0
		while n2 > 0 and tries2 < 200:
			tries2 += 1
			var x := randf_range(200, ROOM_W - 200)
			var y := randf_range(290, ROOM_H - 190)
			if U.hyp(x - ROOM_W / 2, y - ROOM_H + 120) < 330 or overlaps.call(x, y, 30.0): continue
			add.call("barile", x, y, {variant = U.pick(vars), explosive = true}); n2 -= 1
	if not (zid in ["super", "piscina", "caseificio", "sagra"]):
		if R.lights.is_empty():
			for q in [[180, 230], [1420, 230], [180, 900], [1420, 900]]:
				var near := false
				for o in R.props:
					if U.hyp(o.x + o.get("w", 0.0) / 2 - q[0], o.y + o.get("h", 0.0) / 2 - q[1]) < 90: near = true
				if not near: add.call("lamp", q[0], q[1])
	if zid == "piscina":
		for q in [[180, 230], [1420, 230]]: add.call("lamp", q[0], q[1])
	for i in 6: R.fog.append({x = randf_range(0, ROOM_W), y = randf_range(0, ROOM_H), r = randf_range(200, 380), vx = randf_range(-14, 14), vy = randf_range(-6, 6), a = randf_range(0.05, 0.1)})
	return R

func _clear_room_state() -> void:
	enemies = []; projs = []; hazards = []; pickups = []; lobs = []; timers = []; bolts = []; decals = []; superFx = []
	boss = null; FX.clear(); roomCleared = false; combatAllowed = true; interact = []; hatch = null
	room_serial += 1

func enter_room() -> void:
	var zi: int = run.zone
	var ri: int = run.room
	var kind := "boss" if ri == ROOMS_PER_ZONE - 1 else "combat"
	room = build_room(kind, zi, ri)
	_clear_room_state()
	for i in players.size():
		var p = players[i]
		p.x = ROOM_W / 2 + (i - (players.size() - 1) / 2.0) * 70; p.y = ROOM_H - 60; p.vx = 0; p.vy = -200; p.swing = null; p.slash = []
		if p.down and kind == "boss":
			p.down = false; p.ghost = false; p.hp = roundf(p.maxHp * 0.3)
	cam.x = ROOM_W / 2; cam.y = ROOM_H - 200
	var zone: Dictionary = D.ZONES[zi]
	if kind == "boss":
		Music.set_mode("boss", zone.music)
		for p in players:
			if not p.down and p.hp < p.maxHp: p.heal(p.maxHp * 0.25)
		later(0.6, func(): FX.text(ROOM_W / 2, ROOM_H - 160, "Nonna Ines vi lancia un panino col salame: +25% salute", "#ff9aaa", 22))
		var info: Dictionary = D.BOSS_INFO[zone.boss]
		later(1.2, func():
			var by := 470.0 if zone.boss == "polpo" else 380.0
			boss = Boss.new(zone.boss, ROOM_W / 2, by)
			FX.burst_z(30, boss.x, boss.y, 60, zone.accent, 500, 0.9, 6); FX.kick(16); Sfx.play("boom")
		)
		card = {title = info.name, sub = info.title, t = 3.2, max = 3.2, boss = true}
	else:
		Music.set_mode("combat", zone.music)
		var nW := 2 if ri == 0 else 3
		var base := 3 + int(floor(tier(zi) * 0.6)) + ri
		waves = []
		for w in nW:
			var n := base + w + (2 if players.size() > 1 else 0)
			var list := []
			for i in n: list.append(U.pick(zone.enemies))
			waves.append(list)
		waveIdx = 0; waveDelay = 1.0
		if ri == 0: card = {title = zone.name.to_upper(), sub = zone.sub, t = 3.2, max = 3.2}
	if not pendingBoons.is_empty():
		var q := pendingBoons
		pendingBoons = []
		later(0.4, func(): open_boon_menu(q))

func spawn_wave() -> void:
	var list: Array = waves[waveIdx]
	waveIdx += 1
	var lvl: float = tier(run.zone) + run.room * 0.5
	for type in list:
		var x := 0.0
		var y := 0.0
		var tries := 0
		while true:
			x = randf_range(120, ROOM_W - 120); y = randf_range(200, ROOM_H - 140); tries += 1
			var near := false
			for p in players:
				if U.hyp(p.x - x, p.y - y) < 330: near = true
			if tries >= 50 or not (near or U.point_in_obstacle(x, y, room.obstacles)): break
		spawn_enemy(type, x, y, lvl)
	Sfx.play("spawn")

func spawn_enemy(type: String, x: float, y: float, lvl = null) -> Enemy:
	if lvl == null: lvl = tier(run.zone) if run != null else 0.0
	var k := 0
	while k < 60 and not D.ENEMIES[type].get("flying", false) and U.point_in_obstacle(x, y, room.obstacles):
		x = randf_range(120, ROOM_W - 120); y = randf_range(200, ROOM_H - 140); k += 1
	var e := Enemy.new(type, x, y, lvl)
	enemies.append(e)
	FX.burst(x, y, 14, "#9fff6a", 160, 0.7, 10, {type = "smoke", add = false})
	return e

func room_clear_check() -> void:
	if roomCleared or room.kind != "combat": return
	var alive := enemies.size()
	if waveIdx < waves.size():
		if alive <= (0 if waveIdx == 0 else 1):
			waveDelay -= dt
			if waveDelay <= 0:
				spawn_wave(); waveDelay = 1.2
		return
	if alive == 0: clear_room()

func reward_spot(dx := 0.0) -> Vector2:
	var L := players.filter(func(p): return p.alive and not p.down)
	if L.is_empty(): L = players
	var px := ROOM_W / 2
	var py := ROOM_H / 2
	if not L.is_empty():
		px = 0; py = 0
		for p in L:
			px += p.x; py += p.y
		px /= L.size(); py /= L.size()
	var a := atan2(ROOM_H / 2 - py, ROOM_W / 2 - px)
	var off := 110.0 if U.hyp(ROOM_W / 2 - px, ROOM_H / 2 - py) > 60 else 0.0
	var free := func(x: float, y: float) -> bool:
		if not (x > 90 and x < ROOM_W - 90 and y > 230 and y < ROOM_H - 90): return false
		for o in room.obstacles:
			if o.get("walkable", false) and not o.get("water", false): continue
			if o.shape == "rect":
				var cx := clampf(x, o.x, o.x + o.w)
				var cy := clampf(y, o.y, o.y + o.h)
				if U.hyp(x - cx, y - cy) < 55: return false
			elif U.hyp(x - o.x, y - o.y) < o.r + 55: return false
		return true
	var bx := px + cos(a) * off + dx
	var by := py + sin(a) * off
	if free.call(bx, by): return Vector2(bx, by)
	var ox := px + dx
	var oy := py
	var r := 70
	while r <= 700:
		var n := maxi(1, roundi(r / 15.0))
		for k in n:
			var x := ox + cos(float(k) / n * TAU + a) * r
			var y := oy + sin(float(k) / n * TAU + a) * r
			if free.call(x, y): return Vector2(x, y)
		r += 30
	return Vector2(ROOM_W / 2 + dx, ROOM_H / 2)

func _revive(p, frac: float) -> void:
	p.down = false; p.ghost = false; p.hp = roundf(p.maxHp * frac)

func clear_room() -> void:
	roomCleared = true
	Sfx.play("clear"); Music.set_mode("explore")
	FX.text(cam.x, cam.y - 150, "ZONA LIBERATA", "#ffe9a0", 44)
	for p in players:
		if p.down:
			_revive(p, 0.3); p.inv = 1.5; FX.text(p.x, p.y - 80, "RIANIMATO!", "#7fffd8", 26); Sfx.play("revive")
	for p in players:
		if p.brindisi: p.heal(p.brindisi)
	var rw = run.reward
	if rw != null and rw != "none":
		var q := reward_spot()
		pickups.append(Pickup.new(rw, q.x, q.y).still())
	if room.kind == "combat" and not run.get("secretSeen", false) and run.zone >= 1 and run.zone <= D.ZONES.size() - 2 and (forceSecret or randf() < 0.16 + run.zone * 0.035): spawn_hatch()
	make_doors()

func tier(zi: int) -> float: return zi * 6.0 / (D.ZONES.size() - 1)

func spawn_hatch() -> void:
	run.secretSeen = true
	var x := 0.0
	var y := 0.0
	var k := 0
	while true:
		x = randf_range(260, ROOM_W - 260); y = randf_range(340, ROOM_H - 220); k += 1
		if k >= 80 or not (U.point_in_obstacle(x, y, room.obstacles) or U.hyp(x - ROOM_W / 2, y - ROOM_H / 2 + 40) < 160): break
	hatch = {x = x, y = y}
	interact.append({x = x, y = y, r = 75.0, label = func(_p): return "Scendi nel tombino che grugnisce...", act = func(_p):
		if trans == null:
			Sfx.play("door"); transition(enter_secret)
	})
	later(1.4, func():
		FX.text(x, y - 70, "Un tombino grugnisce...", "#c8ff5a", 24); Sfx.play("tele")
	)

func enter_secret() -> void:
	room = build_room("secret", run.zone, run.room)
	_clear_room_state()
	for i in players.size():
		var p = players[i]
		p.x = ROOM_W / 2 + (i - (players.size() - 1) / 2.0) * 70; p.y = ROOM_H - 60; p.vx = 0; p.vy = -200; p.swing = null; p.slash = []
		if p.down: _revive(p, 0.3)
		if p.hp < p.maxHp: p.heal(p.maxHp * 0.25)
	cam.x = ROOM_W / 2; cam.y = ROOM_H - 200
	Music.set_mode("boss", D.SECRET_ZONE.music)
	later(0.6, func(): FX.text(ROOM_W / 2, ROOM_H - 160, "Che puzza! Meno male che hai la maschera... (+25% salute)", "#c8ff5a", 22))
	later(1.3, func():
		boss = Boss.new("verro", ROOM_W / 2, 400); FX.burst_z(30, boss.x, boss.y, 70, "#9fff6a", 520, 1.0, 7); FX.kick(18); Sfx.play("boom")
	)
	var info: Dictionary = D.BOSS_INFO.verro
	card = {title = info.name, sub = info.title, t = 3.4, max = 3.4, boss = true}

func make_doors() -> void:
	room.doors = []
	if room.kind == "boss":
		if run.zone < D.ZONES.size() - 1: room.doors.append({x = ROOM_W / 2, reward = "next", open = true})
	elif run.room == ROOMS_PER_ZONE - 2:
		room.doors.append({x = ROOM_W / 2, reward = "boss", open = true})
	else:
		var opts := ["boon", "besi", "cure", "boon"]
		opts.shuffle()
		var a: String = opts[0]
		var b: String = ""
		for o in opts:
			if o != a:
				b = o; break
		room.doors.append({x = ROOM_W * 0.33, reward = a, open = true})
		room.doors.append({x = ROOM_W * 0.67, reward = b, open = true})
	Sfx.play("door")

func use_door(d: Dictionary) -> void:
	if trans != null: return
	if d.reward == "start":
		transition(start_run); return
	transition(func():
		if d.reward == "next":
			run.zone += 1; run.room = 0; run.reward = "boon"
			SAVE.best = maxi(SAVE.best, run.zone); save_game()
			var h: float = SAVE.perm.get("heal", 0) * 0.15
			if h > 0:
				for p in players: p.heal(p.maxHp * h)
		else:
			run.room += 1; run.reward = "none" if d.reward == "boss" else d.reward
		enter_room()
	)

func transition(fn: Callable) -> void: trans = {t = 0.0, dur = 0.45, fn = fn, done = false}

# ============================================================
#  VILLA ANGELI
# ============================================================
func enter_hub() -> void:
	mode = "hub"; run = null; menu = null; boss = null
	room = build_room("hub", -1, 0)
	_clear_room_state()
	combatAllowed = false; roomCleared = true
	for i in players.size():
		var p = players[i]
		p.reset_run(); p.x = ROOM_W / 2 + (i - (players.size() - 1) / 2.0) * 70; p.y = ROOM_H - 120
	cam.x = ROOM_W / 2; cam.y = ROOM_H / 2
	Music.set_mode("hub", 45)
	npcs = hub_npcs()
	for n in npcs: room.obstacles.append({shape = "circle", x = n.x, y = n.y, r = 16.0})
	interact = hub_interact()

func save_loadout(p) -> void:
	SAVE.loadout[p.idx] = {melee = p.meleeIdx, ranged = p.rangedIdx}; save_game()

func start_run() -> void:
	SAVE.runs += 1; save_game()
	mode = "run"
	run = {zone = 0, room = 0, reward = "boon", besi = 0, kills = 0, time = 0.0, fOff = randi_range(0, 2), secretSeen = false}
	for p in players: p.reset_run()
	if SAVE.perm.get("boon", 0): pendingBoons = players.duplicate()
	enter_room()

# ============================================================
#  COMBATTIMENTO
# ============================================================
func nearest_player(e):
	var b = null
	var bd := 1e9
	for p in players:
		if p.alive:
			var d := U.dist(p, e)
			if d < bd:
				bd = d; b = p
	return b

const BARILI := {"resid": ["gpl", "bidone"], "piazza": ["tanica", "gpl"], "florida": ["gpl", "fuochi"], "sanlorenzo": ["bidone", "tanica"], "caseificio": ["gpl", "biogas"],
	"super": ["tanica", "bidone"], "piscina": ["cloro"], "sagra": ["fuochi", "gpl"], "comune": ["tanica", "bidone"], "porcilaia": ["biogas"]}
const BARILE_COL := {bidone = "#c8281e", gpl = "#ec7a1a", tanica = "#d02018", cloro = "#1a5ab8", fuochi = "#8a5a2a", biogas = "#3a6a2a"}
const BREAKABLE := {barile = 1, bin = 30, cone = 14, barrier = 34, bench = 44, table = 38, chair = 18, deckchair = 24, plant = 20, milkcan = 24, wheel = 40, crate = 30, pallet = 34, speaker = 44, log = 50}
const DEBRIS := {bin = "#4a5a4a", cone = "#ff7a2a", barrier = "#e8e0d0", bench = "#8a5a3a", table = "#9a6a3a", chair = "#f0f0f0", deckchair = "#3ab0e0", plant = "#3a8a3a", milkcan = "#d0d4d8", wheel = "#e8c060", crate = "#a07a4a", pallet = "#b08a5a", speaker = "#2a2a30", log = "#6a4a2a"}

func breakables() -> Array:
	if mode != "run" or room == null: return []
	var l := []
	for o in room.props:
		if not BREAKABLE.has(o.type) or o.get("broken", false): continue
		if not o.has("_hb"):
			var hb := Ent.new()
			var rect: bool = o.shape == "rect"
			hb.prop = o
			hb.x = o.x + o.w / 2 if rect else o.x
			hb.y = o.y + o.h / 2 if rect else o.y
			hb.r = minf(o.w, o.h) / 2 + 8 if rect else o.r
			o._hb = hb
		l.append(o._hb)
	return l

func targets() -> Array: return hittables() + breakables()

func damage_prop(o: Dictionary, dmg: float, ang := 0.0, src = null) -> void:
	if o.get("broken", false): return
	if o.get("explosive", false):
		arm_barrel(o, 3.0, src); return
	if not o.has("hp"): o.hp = BREAKABLE[o.type] * (1 + (run.zone * 0.1 if run != null else 0.0))
	o.hp -= dmg; o.hitT = 0.25; o.hitAng = ang
	var h = o._hb
	FX.burst_z(20, h.x, h.y, 5, DEBRIS.get(o.type, "#8a7a6a"), 220, 0.5, 4, {type = "chunk", add = false, grav = 700.0, ang = ang, spread = 1.2})
	Sfx.play("ehit")
	if o.hp <= 0: break_prop(o)

func arm_barrel(o: Dictionary, fuse: float, src) -> void:
	if o.has("fuse"):
		if fuse < o.fuse: o.fuse = fuse
		return
	o.fuse = fuse; o.fuseMax = fuse; o.beep = 0.0; o.armer = src if src != null else (players[0] if not players.is_empty() else null)
	FX.text(o.x, o.y - 70, "!", "#ff3a2a", 34, true); Sfx.play("tele")

func barrel_rad(o: Dictionary) -> float:
	var v: String = o.get("variant", "bidone")
	return 200.0 if v == "gpl" else (185.0 if v == "fuochi" else 170.0)

func update_barrels(d: float) -> void:
	if room == null: return
	for o in room.props.duplicate():
		if not o.has("fuse") or o.get("broken", false): continue
		o.fuse -= d; o.beep -= d
		var k: float = 1 - o.fuse / o.fuseMax
		if o.beep <= 0:
			o.beep = 0.08 + o.fuse * 0.16; Sfx.beep(600 + k * 900)
		if randf() < d * 30: FX.add({x = o.x + randf_range(-6, 6), y = o.y, z = 46, vx = randf_range(-90, 90), vy = randf_range(-160, -60), grav = 400.0, life = randf_range(0.2, 0.4), size = randf_range(2, 3), color = U.pick(["#ffe08a", "#ffb02a", "#ffffff"]), type = "spark"})
		if randf() < d * 6: FX.add({x = o.x + randf_range(-5, 5), y = o.y, z = 48, vx = randf_range(-10, 10), vy = randf_range(-50, -30), life = randf_range(0.6, 1), size = randf_range(8, 12), type = "smoke", color = "#555", add = false})
		if o.fuse <= 0: explode_barrel(o)

func _remove_prop(o: Dictionary) -> void:
	o.broken = true
	room.props.erase(o); room.obstacles.erase(o)
	for l in room.lights.duplicate():
		if l.get("prop") == o: room.lights.erase(l)

func explode_barrel(o: Dictionary) -> void:
	var v: String = o.get("variant", "bidone")
	var col: String = BARILE_COL[v]
	var src = o.get("armer")
	var zoneMul = 1 + (run.zone * 0.15 if run != null else 0.0)
	var rad := barrel_rad(o)
	var dmg = 95 * zoneMul
	_remove_prop(o)
	var x: float = o.x
	var y: float = o.y
	for e in hittables():
		var d := U.hyp(e.x - x, e.y - y)
		if d < rad + e.r * 0.5: damage_enemy(e, dmg * (1.0 if d < rad * 0.5 else 0.7), src, {ang = atan2(e.y - y, e.x - x), knock = 700, noCrit = true, fin = true})
	for p in players:
		if p.alive and U.hyp(p.x - x, p.y - y) < rad * 0.85: p.hurt(16, null, {barrel = true})
	for b in breakables():
		if U.hyp(b.x - x, b.y - y) > rad + b.r: continue
		if b.prop.get("explosive", false): arm_barrel(b.prop, 0.25 + randf() * 0.2, src)
		else: damage_prop(b.prop, 999, atan2(b.y - y, b.x - x))
	superFx.append({t = 0.0, dur = 0.9, add = true, draw = func(pen: Pen, f):
		var t: float = f.t
		var k := minf(1, t / 0.12)
		var fade := maxf(0, 1 - t / f.dur)
		var fr := rad * (0.35 + 0.75 * k)
		var fy := y - 30 - t * 60
		pen.glow(x, fy, fr * 1.2, Color(1, 0.75, 0.35, 0.95 * fade))
		pen.glow(x, fy, fr * 0.5, Color(1, 1, 0.9, 0.9 * fade))
		var sa := maxf(0, 1 - t / 0.35)
		var sr := rad * (0.2 + 1.4 * minf(1, t / 0.35))
		pen.ell_stroke(x, y, sr, sr * 0.45, Color(1, 0.9, 0.67, 0.9 * sa), 10 * sa + 1)
	})
	FXS.play("acid" if v == "cloro" or v == "biogas" else "explosion", x, y, {add = false, scale = rad / 70, speed = 1.7})
	FXS.play("explosion", x, y - 20, {add = true, scale = rad / 95, speed = 2.2, alpha = 0.8})
	FX.burst_z(30, x, y, 40, "#ffb02a", 620, 0.6, 4, {type = "spark"})
	FX.burst_z(30, x, y, 16, col, 520, 1.1, 8, {type = "chunk", add = false, grav = 1000.0})
	for i in 14:
		var a := randf_range(0, TAU)
		var dd := randf_range(0, rad * 0.6)
		FX.add({x = x + cos(a) * dd, y = y + sin(a) * dd * 0.5, z = 20, vx = randf_range(-40, 40), vy = randf_range(-110, -40), life = randf_range(1.2, 2.2), size = randf_range(18, 34), type = "smoke", color = U.pick(["#3a3430", "#4a4440", "#2a2624"]), add = false, drag = 1.0})
	for i in 18:
		var a := randf_range(0, TAU)
		var dd := randf_range(0, rad * 0.7)
		FX.add({x = x + cos(a) * dd, y = y + sin(a) * dd * 0.5, vx = 0.0, vy = randf_range(-60, -20), life = randf_range(0.6, 1.6), size = randf_range(3, 6), color = U.pick(["#ff8a2a", "#ffcf4a", "#ff5a1a"]), drag = 2.0})
	if v == "fuochi":
		for i in 70:
			var a := randf_range(-PI, 0)
			var s := randf_range(300, 900)
			FX.add({x = x, y = y, z = 30, vx = cos(a) * s * 0.7, vy = sin(a) * s, grav = 500.0, life = randf_range(0.6, 1.3), size = randf_range(2, 4), color = U.pick(["#ff3a5a", "#3ad8ff", "#ffe14a", "#7aff6a", "#ff8ae0", "#ffffff"]), type = "spark", drag = 1.2})
		for i in 4:
			later(0.25 + i * 0.18, func():
				var bx := x + randf_range(-160, 160)
				var by := y - randf_range(140, 260)
				FX.burst(bx, by, 26, U.pick(["#ff3a5a", "#3ad8ff", "#ffe14a", "#ff8ae0"]), 300, 0.7, 3, {type = "spark", grav = 200.0}); FX.ring(bx, by, 60, "#ffffff", 0.25, 3); Sfx.play("crit")
			)
	elif v == "tanica":
		add_hazard(Hazard.new({type = "circle", kind = "puddle", x = x, y = y, r = rad * 0.6, delay = 0, dur = 3, tick = 0.4, dmg = 8 * zoneMul, team = "player", color = "#ff7a1a", owner = src, knock = 0}))
		burn_zone(x, y, rad * 0.6, 3)
	elif v == "cloro" or v == "biogas":
		var gc := "#c8ffe8" if v == "cloro" else "#8adc3a"
		add_hazard(Hazard.new({type = "circle", kind = "puddle", x = x, y = y, r = rad * 0.75, delay = 0, dur = 4, tick = 0.5, dmg = 7 * zoneMul, slow = 0.4, team = "player", color = gc, owner = src, knock = 0}))
		for i in 16:
			var a := randf_range(0, TAU)
			var dd := randf_range(0, rad * 0.7)
			FX.add({x = x + cos(a) * dd, y = y + sin(a) * dd * 0.5, vx = randf_range(-20, 20), vy = randf_range(-30, -10), life = randf_range(2, 3.5), size = randf_range(22, 40), type = "smoke", color = gc, add = false, drag = 0.5})
	elif v == "gpl":
		FX.ring_z(30, x, y, rad * 1.6, "#9ad8ff", 0.4, 6)
	_add_decal({x = x, y = y, r = rad * 0.55, a = randf_range(0, TAU), scorch = true})
	var L := {x = x, y = y - 40, r = rad * 3, color = "#ffb050", flash = true}
	var R = room
	R.lights.append(L)
	later(0.35, func(): R.lights.erase(L))
	FX.shock(x, y - 20, rad * 6, 1.3, 0.6); FX.kick(20); FX.stop(0.05); FX.flash = 0.22; FX.flashColor = "#ffa040"
	Sfx.play("barrel")

# lampo di luce vera nella scena 3D (colpi forti, uccisioni, spari): dura dur secondi
func light_pulse(x: float, y: float, color: String, r: float, dur: float, k := 1.0) -> void:
	if room == null: return
	var R = room
	var n := 0
	for l in R.lights:
		if l.get("flash", false): n += 1
	if n >= 6: return
	var L := {x = x, y = y - 40, r = r, color = color, flash = true, k = k, born = time, dur = dur}
	R.lights.append(L)
	later(dur, func(): R.lights.erase(L))

func _add_decal(d: Dictionary) -> void:
	decals.append(d)
	if decals.size() > 60: decals.pop_front()

func burn_zone(x: float, y: float, r: float, dur: float) -> void:
	for i in ceili(dur / 0.15):
		later(i * 0.15, func():
			for k in 3:
				var a := randf_range(0, TAU)
				var d := randf_range(0, r)
				FX.add({x = x + cos(a) * d, y = y + sin(a) * d * 0.55, vx = randf_range(-10, 10), vy = randf_range(-90, -50), life = randf_range(0.3, 0.6), size = randf_range(4, 8), color = U.pick(["#ffb02a", "#ff6a1a", "#ffe08a"]), drag = 1.0})
		)

func break_prop(o: Dictionary) -> void:
	var h = o._hb
	var col: String = DEBRIS.get(o.type, "#8a7a6a")
	_remove_prop(o)
	FX.burst_z(20, h.x, h.y, 16, col, 380, 0.9, 7, {type = "chunk", add = false, grav = 900.0})
	FX.burst_z(20, h.x, h.y, 8, "#d8cdb8", 140, 0.8, 14, {type = "smoke", add = false})
	FXS.play("poof", h.x, h.y, {add = false, scale = maxf(0.6, h.r / 30), speed = 1.4, alpha = 0.9})
	FX.kick(4); Sfx.play("crash")
	_add_decal({x = h.x, y = h.y, r = h.r * 0.7, a = randf_range(0, TAU), debris = col})
	var r := randf()
	if r < 0.45:
		for i in randi_range(1, 3): pickups.append(Pickup.new("coin", h.x, h.y, 1))
	elif r < 0.7: pickups.append(Pickup.new("cura", h.x, h.y, 8))

func hittables() -> Array:
	var l := enemies.filter(func(e): return not e.dead and e.state != "spawn")
	if boss != null and not boss.dead: l.append(boss)
	return l

func auto_aim_target(p, aim: float):
	var best = null
	var bs := 1e9
	for e in hittables():
		var d := U.dist(p, e)
		if d > 520: continue
		var da := absf(U.ang_diff(aim, U.ang_to(p, e)))
		if da > 0.65: continue
		var s := da * 300 + d
		if s < bs:
			bs = s; best = e
	return best

func add_proj(p): projs.append(p); return p
func add_hazard(h): hazards.append(h); return h

func enemy_shot(x: float, y: float, ang: float, spd: float, dmg: float, o := {}) -> Proj:
	var d := {x = x, y = y, vx = cos(ang) * spd, vy = sin(ang) * spd, r = 9.0, dmg = dmg, team = "enemy", life = 4.0, z = 22.0}
	d.merge(o, true)
	return add_proj(Proj.new(d))

# h0: quota da cui parte (la mano di chi lancia)
func lob(x: float, y: float, tx: float, ty: float, T: float, r: float, dmg: float, kind = null, color = null, h0 := 30.0) -> void:
	lobs.append({x0 = x, y0 = y, x1 = tx, y1 = ty, T = T, t = 0.0, kind = kind, color = color, h0 = h0})
	if r > 0: add_hazard(Hazard.new({type = "circle", kind = "lob", x = tx, y = ty, r = r, delay = T, dmg = dmg, color = color if color != null else "#ff7a3a"}))

func clear_enemy_shots(p, r: float) -> void:
	for pr in projs:
		if pr.team == "enemy" and U.dist(pr, p) < r:
			pr.dead = true; FX.burst_z(pr.z, pr.x, pr.y, 3, "#7fffd8", 100, 0.3, 3)

# scia della schivata: copie del personaggio che svaniscono + striscia di luce
func afterimage(p) -> void:
	var key: String = p.sprite if p.sprite != "" else "giocatore%d" % (p.idx + 1)
	var s: float = p.r / 16.0 * CHAR_SCALE
	var flip := cos(p.aim) < 0
	var f := time * 14
	var prev = p._trail
	p._trail = Vector2(p.x, p.y)
	var lc: Color = U.col(p.lensHex)
	FX.add({type = "ghost", x = p.x, y = p.y, life = 0.34, drag = 0.0, add = true, color = p.lensHex, draw = func(pen: Pen, q, t):
		pen.alpha = t * 0.6
		pen.spr(key, "dash", f, q.x, q.y, s * (1 + (1 - t) * 0.12), flip, lc)
	})
	if prev != null and U.hyp(p.x - prev.x, p.y - prev.y) < 80:
		FX.add({type = "ghost", x = p.x, y = p.y, z = 30, x0 = prev.x, y0 = prev.y, life = 0.3, drag = 0.0, add = true, color = p.lensHex, draw = func(pen: Pen, q, t):
			pen.alpha = t * 0.9
			for wa in [[26 * t, 0.18], [10 * t, 0.45], [4 * t, 0.9]]:
				pen.line(q.x0, q.y0, q.x, q.y, Color(lc, wa[1]), maxf(0.5, wa[0]))
		})
	if randf() < 0.7: FX.add({x = p.x + randf_range(-10, 10), y = p.y, z = randf_range(10, 60), vx = randf_range(-40, 40), vy = randf_range(-60, -10), life = randf_range(0.25, 0.5), size = randf_range(2, 3.5), color = p.lensHex, drag = 2.0})

func add_besi(v: float) -> void:
	var m = 1 + 0.15 * SAVE.perm.get("besi", 0)
	var g := maxi(1, roundi(v * m))
	SAVE.besi += g
	if run != null: run.besi += g
	besiPulse = 0.3

func damage_enemy(e, dmg: float, src, o := {}) -> void:
	if e.dead or e.state == "spawn": return
	if o.get("melee", false) and src is Player: src.add_super(dmg)
	var crit := false
	var ang: float = o.get("ang", 0.0)
	if src is Player:
		if src.execute and e.hp / e.maxHp < 0.3: dmg *= 1 + src.execute
		if src.firstStrike and e.hp >= e.maxHp: dmg *= 1 + src.firstStrike
		if src.lastStand and src.hp / src.maxHp < 0.35: dmg *= 1 + src.lastStand
		if src.aged and run != null: dmg *= 1 + src.aged * run.zone
		if not o.get("noCrit", false) and randf() < src.crit:
			crit = true; dmg *= 2.5
	if e.def != null and e.def.get("armor", 0) and o.has("ang") and (o.get("melee", false) or o.get("ranged", false)) and absf(U.ang_diff(e.face, ang + PI)) < 1.15:
		dmg *= 1 - e.def.armor
		if time - e.blockT > 0.5:
			e.blockT = time; FX.text(e.x, e.y - 80, "PARATO!", "#cfd8e0", 18); FX.burst_z(30, e.x + cos(e.face) * 20, e.y, 8, "#e0e8f0", 260, 0.25, 3, {type = "spark"}); Sfx.play("deny")
	e.hp -= dmg; e.flash = 0.1
	var kb: float = o.get("knock", 100) * (0.08 if e.isBoss else 1.0)
	e.kx += cos(ang) * kb; e.ky += sin(ang) * kb
	if e.isBoss and e.id == "giostra":
		var kids = e.kids.filter(func(k): return k.alive)
		if not kids.is_empty(): U.pick(kids).hurt = 0.15
	FX.text(e.x, e.y - (90 if e.isBoss else 55), roundi(dmg), "#ffe14a" if crit else ("#cfe8ff" if o.get("ranged", false) else "#ffffff"), 30 if crit else 20, crit)
	var goo := "#ccc" if e.look != null and e.look.get("kind", "") == "cart" else "#8fdc4a"
	FX.burst_z(25, e.x, e.y, 14 if crit else 7, goo, 260, 0.45, 4, {ang = ang, spread = 0.8, add = false, grav = 400.0})
	FX.burst_z(25, e.x, e.y, 5, "#fff6c0", 340, 0.18, 2, {ang = ang, spread = 0.6, type = "spark"})
	if not o.get("chained", false): FXS.play("crit" if crit else "hit", e.x - cos(ang) * e.r * 0.6, e.y - sin(ang) * e.r * 0.6, {ang = ang, oy = 45 if e.isBoss else 25, scale = 0.95 if crit else (0.9 if o.get("fin", false) else 0.7), speed = 1.3})
	Sfx.play("crit" if crit else "hit")
	if crit or o.get("fin", false) or o.get("charged", false): light_pulse(e.x, e.y, "#fff0c8", 200.0, 0.09, 1.2)
	if o.get("charged", false): FXS.play("impact", e.x, e.y, {ang = ang, oy = 45 if e.isBoss else 25, scale = 1.1, speed = 1.3, add = true})
	if o.get("melee", false):
		FX.stop(0.075 if o.get("fin", false) else 0.035); FX.kick(7 if o.get("fin", false) else 3)
		if o.get("fin", false): FX.shock(e.x, e.y - 20, 260, 0.5, 0.3)
	if o.get("melee", false) and src is Player and src.burn:
		e.burnT = 3; e.burnDps = src.burn; e.burnSrc = src; e.poisoned = false
	if o.get("poison", 0):
		e.burnDps = maxf(e.burnDps if e.poisoned and e.burnT > 0 else 0.0, o.poison); e.burnT = 3; e.burnSrc = src; e.poisoned = true; e.bleeding = o.get("bleed", false)
	if o.get("ranged", false) and src is Player and src.freeze and not e.isBoss:
		e.slowT = 2; e.slow = src.freeze
	if o.get("slow", 0) and not e.isBoss:
		var prev_slow = e.slow if e.slowT > 1.5 else 0.0
		e.slowT = maxf(e.slowT, 1.5); e.slow = maxf(prev_slow, o.slow)
	if src is Player and src.chain and not o.get("chained", false) and (o.get("melee", false) or o.get("ranged", false)):
		var best = null
		var bd := 240.0
		for t in hittables():
			if t != e:
				var d := U.dist(t, e)
				if d < bd:
					bd = d; best = t
		if best != null:
			bolts.append({x0 = e.x, y0 = e.y - 25, x1 = best.x, y1 = best.y - 25, t = 0.15})
			FXS.play("zap", best.x, best.y, {oy = 25, scale = 0.8, speed = 1.4})
			damage_enemy(best, src.chain, src, {ang = U.ang_to(e, best), knock = 50, chained = true, noCrit = true})
	if e.state == "wind" and o.get("fin", false) and not e.isBoss:
		e.state = "recover"; e.st = 0.5
	if e.hp <= 0:
		if e.isBoss: kill_boss(e)
		else: kill_enemy(e, src)

func kill_enemy(e, src, exploded := false) -> void:
	if e.dead: return
	e.dead = true
	FX.burst_z(20, e.x, e.y, 22, "#7fcf3a", 320, 0.7, 6, {add = false, grav = 500.0})
	FX.burst_z(20, e.x, e.y, 10, "#5a7a3a", 220, 0.8, 7, {type = "chunk", add = false, grav = 600.0})
	FX.burst_z(20, e.x, e.y, 6, "#9fff6a", 120, 0.9, 16, {type = "smoke", add = false})
	_add_decal({x = e.x + randf_range(-6, 6), y = e.y + randf_range(-4, 4), r = randf_range(14, 26), a = randf_range(0, TAU)})
	Sfx.play("die")
	light_pulse(e.x, e.y, "#9fff6a", 220.0, 0.14, 0.9)
	FXS.play("splash" if room != null and room.zone != null and room.zone.id == "piscina" else "acid", e.x, e.y + 4, {add = false, scale = clampf(e.r / 26, 0.6, 1.4), speed = 1.4})
	if run != null: run.kills += 1
	if not exploded:
		var n: int = e.def.get("besi", 0)
		if n == 0 and randf() < 0.3: n = 1
		for i in n: pickups.append(Pickup.new("coin", e.x, e.y, 1))
	if e.def.get("split") != null and not exploded:
		var sp: Dictionary = e.def.split
		var lvl := tier(run.zone) if run != null else 0.0
		for i in sp.n:
			var a: float = i * TAU / sp.n + randf_range(-0.3, 0.3)
			var c := spawn_enemy(sp.type, e.x + cos(a) * 30, e.y + sin(a) * 24, lvl)
			c.st = 0.35; c.kx = cos(a) * 300; c.ky = sin(a) * 300
	if src is Player:
		if src.lifesteal: src.heal(src.lifesteal)
		for i in int(src.confetti):
			var a := randf_range(0, TAU)
			add_proj(Proj.new({x = e.x, y = e.y, vx = cos(a) * 380, vy = sin(a) * 380, r = 8, dmg = 9 * src.rangedMul, team = "player", life = 1.3, kind = "note", color = U.pick(["#ff8ae0", "#8ad8ff", "#ffe14a"]), owner = src, homing = 7, z = 22}))
		if src.poisonCloud: add_hazard(Hazard.new({type = "circle", kind = "gas", x = e.x, y = e.y, r = 75, delay = 0, dur = 2.2, tick = 0.5, dmg = src.poisonCloud, team = "player", color = "#6aff8a", owner = src}))

func kill_boss(b) -> void:
	if b.dead: return
	b.dead = true
	Sfx.play("bossdie"); FX.kick(26); FX.shock(b.x, b.y - 30, 2000, 2, 1.2); timeScale = 0.25
	later(0.6, func(): timeScale = 1.0)
	for i in 6:
		later(i * 0.12, func():
			FX.burst_z(randf_range(10, 80), b.x + randf_range(-40, 40), b.y, 40, U.pick(["#9fff6a", "#ffe14a", "#ff8a3a"]), 600, 1.0, 7); FX.ring_z(30, b.x, b.y, 300 + i * 40, "#ffe9a0", 0.6, 10)
		)
	for e in enemies: kill_enemy(e, null, true)
	projs = projs.filter(func(p): return p.team != "enemy"); hazards = []
	b.say("Noooo...!")
	roomCleared = true
	var zi: int = run.zone
	for i in 25 + zi * 6: pickups.append(Pickup.new("coin", b.x, b.y, 1))
	var last: bool = zi == D.ZONES.size() - 1 and b.id != "verro"
	for p in players:
		if p.brindisi and p.alive: p.heal(p.brindisi)
	if not SAVE.has("beaten"): SAVE.beaten = {}
	var first_kill: bool = not SAVE.beaten.get(b.id, false)
	SAVE.beaten[b.id] = true; save_game()
	var unlocked = (D.WEAPONS.melee + D.WEAPONS.ranged).filter(func(w): return w.get("unlock", "") == b.id and b.id != "verro")
	if first_kill and not unlocked.is_empty():
		later(2.4, func():
			card = {title = "NUOVE ARMI SBLOCCATE", sub = " e ".join(unlocked.map(func(w): return w.name)) + ": le trovi sulle rastrelliere di Villa Angeli", t = 4.5, max = 4.5}; Sfx.play("revive")
		)
	if b.id == "verro": secret_win()
	later(1.2, func():
		if last:
			var q := reward_spot()
			pickups.append(Pickup.new("antidoto", q.x, q.y).still())
		else:
			var q1 := reward_spot(-80)
			var q2 := reward_spot(80)
			pickups.append(Pickup.new("boon", q1.x, q1.y).still()); pickups.append(Pickup.new("cure", q2.x, q2.y).still())
		for p in players:
			if p.down:
				_revive(p, 0.4); FX.text(p.x, p.y - 80, "RIANIMATO!", "#7fffd8", 26)
		Music.set_mode("explore"); Sfx.play("clear")
		make_doors()
		FX.text(ROOM_W / 2, ROOM_H / 2 - 150, "%s SCONFITTO!" % b.name, "#ffe14a", 40)
	)
	boss = b
	later(2.0, func():
		if boss == b: boss = null
	)

func secret_win() -> void:
	var first: bool = not SAVE.get("secret", 0)
	SAVE.secret = int(SAVE.get("secret", 0)) + 1; save_game()
	for i in 30: pickups.append(Pickup.new("coin", ROOM_W / 2, 420, 1))
	later(2.2, func():
		if first:
			card = {title = "ARMA SEGRETA SBLOCCATA", sub = "La Mannaia del Norcino ti aspetta sulla rastrelliera di Villa Angeli", t = 4.0, max = 4.0}; Sfx.play("revive")
		else: FX.text(ROOM_W / 2, ROOM_H / 2 - 110, "Verro Zero abbattuto %d volte!" % SAVE.secret, "#c8ff5a", 26)
	)

func collect_reward(pk, _p) -> void:
	pk.dead = true
	match pk.type:
		"boon": open_boon_menu(players.filter(func(q): return q.alive))
		"besi":
			var v: int = 25 + run.zone * 10
			add_besi(v); FX.text(pk.x, pk.y - 60, "+%d Bèsi" % v, "#ffd23a", 32); Sfx.play("buy")
		"cure":
			for q in players:
				if q.alive: q.heal(q.maxHp * 0.4)
			FX.text(pk.x, pk.y - 60, "Cotechino con purè! +40% salute", "#ff9aaa", 26); Sfx.play("heal")
		"antidoto": win()
	FX.burst_z(20, pk.x, pk.y, 40, "#ffe9a0", 400, 0.8, 5); FX.ring(pk.x, pk.y, 160, "#ffe9a0", 0.5, 8)

# ---------- menu potenziamenti ----------
func open_boon_menu(queue: Array) -> void:
	queue = queue.filter(func(q): return q != null)
	if queue.is_empty(): return
	var p = queue[0]
	var avail := []
	for b in D.BOONS:
		if p.boons.get(b.id, []).size() >= b.max: continue
		if b.get("zone") != null and run.zone < D.ZONES.find_custom(func(z): return z.id == b.zone): continue
		avail.append(b)
	avail.shuffle()
	var choices := []
	for b in avail.slice(0, 3):
		var r := randf() * 100
		var rar := 0
		if r < D.RARITY[2].w + run.zone * 1.5: rar = 2
		elif r < D.RARITY[2].w + D.RARITY[1].w + run.zone * 2: rar = 1
		choices.append({b = b, rar = rar})
	menu = {type = "boon", p = p, queue = queue.slice(1), choices = choices, sel = 0, t = 0.0, hover = -1}
	Sfx.play("boon")

func pick_boon(c: Dictionary) -> void:
	var m = menu
	var p = m.p
	if not p.boons.has(c.b.id): p.boons[c.b.id] = []
	p.boons[c.b.id].append(c.rar)
	p.recalc()
	if c.b.id == "maxHp": p.heal(c.b.vals[c.rar])
	if c.b.id == "ammo": p.ammo = p.ammoMax
	if c.b.id == "dashCharge": p.dashCharges = p.dashMax
	var pc: String = D.PATRONS[c.b.patron].color
	FX.text(p.x, p.y - 90, c.b.name + "!", pc, 28)
	FX.burst_z(30, p.x, p.y, 40, pc, 380, 0.8, 5); FX.ring(p.x, p.y, 140, pc, 0.5, 8)
	Sfx.play("buy")
	menu = null
	if not m.queue.is_empty(): later(0.25, func(): open_boon_menu(m.queue))

func win() -> void:
	SAVE.wins += 1; SAVE.best = D.ZONES.size(); save_game()
	record_end(true); mode = "win"; deathT = 0; Music.set_mode("hub", 52)
	Sfx.play("revive")

func die() -> void:
	record_end(false); mode = "dead"; deathT = 0; save_game(); Music.set_mode("hub", 40)

# ============================================================
#  UPDATE
# ============================================================
func _process(raw: float) -> void:
	raw = minf(0.05, raw)
	Inp.poll()
	update(raw)
	Inp.end_frame()

func update(raw: float) -> void:
	time += raw
	FX.update(0.0 if menu != null else raw)
	if Inp.key_p("KeyM"): Sfx.toggle_mute()
	if trans != null:
		var t = trans
		t.t += raw
		if not t.done and t.t >= t.dur:
			t.done = true; t.fn.call()
		if t.t >= t.dur * 2 and trans == t: trans = null
	if card != null:
		card.t -= raw
		if card.t <= 0: card = null
	if besiPulse > 0: besiPulse = maxf(0, besiPulse - raw)
	if superBanner != null:
		superBanner.t += raw
		if superBanner.t > 1.4: superBanner = null
	if mode == "title":
		var j := Inp.join_presses()
		if not j.is_empty():
			players = [Player.new(0, j[0])]
			if j[0] == "kb2": Inp.kb2Active = true
			transition(enter_hub); mode = "titleout"
		return
	if mode == "titleout": return
	if mode == "dead" or mode == "win":
		deathT += raw
		if deathT > 1.2 and Inp.menu().ok:
			mode = "busy"; transition(enter_hub)
		return
	if mode == "busy": return
	if menu != null:
		update_menu(raw); return
	for p in players:
		if Inp.read(p.dev).startP:
			menu = {type = "pause", sel = 0, dev = p.dev, t = 0.0, hover = -1}; Sfx.play("select"); return
	if mode == "hub" and players.size() < 2:
		for d in Inp.join_presses():
			if players.any(func(p): return p.dev == d): continue
			if d == "kb" and players[0].dev == "kb2": continue
			var np := Player.new(players.size(), d)
			np.x = players[0].x + 60; np.y = players[0].y
			players.append(np)
			if d == "kb2": Inp.kb2Active = true
			FX.text(np.x, np.y - 80, "GIOCATORE 2 PRONTO!", np.lensHex, 30); FX.ring(np.x, np.y, 120, np.lensHex, 0.5, 8); Sfx.play("revive")
			break
	if FX.hitstop > 0:
		FX.hitstop -= raw; return
	dt = raw * timeScale
	if run != null: run.time += dt
	var i := timers.size() - 1
	var due := []
	while i >= 0:
		var tm = timers[i]
		tm.t -= dt
		if tm.t <= 0:
			timers.remove_at(i); due.append(tm)
		i -= 1
	for tm in due: tm.fn.call()
	for p in players:
		var c := Inp.read(p.dev)
		p.update(dt, c)
		if c.interactP and not p.down:
			var it = near_interact(p)
			if it != null: it.act.call(p)
	for p in players:
		if not p.down: continue
		var helper = null
		for q in players:
			if q != p and q.alive and U.dist(q, p) < 70: helper = q
		if helper != null:
			p.reviveProg += dt / 2.2
			if p.reviveProg >= 1:
				_revive(p, 0.35); p.inv = 2; Sfx.play("revive"); FX.ring(p.x, p.y, 150, "#7fffd8", 0.5, 8); FX.text(p.x, p.y - 80, "RIANIMATO!", "#7fffd8", 26)
		else: p.reviveProg = maxf(0, p.reviveProg - dt * 0.5)
	if roomCleared and trans == null:
		for d in room.doors:
			if not d.open: continue
			if players.any(func(p): return p.alive and p.y < 70 and absf(p.x - d.x) < 70):
				if pickups.any(func(q): return q.type != "coin") and d.reward != "start":
					if time - warnT > 2:
						warnT = time; FX.text(d.x, 140, "Raccogli prima la ricompensa!", "#ffe9a0", 22)
					continue
				use_door(d); break
	for e in enemies: e.update(dt)
	var E := enemies
	for a_i in E.size():
		for b_i in range(a_i + 1, E.size()):
			var a = E[a_i]
			var b = E[b_i]
			var dx: float = b.x - a.x
			var dy: float = b.y - a.y
			var d := U.hyp(dx, dy)
			var m: float = a.r + b.r
			if d < m and d > 0:
				var push := (m - d) / 2
				a.x -= dx / d * push; a.y -= dy / d * push; b.x += dx / d * push; b.y += dy / d * push
	if boss != null and not boss.dead: boss.update(dt)
	for p in projs.duplicate(): p.update(dt)
	for h in hazards.duplicate(): h.update(dt)
	update_barrels(dt)
	for f in superFx:
		f.t += dt
		if f.has("update"): f.update.call(dt, f)
	superFx = superFx.filter(func(f): return f.t < f.dur)
	for pk in pickups.duplicate(): pk.update(dt)
	for l in lobs: l.t += dt
	for b in bolts: b.t -= dt
	enemies = enemies.filter(func(e): return not e.dead)
	for p in projs:
		if p.dead and p.explode != null and not p.boomed:
			p.boomed = true
			add_hazard(Hazard.new({type = "circle", x = p.x, y = p.y, r = p.explode.r, delay = 0, dmg = p.explode.dmg, team = "player", color = p.color if p.charged else "#ff9a6a", owner = p.owner}))
			if p.charged:
				FX.ring_z(p.z, p.x, p.y, p.explode.r * 1.3, p.color, 0.4, 8); FX.burst_z(p.z, p.x, p.y, 30, p.color, 520, 0.5, 5, {type = "spark"}); FX.kick(10)
			FXS.play("explosion", p.x, p.y, {add = false, scale = p.explode.r / 120, speed = 2.4}); FX.shock(p.x, p.y, p.explode.r * 3, 0.7, 0.4)
			FX.burst(p.x, p.y, 20, "#ffb07a", 360, 0.5, 5); FX.kick(6); Sfx.play("boom")
	projs = projs.filter(func(p): return not p.dead)
	hazards = hazards.filter(func(h): return not h.dead)
	pickups = pickups.filter(func(p): return not p.dead)
	lobs = lobs.filter(func(l): return l.t < l.T)
	bolts = bolts.filter(func(b): return b.t > 0)
	var amb = AMBIENT.get(room.zone.id if room.zone != null else "hub")
	if amb != null:
		for a in amb:
			if randf() < a[1] * dt: spawn_ambient(a[0], cam.x + randf_range(-900, 900), cam.y + randf_range(-550, 550))
	for f in room.fog:
		f.x += f.vx * dt; f.y += f.vy * dt
		if f.x < -300: f.x = ROOM_W + 300
		if f.x > ROOM_W + 300: f.x = -300
	if mode == "run":
		room_clear_check()
		if players.all(func(p): return p.down) and mode == "run":
			mode = "dying"; timeScale = 0.3
			later(0.5, func():
				timeScale = 1.0; die()
			)
	update_camera(raw)

func near_interact(p):
	var best = null
	var bd := 1e9
	for it in interact:
		var d := U.hyp(p.x - it.x, p.y - it.y)
		if d < it.r and d < bd:
			bd = d; best = it
	return best if mode == "hub" or mode == "run" else null

func update_camera(d: float) -> void:
	var L := players.filter(func(p): return p.alive)
	if L.is_empty(): L = players
	if L.is_empty(): return
	var minX := 1e9
	var maxX := -1e9
	var minY := 1e9
	var maxY := -1e9
	for p in L:
		minX = minf(minX, p.x); maxX = maxf(maxX, p.x); minY = minf(minY, p.y); maxY = maxf(maxY, p.y)
	# zoom: 1 = vista normale; si allarga se i giocatori si separano
	var z := minf(1.0, minf(1600.0 / (maxX - minX + 700), 900.0 / (maxY - minY + 520)))
	z = maxf(0.62, z)
	cam.z = lerpf(cam.z, z, 1 - exp(-4 * d))
	var tx := (minX + maxX) / 2
	var ty := (minY + maxY) / 2 - 30
	if L.size() == 1:
		tx += cos(L[0].aim) * 60; ty += sin(L[0].aim) * 40
	tx = clampf(tx, room.x0 + 260, room.x1 - 260)
	ty = clampf(ty, room.y0 + 160, room.y1 - 120)
	var k := 1 - exp(-6 * d)
	cam.x = lerpf(cam.x, tx, k); cam.y = lerpf(cam.y, ty, k)

func pointer(dev) -> bool: return dev == "kb" and Inp.mouse_active()

func update_menu(d: float) -> void:
	var m = menu
	m.t = m.get("t", 0.0) + d
	match m.type:
		"arms": update_arms(m, d)
		"talk": update_talk(m, d)
		"boon":
			var nav := Inp.menu(m.p.dev)
			var n: int = m.choices.size()
			if nav.left or nav.up:
				m.sel = (m.sel + n - 1) % n; Sfx.play("select")
			if nav.right or nav.down:
				m.sel = (m.sel + 1) % n; Sfx.play("select")
			if pointer(m.p.dev) and m.get("hover", -1) >= 0: m.sel = m.hover
			if m.t > 0.35 and (nav.ok or (pointer(m.p.dev) and Inp.click_p() and m.get("hover", -1) >= 0)): pick_boon(m.choices[m.sel])
		"shop":
			var nav := Inp.menu(m.dev)
			var n: int = D.PERMS.size()
			if nav.up:
				m.sel = (m.sel + n - 1) % n; Sfx.play("select")
			if nav.down:
				m.sel = (m.sel + 1) % n; Sfx.play("select")
			if m.get("hover", -1) >= 0 and pointer(m.dev): m.sel = m.hover
			if nav.back or Inp.read(m.dev).startP:
				menu = null; return
			if m.t > 0.2 and (nav.ok or (pointer(m.dev) and Inp.click_p() and m.get("hover", -1) >= 0)):
				var P: Dictionary = D.PERMS[m.sel]
				var lvl: int = SAVE.perm.get(P.id, 0)
				if lvl >= P.costs.size(): Sfx.play("deny")
				elif SAVE.besi < P.costs[lvl]:
					Sfx.play("deny"); m.err = 0.5
				else:
					SAVE.besi -= P.costs[lvl]; SAVE.perm[P.id] = lvl + 1; save_game(); Sfx.play("buy")
					for p in players:
						p.recalc(); p.hp = p.maxHp; p.dashCharges = p.dashMax; p.revives = SAVE.perm.get("revive", 0)
					m.bought = 0.4
			m.err = maxf(0, m.get("err", 0.0) - d); m.bought = maxf(0, m.get("bought", 0.0) - d)
		"pause":
			var nav := Inp.menu(m.dev)
			var opts := pause_options()
			var n := opts.size()
			if nav.up:
				m.sel = (m.sel + n - 1) % n; Sfx.play("select")
			if nav.down:
				m.sel = (m.sel + 1) % n; Sfx.play("select")
			if m.get("hover", -1) >= 0 and pointer(m.dev): m.sel = m.hover
			if Inp.read(m.dev).startP or nav.back:
				menu = null; return
			if m.t > 0.15 and (nav.ok or (pointer(m.dev) and Inp.click_p() and m.get("hover", -1) >= 0)): opts[m.sel].fn.call()

func pause_options() -> Array:
	var o := [{label = "Riprendi", fn = func(): menu = null}]
	o.append({label = "Audio: SPENTO" if Sfx.muted else "Audio: ACCESO", fn = func(): Sfx.toggle_mute()})
	if players.any(func(p): return p.dev.begins_with("pad")):
		o.append({label = "Vibrazione joypad: " + ("ACCESA" if SAVE.get("rumble", true) else "SPENTA"), fn = func():
			SAVE.rumble = not SAVE.get("rumble", true); save_game()
			if SAVE.rumble:
				for p in players: Inp.rumble(p.dev, 0.6, 0.6, 0.2)
		})
	if mode == "run": o.append({label = "Abbandona e torna a Villa Angeli", fn = func():
		menu = null; die()
	})
	if players.size() > 1: o.append({label = "Rimuovi Giocatore 2", fn = func():
		var p2 = players.pop_back()
		if p2.dev == "kb2": Inp.kb2Active = false
		menu = null
	})
	return o

# ============================================================
#  VILLA ANGELI: sopravvissuti, dialoghi, armeria (porting di js/hub.js)
# ============================================================
const COLPI := {fish = "un pesce in faccia", carp = "una carpa volante", fishrain = "la pioggia di pesci", lenza = "una lenza da pesca", puddle = "una pozzanghera infetta",
	cotechino = "un cotechino", nail = "un chiodo", bullet = "un proiettile", acid = "uno sputo acido", stone = "un sasso", note = "una nota stonata"}
const SUPER_DESC := {
	badile = "Il badile spacca la terra: una fila di eruzioni travolge tutto ciò che sta davanti.",
	forcone = "Una carica in avanti che infilza e trascina chi incontra.",
	falce = "Un vortice di fendenti che miete tutto intorno.",
	mestolo = "Un paiolo gigante di polenta piomba dal cielo e allaga la zona.",
	motosega = "Pochi secondi di furia: scatti da un nemico all'altro tagliando tutto.",
	remo = "Un'onda del Po che spazza la stanza e respinge tutti.",
	mannaia = "Una corona di mannaie rotanti che tornano indietro come boomerang.",
	spino = "Un'esplosione di cagliata che rallenta e ferisce tutti intorno.",
	fisarmonica = "Un liscio travolgente: onde sonore a cerchio che spingono via la folla.",
}
const CONSIGLI := {
	"resid": ["Nei Quartieri i cani zombi caricano in linea retta: fai un passo di lato e colpiscili mentre frenano.", "Il Super-Poliziotto chiama i rinforzi: tieni pulita la stanza dai pesci piccoli prima di concentrarti su di lui."],
	"piazza": ["In Piazza i piccioni arrivano dall'alto: un'arma a distanza li tira giù prima che ti becchino.", "L'Umarell lancia sassi e cemento: muoviti sempre, la sua mira è lenta quanto il suo cantiere."],
	"florida": ["Al Parco Florida i palloncini scoppiano quando muoiono: colpiscili da lontano.", "I Bimbi della Giostra girano in cerchio: aspetta che passino e colpisci il perno centrale."],
	"sanlorenzo": ["Al Lago di San Lorenzo i pescatori ti agganciano con la lenza: quando vedi il filo, schiva di lato.", "Il Pescatorone fa piovere pesci: guarda le ombre a terra e non restarci sotto."],
	"caseificio": ["Al Caseificio le forme rotolano dritte: un passo di lato e passano oltre.", "Il Casaro ti scaglia le forme addosso: rompi le caldaie di rame vicine, a volte nascondono cure."],
	"super": ["Ai Supermercati i carrelli posseduti corrono veloci ma girano male: fatti inseguire e scarta all'ultimo.", "La Cassiera spara scontrini a ventaglio: avvicinati nelle pause tra una raffica e l'altra."],
	"piscina": ["In Piscina non stare vicino al bordo: i tuffatori saltano fuori dall'acqua.", "Il Bagnino Polpo usa i tentacoli: tagliali uno per volta, poi colpisci la testa."],
	"sagra": ["Alla Sagra i ballerini girano in coppia: separali e finiscili uno alla volta.", "Il Re del Liscio va a tempo di musica: schiva sul battere e colpisci sul levare."],
	"comune": ["In Municipio i faldoni ti seppelliscono di carte: tieni libero un corridoio per scappare.", "Il Sindaco ha l'antidoto: non farti chiudere negli angoli, la sua ultima fase è la più cattiva."],
	"porcilaia": ["Nella Porcilaia segreta i porcellini arrivano a frotte: un'arma ad area è oro.", "Il Verro Zero carica come un trattore: schiva all'ultimo e colpiscilo mentre si rialza."],
}
const NOTIZIE_BOSS := [
	["poliziotto", "In Via dei Giardini il Super-Poliziotto fa ancora le multe ai morti viventi. E anche ai vivi.", "Da quando hai steso il Super-Poliziotto, in Via dei Giardini qualcuno porta di nuovo fuori il cane."],
	["umarell", "L'Umarell controlla il cantiere della Piazza da tre settimane. Non ha mai battuto ciglio.", "Il cantiere della Piazza è fermo: senza l'Umarell nessuno sa più come si fa il cemento."],
	["giostra", "La giostra del Parco Florida gira da sola anche di notte. Si sentono le risate fino a qui.", "La giostra del Florida si è fermata. Che silenzio, dopo tanto tempo."],
	["pescatorone", "Dicono che al Lago di San Lorenzo il Pescatorone abbia pescato una carpa da quaranta chili. Infetta.", "Al Lago di San Lorenzo hanno ritrovato la canna del Pescatorone: la tiene Ivano come trofeo."],
	["casaro", "Dal Caseificio Sociale esce un odore di siero che si sente fino a Gonzaga.", "Il Caseificio è di nuovo nostro: Aldo dice che fra ventiquattro mesi avremo un Parmigiano della vittoria."],
	["cassiera", "Alla Coop la cassa 4 continua a fare bip. Nessuno ha il coraggio di andare a vedere.", "La cassa 4 della Coop finalmente tace. Si possono riprendere i biscotti."],
	["polpo", "In Piscina Comunale qualcosa con otto braccia fa il bagnino. Vietato correre.", "La Piscina è libera: Suor Gina vuole benedire l'acqua prima che qualcuno ci rientri."],
	["liscio", "Alla Sagra l'orchestra suona da giorni senza fermarsi. I ballerini non si stancano mai.", "Alla Sagra hanno spento gli amplificatori. Wanda dice che le manca un po' il liscio."],
	["sindaco", "Il Sindaco si è chiuso in Municipio con l'ultimo antidoto. Non risponde al telefono.", "Con l'antidoto la Dottoressa Dora ha già guarito tre persone. Pegognaga respira."],
]
var SOPRAVVISSUTI := {
	ines = {name = "Nonna Ines", color = "#8a4a6a", scarf = "#ff6b8b", seed = 1, face = 0.3,
		saluto = ["Vieni qui, fatti guardare. Sei sciupato!", "Ho appena tirato fuori i tortelli. Siediti un attimo."],
		lore = ["Pegognaga era un paese tranquillo: campi, nebbia, la Sagra d'estate e la fiera di San Lorenzo. Il peggio che succedeva era la grandine sul granoturco.",
			"Questa è Villa Angeli. Era la casa dei conti Angeli, poi una colonia estiva per i bambini. Adesso è l'ultimo posto sicuro della Bassa.",
			"Il contagio è cominciato in primavera. Prima i maiali, poi i cani, poi la gente. Ci si ammalava e il giorno dopo si camminava ancora... ma non eri più tu.",
			"Mio marito Gino diceva sempre che la nebbia della Bassa nasconde tutto. Aveva ragione: per settimane nessuno si è accorto di niente.",
			"Con i Bèsi che porti a casa mi prendo la farina e le uova. E per te preparo qualcosa che dura: tortelli che ti tengono su per sempre!"],
		morte = ["{by}, dici? Ma santo cielo! Domani ti metto due fette di salame in più nella tasca.", "Ti ha preso {by} in {zona}... Ascolta la nonna: mangia, riposa e ritorna più forte.", "Ho saputo di {by}. Non piangere, che i tortelli si raffreddano."]},
	tullio = {name = "Tullio il Meccanico", color = "#4a5a6a", scarf = "#ff9a2a", seed = 2, face = 0.0,
		saluto = ["Ehi! Vuoi dare un'occhiata all'armeria? Ho affilato tutto.", "Con due fascette e un po' di nastro americano si aggiusta tutto."],
		lore = ["La mia officina era in via Roma. Quando è scoppiato il casino ho caricato gli attrezzi sul furgone e sono venuto qui. Il badile del nonno è stato la prima arma.",
			"Le maschere le ho fatte io con i filtri della verniciatura e le guarnizioni del trattore. Finché tieni la maschera, il contagio non entra.",
			"Ogni arma che sconfigge un boss la rimetto a posto e la appendo qui. La Mannaia del Norcino, per esempio... la tiene nascosta qualcuno giù in Porcilaia.",
			"La super si carica colpendo: più picchi, più l'arma si scalda. Poi premi il tasto e lasci che faccia il resto."],
		morte = ["{by}? Si vede che l'arma non era quella giusta. Passa dall'armeria, ti trovo qualcosa di meglio.", "Ti hanno rimandato indietro da {zona}. Prova a tenere premuto l'attacco: il colpo caricato sfonda anche i più duri.", "Brutta storia, {by}. La maschera regge? Fammela vedere, che stringo le fascette."]},
	gina = {name = "Suor Gina", color = "#222230", scarf = "#f4f4f4", seed = 3, face = PI,
		saluto = ["Pace e bene, figliolo. Hai pregato stamattina?", "Il Signore ti protegge. Ma tu schiva lo stesso, eh."],
		lore = ["Il campanile della pieve suona ancora alle sei, anche se il sacrestano non c'è più. Qualcuno dice che è un miracolo. Io dico che è il timer.",
			"Una vecchia storia della Bassa racconta di un verro grande come un vitello che viveva nelle paludi prima della bonifica. Forse non era solo una storia.",
			"Ho visto passare molte persone da questo cancello. Quelle che tornano sono quelle che non si arrendono. Tu torni sempre.",
			"Durante lo scatto sei intoccabile: è come la grazia, arriva nel momento giusto se non la sprechi."],
		morte = ["Ti ho visto rientrare dopo {by}... Una candela l'ho accesa anche per te.", "Anche questa volta il Signore ti ha rimandato qui. Vuol dire che {zona} ti aspetta ancora.", "Non rattristarti per {by}. La pazienza è la virtù dei forti, e dei contadini."]},
	dora = {name = "Dottoressa Dora", color = "#e8e8e8", scarf = "#8cff8a", seed = 4, face = PI,
		saluto = ["Fammi controllare i filtri. Respira... bene.", "Ho quasi isolato il ceppo. Mi serve solo l'antidoto del Sindaco."],
		lore = ["Il virus si trasmette con l'aria e con i morsi. La maschera filtra il primo, lo scatto ti salva dal secondo.",
			"Il paziente zero, secondo me, non era una persona. Le prime analisi vengono tutte dall'allevamento sotto il paese. Qualcuno ha nascosto qualcosa laggiù.",
			"Il Sindaco ha fatto sparire l'unico lotto di antidoto dall'ospedale e si è chiuso in Municipio. Non so se per proteggerlo o per tenerselo.",
			"Il contagio rende la gente più forte ma più stupida. Ripete quello che faceva da viva: il postino consegna, il bagnino fischia, l'Umarell controlla."],
		morte = ["Esito della visita: contagio da {by}. Prognosi: torni in pista domani.", "Hai preso un bel colpo in {zona}. I valori sono stabili, la tua testardaggine anche.", "Mi segno che {by} è pericoloso. Ogni dato serve per l'antidoto."]},
	bruno = {name = "Bruno del Lambrusco", color = "#6a2a3a", scarf = "#c03a6a", seed = 5, face = -0.5,
		saluto = ["Uè! Un goccio di Lambrusco? Fa bene al sangue.", "Siediti, che ti racconto una cosa. Ma resta tra noi."],
		lore = ["Al Bar Sport, prima del contagio, si discuteva solo di calcio e di nebbia. Adesso si discute di zombi. Il tono è uguale.",
			"Io l'avevo detto che quelli della porcilaia facevano cose strane: camion di notte, luci accese fino all'alba. Ma chi ascolta Bruno?",
			"Ai miei tempi gli zombi erano solo quelli che uscivano dal bar alle due di notte. Mi sa che erano più pericolosi questi.",
			"Il Lambrusco non cura il contagio. Ma lo rende più sopportabile, te lo garantisco io."],
		morte = ["Ah, {by}! Quello lì me lo ricordo da vivo, era già antipatico allora.", "{zona}, eh? Brindiamo a quando ci torni e li fai neri tutti!", "Al bar si racconta già di te e {by}. La versione di Bruno è più eroica, non ti preoccupare."]},
	ivano = {name = "Ivano il Cacciatore", color = "#5a6a3a", scarf = "#d8a040", seed = 8, face = PI,
		saluto = ["Benvenuto al Tiro a Segno. Occhio fermo e mano leggera.", "Prendi qualcosa che spari: da lontano gli zombi mordono meno."],
		lore = ["Andavo a caccia di fagiani lungo il Po da quando avevo dieci anni. Adesso la selvaggina è cambiata un bel po'.",
			"Il Lago di San Lorenzo era il posto più bello del paese: pescatori, nutrie e zanzare grosse come passeri. Le zanzare sono rimaste.",
			"Le munizioni si ricaricano da sole se aspetti un attimo. Non sparare a vuoto: conta i colpi come conti le cartucce.",
			"Un colpo caricato a distanza buca qualsiasi cosa. Tieni premuto e aspetta che la mira diventi rossa."],
		morte = ["{by}? Lo hai visto arrivare? Mai dare le spalle alla preda.", "In {zona} serve occhio. Passa dal banco, ti trovo un'arma più adatta.", "Ho fatto un segno sul calcio del fucile per {by}. Il prossimo lo fai tu."]},
	aldo = {name = "Aldo il Casaro", color = "#f4f4ec", scarf = "#ffd86a", seed = 6, face = PI,
		saluto = ["Una scaglia di Parmigiano? Ventiquattro mesi, roba seria.", "Il latte va rispettato. Anche quando ti tira addosso le forme."],
		lore = ["Al Caseificio Sociale si facevano duecento forme al giorno. Il mio capo, il Casaro, era un genio. Poi ha bevuto il siero sbagliato.",
			"Il Parmigiano non va mai di fretta: ci vogliono pazienza, fuoco giusto e mani pulite. Come con gli zombi.",
			"Ho portato via una forma sola quando sono scappato. Priorità."],
		morte = ["{by}... Ti hanno stagionato per bene, eh? Ma il formaggio buono viene dopo tanta attesa.", "Torna in {zona} con calma. La fretta rovina il formaggio e i guerrieri."]},
	wanda = {name = "Wanda della Balera", color = "#b02a8a", scarf = "#ff6ad0", seed = 7, face = PI,
		saluto = ["Un, due, tre... ciao tesoro!", "Vuoi imparare il passo del valzer? Serve anche per schivare."],
		lore = ["Ho ballato con il Re del Liscio nel '78. Già allora mordeva, ma solo i cuori.",
			"La Sagra di Pegognaga era la più bella della Bassa: tortelli, gnocco fritto, orchestra fino all'alba. L'orchestra suona ancora, purtroppo.",
			"Se ascolti la musica, capisci quando colpire. Tutto è ritmo, anche il combattimento."],
		morte = ["{by}? Hai perso il tempo, caro. Un, due, tre, schiva!", "Alla prossima in {zona} ci vai a ritmo di mazurka, vedrai che va meglio."]},
}

func _zone_index(id: String) -> int: return D.ZONES.find_custom(func(z): return z.id == id)

func hub_npcs() -> Array:
	var at := {ines = [430, 845], tullio = [405, 470], ivano = [1195, 470], gina = [1000, 660], dora = [1235, 630], bruno = [640, 880], aldo = [1110, 800], wanda = [1400, 720]}
	var ids := ["ines", "tullio", "ivano", "gina", "dora", "bruno"]
	if SAVE.best >= _zone_index("caseificio"): ids.append("aldo")
	if SAVE.best >= _zone_index("sagra"): ids.append("wanda")
	var out := []
	for id in ids:
		var S: Dictionary = SOPRAVVISSUTI[id]
		out.append({id = id, name = S.name, x = float(at[id][0]), y = float(at[id][1]), color = S.color, scarf = S.scarf, face = S.face, seed = S.seed})
	return out

func open_shop(p) -> void:
	menu = {type = "shop", sel = 0, dev = p.dev, t = 0.0, hover = -1}; Sfx.play("select")

func hub_interact() -> Array:
	var l := [
		{x = 270.0, y = 455.0, r = 95.0, label = func(p): return "L'Armeria di Tullio: " + p.melee.name, act = func(p): open_arms(p, "melee")},
		{x = 1330.0, y = 455.0, r = 95.0, label = func(p): return "Tiro a Segno: " + p.ranged.name, act = func(p): open_arms(p, "ranged")},
		{x = 300.0, y = 845.0, r = 100.0, label = func(_p): return "La Bottega di Nonna Ines (potenziamenti permanenti)", act = func(p): open_shop(p)},
	]
	for n in npcs:
		l.append({x = n.x, y = n.y, r = 62.0, npc = true, label = func(_p): return "Parla con " + n.name, act = func(p): open_talk(p, n)})
	return l

func boss_nome(id: String) -> String:
	var words: PackedStringArray = D.BOSS_INFO[id].name.to_lower().split(" ")
	for i in words.size():
		var w := words[i]
		if i == 0 and (w in ["il", "la", "i", "lo"]): continue
		if i == 0 and w.begins_with("l'"): words[i] = "l'" + w.substr(2, 1).to_upper() + w.substr(3)
		else: words[i] = w.substr(0, 1).to_upper() + w.substr(1)
	return " ".join(words)

func con_articolo(n: String) -> String:
	var w := n.split(" ")[0]
	if w.ends_with("i") and w != "zombi": return "dei " + n
	if w.substr(0, 1) in ["a", "e", "i", "o", "u"]: return ("un'" if w.ends_with("a") else "un ") + n
	if w.ends_with("a") and not w.ends_with("ista"): return "una " + n
	var uno := w.begins_with("z") or w.begins_with("gn") or w.begins_with("ps") or (w.begins_with("s") and w.length() > 1 and not (w.substr(1, 1) in ["a", "e", "i", "o", "u"]))
	return ("uno " if uno else "un ") + n

func note_down(_p, src, why) -> void:
	var by := "il contagio"
	var cat := "altro"
	if src != null and src is Ent and src.isBoss:
		by = boss_nome(src.id); cat = "boss"
	elif src is Enemy and D.ENEMIES.has(src.type):
		by = con_articolo(D.ENEMIES[src.type].name.to_lower()); cat = "nemico"
	elif why is Dictionary and why.get("barrel", false):
		by = "un barile esploso"; cat = "barile"
	elif why is Dictionary and why.has("haz"):
		by = COLPI.get(why.haz, "una trappola"); cat = "trappola"
	elif why is Dictionary and why.has("proj"):
		by = COLPI.get(why.proj, "un colpo a distanza"); cat = "colpo"
	elif src is Proj:
		by = COLPI.get(src.kind, "qualcosa lanciato da lontano"); cat = "colpo"
	if cat != "boss" and boss != null and not boss.dead and cat != "barile":
		by = boss_nome(boss.id); cat = "boss"
	lastDown = {by = by, cat = cat}

func record_end(won: bool) -> void:
	if run == null: return
	var z: Dictionary = D.SECRET_ZONE if room != null and room.kind == "secret" else D.ZONES[run.zone]
	var d = lastDown if lastDown != null else {by = "la ritirata", cat = "ritiro"}
	SAVE.deaths = int(SAVE.get("deaths", 0)) + (0 if won else 1)
	var prev_n: int = int(SAVE.lastDeath.n) if SAVE.get("lastDeath") != null else 0
	SAVE.lastDeath = {n = prev_n + 1, win = won, zone = z.id, zoneName = z.name, by = "" if won else d.by, cat = "vittoria" if won else d.cat, room = run.room + 1, kills = run.kills}
	lastDown = null
	save_game()

func open_talk(p, n: Dictionary) -> void:
	var S: Dictionary = SOPRAVVISSUTI[n.id]
	if not SAVE.has("talk"): SAVE.talk = {}
	if not SAVE.talk.has(n.id): SAVE.talk[n.id] = {lore = 0, news = 0, tip = 0, seen = 0}
	var mem: Dictionary = SAVE.talk[n.id]
	var first: String
	var Dd = SAVE.get("lastDeath")
	if Dd != null and int(mem.seen) != int(Dd.n):
		mem.seen = int(Dd.n); first = death_line(n.id, Dd); save_game()
	else: first = U.pick(S.saluto)
	menu = {type = "talk", npc = n, dev = p.dev, p = p, sel = 0, text = first, shown = 0.0, t = 0.0, hover = -1}
	n.face = U.ang_to(n, p)
	Sfx.play("select")

func talk_options(_m) -> Array:
	return [
		{label = "Raccontami di Pegognaga", fn = func(): say_topic(menu, "lore")},
		{label = "Com'è andata l'ultima volta?", fn = func(): say_topic(menu, "morte")},
		{label = "Novità dal paese?", fn = func(): say_topic(menu, "news")},
		{label = "Un consiglio?", fn = func(): say_topic(menu, "tip")},
		{label = "Ci vediamo dopo", fn = func(): menu = null},
	]

func say_topic(m, topic: String) -> void:
	var id: String = m.npc.id
	var S: Dictionary = SOPRAVVISSUTI[id]
	var mem: Dictionary = SAVE.talk[id]
	var t: String
	if topic == "lore":
		t = S.lore[int(mem.lore) % S.lore.size()]; mem.lore = int(mem.lore) + 1
	elif topic == "morte":
		t = death_line(id, SAVE.lastDeath) if SAVE.get("lastDeath") != null else "Non sei ancora uscito dal cancello. Quando torni, mi racconti tutto."
	elif topic == "news":
		var l := news_list()
		t = l[int(mem.news) % l.size()]; mem.news = int(mem.news) + 1
	else:
		var l2 := tip_list()
		t = l2[int(mem.tip) % l2.size()]; mem.tip = int(mem.tip) + 1
	save_game()
	m.text = t; m.shown = 0.0; Sfx.play("select")

func death_line(id: String, Dd) -> String:
	if Dd.win: return {ines = "Hai riportato l'antidoto! Stasera tortelli per tutti, e tu ne mangi il doppio.", tullio = "L'antidoto! Lo sapevo che il badile non tradisce.", gina = "Il Signore ha ascoltato. Ma il Verro... quello è ancora laggiù, sotto il paese.", dora = "Con questo antidoto posso salvare mezzo paese. Ma ne serve ancora: torna fuori.", bruno = "Brindiamo! Offre Bruno! ...Cioè, offri tu.", ivano = "Colpo pulito. Un lavoro da vero cacciatore.", aldo = "Questo merita una forma intera.", wanda = "Un giro di valzer per l'eroe!"}[id]
	if Dd.cat == "ritiro": return {ines = "Sei tornato indietro da solo? Hai fatto bene, prima la salute.", tullio = "Ritirata strategica, eh? Anche i trattori a volte fanno retromarcia.", gina = "Saper tornare indietro è saggezza, non vigliaccheria.", dora = "Ritirata in buone condizioni: ottimo, meno lavoro per me.", bruno = "Tornato al bar prima della chiusura! Giusto così.", ivano = "Quando la preda è troppo grossa, si torna domani.", aldo = "Torna quando sei pronto.", wanda = "Anche nel liscio si fa un passo indietro."}[id]
	var S: Dictionary = SOPRAVVISSUTI[id]
	var t: String = U.pick(S.morte).replace("{by}", Dd.by).replace("{zona}", Dd.zoneName)
	t = t.substr(0, 1).to_upper() + t.substr(1)
	var tips = CONSIGLI.get(Dd.zone)
	if tips != null: t += " " + tips[1 if Dd.cat == "boss" else 0]
	return t

func news_list() -> Array:
	var b: Dictionary = SAVE.get("beaten", {})
	var l := []
	for nb in NOTIZIE_BOSS:
		var zi := D.ZONES.find_custom(func(z): return z.boss == nb[0])
		if b.get(nb[0], false): l.append(nb[2])
		elif zi <= SAVE.best + 1: l.append(nb[1])
	var sec := int(SAVE.get("secret", 0))
	if sec: l.append("Il Verro Zero è stato abbattuto %d %s, ma dalla Porcilaia arrivano ancora grugniti." % [sec, "volte" if sec > 1 else "volta"])
	elif SAVE.best >= 1: l.append("Qualcuno giura di aver sentito grugnire dai tombini del paese. Se ne vedi uno strano durante la spedizione, guarda bene.")
	if SAVE.wins: l.append("Con gli antidoti che hai portato (%d) la Dottoressa Dora ha aperto un piccolo ambulatorio in soffitta." % SAVE.wins)
	var deaths := int(SAVE.get("deaths", 0))
	l.append("Hai fatto %d spedizioni fuori dal cancello%s. In paese si parla di te." % [SAVE.runs, (" e sei tornato a casa contagiato %d volte" % deaths) if deaths else ""])
	l.shuffle()
	return l

func tip_list() -> Array:
	var l := ["Tieni premuto un attacco per 2 secondi: il colpo caricato fa molto più male e ha un effetto tutto suo.",
		"Quando la barra della super è piena premi Q (o LT): ogni arma da mischia ha un attacco speciale diverso."]
	var upto := mini(D.ZONES.size() - 1, SAVE.best + 1)
	for i in range(upto, -1, -1): l.append_array(CONSIGLI[D.ZONES[i].id])
	if SAVE.get("secret", 0) or SAVE.best >= 2: l.append_array(CONSIGLI.porcilaia)
	l.append("I barili colpiti esplodono dopo tre secondi: usali contro i gruppi, ma allontanati in fretta.")
	l.append("Rompi casse e cestini: a volte nascondono Bèsi o un po' di cura.")
	return l

func update_talk(m, d: float) -> void:
	var nav := Inp.menu(m.dev)
	var opts := talk_options(m)
	var full: bool = m.shown >= m.text.length()
	m.shown = minf(m.text.length(), m.shown + d * 70)
	if nav.back or Inp.read(m.dev).startP:
		menu = null; return
	if nav.up:
		m.sel = (m.sel + opts.size() - 1) % opts.size(); Sfx.play("select")
	if nav.down:
		m.sel = (m.sel + 1) % opts.size(); Sfx.play("select")
	if m.get("hover", -1) >= 0 and pointer(m.dev): m.sel = m.hover
	var click := pointer(m.dev) and Inp.click_p()
	if m.t > 0.25 and (nav.ok or click):
		if not full: m.shown = float(m.text.length())
		elif not click or m.get("hover", -1) >= 0: opts[m.sel].fn.call()

func open_arms(p, kind: String) -> void:
	menu = {type = "arms", kind = kind, p = p, dev = p.dev, sel = p.meleeIdx if kind == "melee" else p.rangedIdx, ok = 0.0, err = 0.0, t = 0.0, hover = -1}
	Sfx.play("select")

func equip(m) -> void:
	var w: Dictionary = D.WEAPONS[m.kind][m.sel]
	var p = m.p
	if not weapon_ok(w):
		Sfx.play("deny"); m.err = 0.5; return
	if m.kind == "melee": p.meleeIdx = m.sel
	else: p.rangedIdx = m.sel
	p.recalc()
	if m.kind == "ranged": p.ammo = p.ammoMax
	save_loadout(p); Sfx.play("buy"); m.ok = 0.6

func update_arms(m, d: float) -> void:
	var nav := Inp.menu(m.dev)
	var n: int = D.WEAPONS[m.kind].size()
	if nav.back or Inp.read(m.dev).startP:
		menu = null; return
	if nav.up or nav.left:
		m.sel = (m.sel + n - 1) % n; Sfx.play("select")
	if nav.down or nav.right:
		m.sel = (m.sel + 1) % n; Sfx.play("select")
	if m.get("hover", -1) >= 0 and pointer(m.dev): m.sel = m.hover
	if m.t > 0.25 and (nav.ok or (pointer(m.dev) and Inp.click_p() and m.get("hover", -1) >= 0)): equip(m)
	m.ok = maxf(0, m.ok - d); m.err = maxf(0, m.err - d)

func weapon_stats(w: Dictionary, kind: String) -> Array:
	if kind == "melee": return [["Danno", w.dmg / 32.0], ["Velocità", 0.1 / w.cd], ["Portata", w.range / 128.0], ["Ampiezza", minf(1, w.arc / 2.8)], ["Spinta", w.knock / 480.0]]
	var ex = w.get("explode")
	var exd: float = ex.dmg if ex != null else 0.0
	var dps: float = w.dmg * w.n / w.cd + exd / w.cd
	return [["Danno", minf(1, (w.dmg * w.n + exd) / 54.0)], ["Cadenza", minf(1, 0.085 / w.cd)], ["Colpi", minf(1, w.ammo / 30.0)], ["Gittata", minf(1, w.spd * w.life / 1035.0)], ["DPS", minf(1, dps / 90.0)]]

func weapon_effects(w: Dictionary, kind: String) -> Array:
	var e := []
	if kind == "melee":
		e.append("Terzo colpo: rotazione completa" if w.get("finArc", 0) >= TAU - 0.01 else "Terzo colpo: danno x%s" % w.get("finMul", 1))
		if w.get("finSlam", false): e.append("Il finale crea un'onda d'urto a terra")
		if w.get("bleed", false): e.append("Fa sanguinare: danno nel tempo")
		if w.get("slow", 0): e.append("Caglia i nemici: li rallenta")
		if w.knock >= 400: e.append("Respinge lontano i nemici")
		if w.cd <= 0.12: e.append("Raffica di colpi rapidissimi")
		if D.CHARGED.has(w.id): e.append("Caricato (2 s): " + D.CHARGED[w.id][1])
	else:
		if w.n > 1: e.append("%d proiettili a ventaglio" % w.n)
		if w.get("explode") != null: e.append("Esplode ad area (raggio %.1f m)" % (w.explode.r / 35.0))
		if w.get("pierce", 0): e.append("Travolge tutto ciò che incontra" if w.pierce > 10 else "Trapassa %d nemici" % w.pierce)
		if w.get("noWall", false): e.append("Rimbalza oltre gli ostacoli")
		if w.get("homing", 0): e.append("I colpi inseguono i nemici")
		if w.get("poison", 0): e.append("Avvelena: danno nel tempo")
		e.append("Caricatore: %d colpi" % w.ammo)
		if D.CHARGED.has(w.id): e.append("Caricato (2 s): " + D.CHARGED[w.id][1])
	return e

func unlock_hint(w: Dictionary) -> String:
	if w.unlock == "verro": return "Trova il tombino che grugnisce e abbatti il Verro Zero nella Porcilaia segreta."
	return "Sconfiggi %s per sbloccarla." % boss_nome(w.unlock)
