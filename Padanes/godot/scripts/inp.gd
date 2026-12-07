extends Node
# Input (porting di Input di js/engine.js): tastiera+mouse (P1), frecce (P2), joypad x4
var keys := {}
var kp := {}
var mouse := {x = 0.0, y = 0.0, b = [false, false, false], bp = [false, false, false], last = -1e9}
var pads := []
var prev_pads := []
var kb2Active := false
# direzioni (in pixel di gioco) che corrispondono a destra/basso sullo schermo: la vista è isometrica
var iso_r := Vector2(1, 0)
var iso_d := Vector2(0, 1)

const CODES := {
	"KeyW": KEY_W, "KeyA": KEY_A, "KeyS": KEY_S, "KeyD": KEY_D, "KeyJ": KEY_J, "KeyK": KEY_K, "KeyL": KEY_L,
	"KeyQ": KEY_Q, "KeyI": KEY_I, "KeyE": KEY_E, "KeyF": KEY_F, "KeyM": KEY_M, "KeyP": KEY_P, "KeyB": KEY_B,
	"ArrowUp": KEY_UP, "ArrowDown": KEY_DOWN, "ArrowLeft": KEY_LEFT, "ArrowRight": KEY_RIGHT,
	"Space": KEY_SPACE, "Escape": KEY_ESCAPE, "Enter": KEY_ENTER, "Backspace": KEY_BACKSPACE, "Tab": KEY_TAB,
	"Comma": KEY_COMMA, "Period": KEY_PERIOD, "Slash": KEY_SLASH, "Semicolon": KEY_SEMICOLON, "Quote": KEY_APOSTROPHE,
	"Minus": KEY_MINUS, "Numpad0": KEY_KP_0, "Numpad1": KEY_KP_1, "Numpad2": KEY_KP_2, "Numpad3": KEY_KP_3,
	"Numpad4": KEY_KP_4, "NumpadEnter": KEY_KP_ENTER, "F2": KEY_F2,
}

# slot dei joypad (pad0..pad3) -> id della periferica in Godot: su Windows gli id non partono sempre da 0
var slots := [-1, -1, -1, -1]
var pad_names := ["", "", "", ""]
var _rumble_t := 0.0

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Input.joy_connection_changed.connect(_on_joy)
	for d in Input.get_connected_joypads(): _assign(d)

func _assign(dev: int) -> int:
	if slots.has(dev): return slots.find(dev)
	var i := slots.find(-1)
	if i >= 0:
		slots[i] = dev; pad_names[i] = Input.get_joy_name(dev)
	return i

func _on_joy(dev: int, connected: bool) -> void:
	if connected:
		var i := _assign(dev)
		if i >= 0: _notice("Joypad %d collegato: %s" % [i + 1, pad_names[i]], "#7fffd8")
	else:
		var i := slots.find(dev)
		if i >= 0:
			slots[i] = -1
			_notice("Joypad %d scollegato" % (i + 1), "#ff8a6a")
			# il giocatore che lo usava mette in pausa, come nei giochi da console
			if G.mode == "run" and G.menu == null and G.players.any(func(p): return p.dev == "pad%d" % i):
				G.menu = {type = "pause", sel = 0, dev = "kb", t = 0.0, hover = -1}

func _notice(txt: String, col: String) -> void:
	if G.room != null and not G.players.is_empty():
		var p = G.players[0]
		FX.text(p.x, p.y - 110, txt, col, 22)
	print(txt)

# vibrazione: dev "pad0".."pad3"; deboli/forti in 0..1
func rumble(dev: String, weak: float, strong: float, dur: float) -> void:
	if not dev.begins_with("pad") or not G.SAVE.get("rumble", true): return
	var d: int = slots[int(dev[3])]
	if d >= 0: Input.start_joy_vibration(d, clampf(weak, 0, 1), clampf(strong, 0, 1), dur)

# piccola scossa a tutti i giocatori col joypad (colpi, esplosioni), al massimo ogni 60 ms
func rumble_all(k: float, dur := 0.12) -> void:
	if Time.get_ticks_msec() / 1000.0 - _rumble_t < 0.06: return
	_rumble_t = Time.get_ticks_msec() / 1000.0
	for p in G.players: rumble(p.dev, k, k * 0.6, dur)

func _code_of(e: InputEventKey) -> String:
	var k := e.physical_keycode
	if k == KEY_SHIFT: return "ShiftRight" if e.location == KEY_LOCATION_RIGHT else "ShiftLeft"
	for c in CODES:
		if CODES[c] == k: return c
	return "K%d" % k

func _input(ev: InputEvent) -> void:
	if ev is InputEventKey:
		var c := _code_of(ev)
		if ev.pressed:
			if not ev.echo and not keys.has(c): kp[c] = true
			keys[c] = true
		else: keys.erase(c)
	elif ev is InputEventMouseMotion:
		mouse.x = ev.position.x; mouse.y = ev.position.y
		mouse.last = Time.get_ticks_msec()
	elif ev is InputEventMouseButton:
		var i := -1
		match ev.button_index:
			MOUSE_BUTTON_LEFT: i = 0
			MOUSE_BUTTON_MIDDLE: i = 1
			MOUSE_BUTTON_RIGHT: i = 2
		if i >= 0:
			mouse.b[i] = ev.pressed
			if ev.pressed: mouse.bp[i] = true
			mouse.last = Time.get_ticks_msec()
		if ev.pressed:
			if ev.button_index == MOUSE_BUTTON_WHEEL_UP: kp["WheelUp"] = true
			if ev.button_index == MOUSE_BUTTON_WHEEL_DOWN: kp["WheelDown"] = true

func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		keys.clear(); mouse.b = [false, false, false]

# pulsanti nella numerazione "standard gamepad" del web -> Godot
func _btn(i: int, b: int) -> bool:
	match b:
		0: return Input.is_joy_button_pressed(i, JOY_BUTTON_A)
		1: return Input.is_joy_button_pressed(i, JOY_BUTTON_B)
		2: return Input.is_joy_button_pressed(i, JOY_BUTTON_X)
		3: return Input.is_joy_button_pressed(i, JOY_BUTTON_Y)
		4: return Input.is_joy_button_pressed(i, JOY_BUTTON_LEFT_SHOULDER)
		5: return Input.is_joy_button_pressed(i, JOY_BUTTON_RIGHT_SHOULDER)
		6: return Input.get_joy_axis(i, JOY_AXIS_TRIGGER_LEFT) > 0.5
		7: return Input.get_joy_axis(i, JOY_AXIS_TRIGGER_RIGHT) > 0.5
		8: return Input.is_joy_button_pressed(i, JOY_BUTTON_BACK)
		9: return Input.is_joy_button_pressed(i, JOY_BUTTON_START)
		10: return Input.is_joy_button_pressed(i, JOY_BUTTON_LEFT_STICK)
		11: return Input.is_joy_button_pressed(i, JOY_BUTTON_RIGHT_STICK)
		12: return Input.is_joy_button_pressed(i, JOY_BUTTON_DPAD_UP)
		13: return Input.is_joy_button_pressed(i, JOY_BUTTON_DPAD_DOWN)
		14: return Input.is_joy_button_pressed(i, JOY_BUTTON_DPAD_LEFT)
		15: return Input.is_joy_button_pressed(i, JOY_BUTTON_DPAD_RIGHT)
	return false

func poll() -> void:
	prev_pads = pads
	pads = []
	var conn := Input.get_connected_joypads()
	for d in conn: _assign(d)
	for i in 4:
		var dev: int = slots[i]
		if dev >= 0 and conn.has(dev):
			var bt := []
			for b in 16: bt.append(_btn(i, b))
			pads.append({axes = [Input.get_joy_axis(i, JOY_AXIS_LEFT_X), Input.get_joy_axis(i, JOY_AXIS_LEFT_Y), Input.get_joy_axis(i, JOY_AXIS_RIGHT_X), Input.get_joy_axis(i, JOY_AXIS_RIGHT_Y)], buttons = bt})
		else: pads.append(null)

func end_frame() -> void:
	kp.clear(); mouse.bp = [false, false, false]

func click_p() -> bool: return mouse.bp[0]
func key(c: String) -> bool: return keys.has(c)
func key_p(c: String) -> bool: return kp.has(c)
func any_key_p(l: Array) -> bool:
	for c in l: if kp.has(c): return true
	return false
func any_key(l: Array) -> bool:
	for c in l: if keys.has(c): return true
	return false
func pb(i: int, b: int) -> bool:
	if i >= pads.size() or pads[i] == null: return false
	return pads[i].buttons[b]
func pb_p(i: int, b: int) -> bool:
	if not pb(i, b): return false
	if i >= prev_pads.size() or prev_pads[i] == null: return true
	return not prev_pads[i].buttons[b]
func stick(i: int, s: int) -> Vector2:
	if i >= pads.size() or pads[i] == null: return Vector2.ZERO
	var x: float = pads[i].axes[s * 2]
	var y: float = pads[i].axes[s * 2 + 1]
	var m := sqrt(x * x + y * y)
	if m < 0.22: return Vector2.ZERO
	var k := minf(1.0, (m - 0.22) / 0.7) / m
	return Vector2(x * k, y * k)
func stick_prev(i: int, s: int) -> Vector2:
	if i >= prev_pads.size() or prev_pads[i] == null: return Vector2.ZERO
	var v := Vector2(prev_pads[i].axes[s * 2], prev_pads[i].axes[s * 2 + 1])
	return v if v.length() >= 0.22 else Vector2.ZERO
func pad_any(i: int) -> bool:
	if i >= pads.size() or pads[i] == null: return false
	return pads[i].buttons.has(true) or stick(i, 0) != Vector2.ZERO or stick(i, 1) != Vector2.ZERO
func mouse_active() -> bool: return Time.get_ticks_msec() - mouse.last < 2500

# schermo -> mondo: un vettore (destra, giù) dello schermo diventa direzione sul pavimento isometrico
func to_world(v: Vector2) -> Vector2:
	if v == Vector2.ZERO: return v
	var w := iso_r * v.x + iso_d * v.y
	var l := w.length()
	return w / l * minf(1.0, v.length()) if l > 0 else w

func read(dev: String) -> Dictionary:
	var c := {mx = 0.0, my = 0.0, aim = null, aimMouse = false, melee = false, meleeP = false, ranged = false, rangedP = false, dashP = false, superP = false, interactP = false, startP = false}
	var mv := Vector2.ZERO
	if dev == "kb":
		var arrows := not kb2Active
		mv.x = (1.0 if any_key(["KeyD"] + (["ArrowRight"] if arrows else [])) else 0.0) - (1.0 if any_key(["KeyA"] + (["ArrowLeft"] if arrows else [])) else 0.0)
		mv.y = (1.0 if any_key(["KeyS"] + (["ArrowDown"] if arrows else [])) else 0.0) - (1.0 if any_key(["KeyW"] + (["ArrowUp"] if arrows else [])) else 0.0)
		c.melee = mouse.b[0] or key("KeyJ"); c.meleeP = mouse.bp[0] or key_p("KeyJ")
		c.ranged = mouse.b[2] or key("KeyK"); c.rangedP = mouse.bp[2] or key_p("KeyK")
		c.dashP = any_key_p(["Space", "ShiftLeft", "KeyL"])
		c.superP = any_key_p(["KeyQ", "KeyI"])
		c.interactP = any_key_p(["KeyE", "KeyF"])
		c.startP = key_p("Escape")
		c.aimMouse = mouse_active() and not key("KeyJ") and not key("KeyK")
	elif dev == "kb2":
		mv.x = (1.0 if key("ArrowRight") else 0.0) - (1.0 if key("ArrowLeft") else 0.0)
		mv.y = (1.0 if key("ArrowDown") else 0.0) - (1.0 if key("ArrowUp") else 0.0)
		c.melee = any_key(["Comma", "Numpad1"]); c.meleeP = any_key_p(["Comma", "Numpad1"])
		c.ranged = any_key(["Period", "Numpad2"]); c.rangedP = any_key_p(["Period", "Numpad2"])
		c.dashP = any_key_p(["Slash", "ShiftRight", "Numpad0", "Minus"])
		c.superP = any_key_p(["Semicolon", "Quote", "Numpad4"])
		c.interactP = any_key_p(["Enter", "NumpadEnter", "Numpad3"])
		c.startP = key_p("Backspace")
	elif dev.begins_with("pad"):
		var i := int(dev[3])
		mv = stick(i, 0)
		if pb(i, 15): mv.x = 1
		if pb(i, 14): mv.x = -1
		if pb(i, 13): mv.y = 1
		if pb(i, 12): mv.y = -1
		var r := stick(i, 1)
		if r.length() > 0.3:
			var w := to_world(r)
			c.aim = atan2(w.y, w.x)
		c.melee = pb(i, 2) or pb(i, 5); c.meleeP = pb_p(i, 2) or pb_p(i, 5)
		c.ranged = pb(i, 3) or pb(i, 7); c.rangedP = pb_p(i, 3) or pb_p(i, 7)
		c.dashP = pb_p(i, 0) or pb_p(i, 4)
		c.superP = pb_p(i, 6) or pb_p(i, 10) or pb_p(i, 11)
		c.interactP = pb_p(i, 1)
		c.startP = pb_p(i, 9)
	var w2 := to_world(mv)
	c.mx = w2.x; c.my = w2.y
	return c

func menu(dev = null) -> Dictionary:
	var m := {up = false, down = false, left = false, right = false, ok = false, back = false}
	var devs := [dev] if dev != null else ["kb", "kb2", "pad0", "pad1", "pad2", "pad3"]
	for d in devs:
		if d == "kb":
			m.up = m.up or any_key_p(["KeyW", "ArrowUp", "WheelUp"]); m.down = m.down or any_key_p(["KeyS", "ArrowDown", "WheelDown"])
			m.left = m.left or any_key_p(["KeyA", "ArrowLeft"]); m.right = m.right or any_key_p(["KeyD", "ArrowRight"])
			m.ok = m.ok or any_key_p(["Enter", "Space", "KeyE", "KeyJ"]); m.back = m.back or any_key_p(["Escape", "Backspace", "KeyQ"])
		elif d == "kb2":
			m.up = m.up or key_p("ArrowUp"); m.down = m.down or key_p("ArrowDown")
			m.left = m.left or key_p("ArrowLeft"); m.right = m.right or key_p("ArrowRight")
			m.ok = m.ok or any_key_p(["Enter", "Comma", "NumpadEnter"]); m.back = m.back or any_key_p(["Backspace"])
		else:
			var i := int(d[3])
			if i >= pads.size() or pads[i] == null: continue
			var s := stick(i, 0); var sp := stick_prev(i, 0)
			m.up = m.up or pb_p(i, 12) or (s.y < -0.6 and sp.y >= -0.6)
			m.down = m.down or pb_p(i, 13) or (s.y > 0.6 and sp.y <= 0.6)
			m.left = m.left or pb_p(i, 14) or (s.x < -0.6 and sp.x >= -0.6)
			m.right = m.right or pb_p(i, 15) or (s.x > 0.6 and sp.x <= 0.6)
			m.ok = m.ok or pb_p(i, 0); m.back = m.back or pb_p(i, 1)
	return m

func join_presses() -> Array:
	var out := []
	if any_key_p(["Enter", "Space", "KeyE", "KeyJ"]) or mouse.bp[0]: out.append("kb")
	if any_key_p(["Comma", "Numpad1", "NumpadEnter"]): out.append("kb2")
	for i in 4:
		if pb_p(i, 9) or pb_p(i, 0): out.append("pad%d" % i)
	return out
