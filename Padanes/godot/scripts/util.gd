extends Node
# Utilità (porting di js/engine.js): matematica, colori, collisioni
const K := 35.0 # unità di gioco (pixel JS) per metro

func dist(a, b) -> float: return Vector2(a.x - b.x, a.y - b.y).length()
func ang_to(a, b) -> float: return atan2(b.y - a.y, b.x - a.x)
func hyp(x: float, y: float) -> float: return sqrt(x * x + y * y)
func rand(a: float, b: float) -> float: return randf_range(a, b)
func randi_(a: int, b: int) -> int: return randi_range(a, b)
func pick(arr):
	if arr.is_empty(): return null
	return arr[randi() % arr.size()]
func ang_diff(a: float, b: float) -> float: return angle_difference(a, b)
var _ccache := {}
func parse_col(s: String) -> Color:
	if _ccache.has(s): return _ccache[s]
	var cc := Color.WHITE
	if s.begins_with("rgb"):
		var inner := s.substr(s.find("(") + 1).trim_suffix(")").split(",")
		cc = Color(float(inner[0]) / 255.0, float(inner[1]) / 255.0, float(inner[2]) / 255.0, float(inner[3]) if inner.size() > 3 else 1.0)
	elif s.begins_with("#"): cc = Color.html(s)
	else: cc = Color.from_string(s, Color.WHITE)
	_ccache[s] = cc
	return cc
func col(c, a: float = -1.0) -> Color:
	var cc: Color = c if c is Color else parse_col(str(c))
	if a >= 0.0: cc.a = a
	return cc
func shade(c, f: float) -> Color:
	var cc: Color = col(c)
	if f < 0: return Color(cc.r * (1 + f), cc.g * (1 + f), cc.b * (1 + f), cc.a)
	return Color(cc.r + (1 - cc.r) * f, cc.g + (1 - cc.g) * f, cc.b + (1 - cc.b) * f, cc.a)
func gp(d, k, def = null):
	if d == null: return def
	if d is Dictionary: return d.get(k, def)
	var v = d.get(k)
	return def if v == null else v
func timestr(t: float) -> String:
	var s := int(t)
	return "%d:%02d" % [s / 60, s % 60]

# collisione cerchio/ostacoli (rettangoli e cerchi)
func collide_circle_obstacles(e, obstacles: Array, ignore_water := false) -> void:
	for o in obstacles:
		if o.get("walkable", false): continue
		if o.get("water", false) and ignore_water: continue
		if o.shape == "rect":
			var cx: float = clampf(e.x, o.x, o.x + o.w)
			var cy: float = clampf(e.y, o.y, o.y + o.h)
			var dx: float = e.x - cx
			var dy: float = e.y - cy
			var d2 := dx * dx + dy * dy
			if d2 < e.r * e.r:
				if d2 == 0:
					var l: float = e.x - o.x
					var r: float = o.x + o.w - e.x
					var t: float = e.y - o.y
					var b: float = o.y + o.h - e.y
					var m: float = min(l, r, t, b)
					if m == l: e.x = o.x - e.r
					elif m == r: e.x = o.x + o.w + e.r
					elif m == t: e.y = o.y - e.r
					else: e.y = o.y + o.h + e.r
				else:
					var d := sqrt(d2)
					var p: float = e.r - d
					e.x += dx / d * p
					e.y += dy / d * p
				e._hitWall = true
		else:
			var dx2: float = e.x - o.x
			var dy2: float = e.y - o.y
			var dd := hyp(dx2, dy2)
			var rr: float = e.r + o.r
			if dd < rr and dd > 0:
				e.x += dx2 / dd * (rr - dd)
				e.y += dy2 / dd * (rr - dd)
				e._hitWall = true

func point_in_obstacle(x: float, y: float, obstacles: Array, solid_only := false):
	for o in obstacles:
		if o.get("walkable", false): continue
		if solid_only and (o.get("water", false) or o.get("low", false)): continue
		if o.shape == "rect":
			if x > o.x and x < o.x + o.w and y > o.y and y < o.y + o.h: return o
		elif hyp(x - o.x, y - o.y) < o.r: return o
	return null
