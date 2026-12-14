class_name Actor3D
extends Node3D
# ============================================================
#  Un personaggio/nemico/boss 3D: modello di Blender con le sue animazioni cotte,
#  più una piccola fisica secondaria a molla (inclinazione per inerzia, sobbalzo ai colpi,
#  schiacciamento) e il crollo con corpo rigido quando muore.
# ============================================================

const LEAN_MAX := 0.42
const CYCLIC := ["idle", "walk", "run", "move", "spin", "down"]
static var FLASH: StandardMaterial3D

var key := ""
var model: Node3D
var ap: AnimationPlayer
var meshes: Array = []
var anim := ""
var yaw := 0.0
var tilt := Vector2.ZERO       # inclinazione (verso cui pende la testa) in metri sul piano
var tilt_v := Vector2.ZERO
var sq := 0.0                  # schiacciamento verticale (+ = basso e largo)
var sq_v := 0.0
var last := Vector3.INF
var vel := Vector3.ZERO
var flashing := false
var alpha := 1.0
var base_scale := 1.0
var dying := false
var joints := {}               # nome del perno -> Node3D (Spalla, Gomito, Mano, Schiena...)
var over := {}                 # pose sovrapposte all'animazione per questo fotogramma: nome -> [Quaternion, peso, additiva]
var held := {}                 # "D"/"S" -> arma impugnata
var resume := {}               # ciclo -> punto in cui era quando è stato interrotto
var rest := {}                 # nome del perno -> trasformazione di riposo (per ripulirlo se degenera)

static func flash_mat() -> StandardMaterial3D:
	if FLASH == null:
		FLASH = StandardMaterial3D.new()
		FLASH.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		FLASH.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		FLASH.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		FLASH.albedo_color = Color(1, 0.92, 0.85, 0.85)
		FLASH.grow = true
		FLASH.grow_amount = 0.004
	return FLASH

func setup(k: String) -> bool:
	key = k
	model = Models.instance(k)
	if model == null: return false
	add_child(model)
	var aps := model.find_children("*", "AnimationPlayer", true, false)
	if aps.size() > 0:
		ap = aps[0]
		ap.playback_default_blend_time = 0.12
		# l'animazione avanza in tick(): così le pose delle braccia (armi) si applicano sopra
		ap.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
		for n in ap.get_animation_list():
			ap.get_animation(n).loop_mode = Animation.LOOP_LINEAR if String(n) in CYCLIC else Animation.LOOP_NONE
	for j in model.find_children("*", "Node3D", true, false):
		if not (j is MeshInstance3D) and not joints.has(String(j.name)):
			joints[String(j.name)] = j; rest[String(j.name)] = j.transform
	meshes = model.find_children("*", "MeshInstance3D", true, false)
	for m in meshes:
		(m as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	return true

func has_anim(n: String) -> bool:
	return ap != null and ap.has_animation(n)

# speed: giri al secondo dell'animazione (1 = la velocità con cui è stata cotta)
func play(n: String, speed := 1.0, blend := 0.14) -> void:
	if ap == null: return
	if not ap.has_animation(n):
		var l := ap.get_animation_list()
		if l.is_empty(): return
		n = l[0]
	if anim != n:
		# un ciclo interrotto (scatto, colpo, fermata breve) riprende dal punto in cui era, non da capo
		if anim in CYCLIC and ap.current_animation == anim:
			resume[anim] = ap.current_animation_position
		ap.play(n, blend)
		if n in CYCLIC and resume.has(n): ap.seek(resume[n], false)
		anim = n
	ap.speed_scale = speed

# riparte da capo (un colpo dopo l'altro)
func restart(n: String, speed := 1.0) -> void:
	if ap == null or not ap.has_animation(n): return
	ap.play(n, 0.04); ap.seek(0.0, true); anim = n; ap.speed_scale = speed

# fase 0..1 di un ciclo (per i passi legati alla distanza percorsa)
func play_phase(n: String, phase: float) -> void:
	play(n, 0.0)
	if ap == null or not ap.has_animation(anim): return
	var L := ap.get_animation(anim).length
	ap.seek(fposmod(phase, 1.0) * L, true)

func anim_len(n: String) -> float:
	if ap == null or not ap.has_animation(n): return 1.0
	return ap.get_animation(n).length

# rotazione di un perno scritta come in Blender (gradi, Euler XYZ, z in alto, +x avanti)
static func bq(x: float, y: float, z := 0.0) -> Quaternion:
	return Quaternion(Basis(Vector3.UP, deg_to_rad(z)) * Basis(Vector3(0, 0, -1), deg_to_rad(y)) * Basis(Vector3.RIGHT, deg_to_rad(x)))

func has_joint(n: String) -> bool: return joints.has(n)

# posa per questo fotogramma (sostituisce l'animazione col peso w)
func set_joint(n: String, x: float, y: float, z := 0.0, w := 1.0) -> void:
	if joints.has(n): over[n] = [bq(x, y, z), w, false]

# rotazione in più sopra l'animazione
func add_joint(n: String, x: float, y: float, z := 0.0) -> void:
	if joints.has(n): over[n] = [bq(x, y, z), 1.0, true]

# arma nella mano "D" (destra) o "S" (sinistra): l'impugnatura (origine del modello) nel pugno
func hold(side: String, w: Node3D, k := 1.0) -> void:
	var hand: Node3D = joints.get("Mano" + side)
	if hand == null or w == null: return
	if w.get_parent() != hand:
		if w.get_parent(): w.get_parent().remove_child(w)
		hand.add_child(w)
	w.transform = Transform3D(Basis.IDENTITY.scaled(Vector3.ONE * k), Vector3(0.015, -0.05, 0))
	held[side] = w

# arma nella mano con un punto preciso dell'arma (grip, coordinate del modello) nel pugno e una rotazione propria
func hold_grip(side: String, w: Node3D, k: float, grip: Vector3, rot := Basis.IDENTITY) -> void:
	var hand: Node3D = joints.get("Mano" + side)
	if hand == null or w == null: return
	if w.get_parent() != hand:
		if w.get_parent(): w.get_parent().remove_child(w)
		hand.add_child(w)
	var b := rot * Basis.from_scale(Vector3.ONE * k)
	w.transform = Transform3D(b, Vector3(0.015, -0.05, 0) - b * grip)
	held[side] = w

# appende l'arma a un perno del corpo (schiena, bacino) con una trasformazione locale
func attach(joint: String, w: Node3D, xf: Transform3D) -> void:
	var j: Node3D = joints.get(joint)
	if j == null or w == null: return
	if w.get_parent() != j:
		if w.get_parent(): w.get_parent().remove_child(w)
		j.add_child(w)
	w.transform = xf
	for sd in held.keys():
		if held[sd] == w: held.erase(sd)

# IK a due ossa: porta la mano del lato dato su target (mondo); pole = verso in cui piegare il gomito.
# w < 1 mescola con la posa che il braccio ha già. Restituisce quanto la mano resta lontana dal bersaglio.
func ik(side: String, target: Vector3, pole: Vector3, w := 1.0) -> float:
	var sh: Node3D = joints.get("Spalla" + side)
	var el: Node3D = joints.get("Gomito" + side)
	var hd: Node3D = joints.get("Mano" + side)
	if sh == null or el == null or hd == null or w <= 0.0: return 0.0
	var S := sh.global_position
	var E := el.global_position
	var H := hd.global_position
	var T := H.lerp(target, clampf(w, 0.0, 1.0))
	var a := S.distance_to(E)
	var b := E.distance_to(H)
	var st := T - S
	var dl := st.length()
	if a < 1e-4 or b < 1e-4 or dl < 1e-4: return 0.0
	var u := st / dl
	var d := clampf(dl, absf(a - b) + 1e-3, a + b - 1e-3)
	var v := pole - u * pole.dot(u)
	if v.length() < 1e-4: v = (E - S) - u * (E - S).dot(u)
	if v.length() < 1e-4: return 0.0
	v = v.normalized()
	var ca := clampf((a * a + d * d - b * b) / (2.0 * a * d), -1.0, 1.0)
	var E2 := S + u * a * ca + v * a * sqrt(1.0 - ca * ca)
	_aim_bone(sh, E - S, E2 - S)
	var H1 := hd.global_position
	var E1 := el.global_position
	_aim_bone(el, H1 - E1, (S + u * d) - E1)
	return maxf(0.0, dl - d)

func _aim_bone(n: Node3D, from: Vector3, to: Vector3) -> void:
	if from.length() < 1e-5 or to.length() < 1e-5: return
	var f := from.normalized()
	var t := to.normalized()
	var ax := f.cross(t)
	var sn := ax.length()
	var cs := f.dot(t)
	if sn < 1e-6: return
	var q := Quaternion(ax / sn, atan2(sn, cs))
	var g := n.global_transform
	g.basis = Basis(q) * g.basis
	n.global_transform = g
	_clean(n)

# il corpo si schiaccia in modo non uniforme: scrivere una posa globale lascerebbe nel perno un po' di
# taglio che, fotogramma dopo fotogramma, cresce fino a stirare braccio e arma all'infinito.
# Il perno torna una rotazione pura con la sua scala di riposo (o la posa di riposo se è già rotto).
func _clean(n: Node3D) -> void:
	var r: Transform3D = rest.get(String(n.name), Transform3D.IDENTITY)
	var b := n.basis
	if not b.is_finite() or not n.position.is_finite() or absf(b.determinant()) < 1e-8:
		n.transform = r; return
	n.basis = Basis(b.orthonormalized().get_rotation_quaternion()) * Basis.from_scale(r.basis.get_scale())

func _apply_pose() -> void:
	for n in over:
		var j: Node3D = joints[n]
		var o: Array = over[n]
		if o[2]: j.quaternion = j.quaternion * (o[0] as Quaternion)
		else: j.quaternion = j.quaternion.slerp(o[0], o[1])
	over.clear()

func kick(dir: Vector2, strength: float) -> void:
	tilt_v += dir.normalized() * strength
	sq_v += strength * 0.6

# pos: piedi nel mondo 3D; face: angolo di gioco verso cui guarda; s: scala
func tick(dt: float, pos: Vector3, face: float, s: float, turn_rate := 14.0) -> void:
	if ap: ap.advance(maxf(dt, 0.0))
	_apply_pose()
	if dt <= 0.0: return
	base_scale = s
	if last != Vector3.INF and pos.distance_to(last) < 3.0:
		var v := (pos - last) / dt
		var acc := (v - vel) / dt
		vel = vel.lerp(v, minf(1.0, dt * 20.0))
		# la parte alta resta indietro quando acceleri e va avanti quando freni; un po' di piega nella corsa
		var target := Vector2(vel.x, vel.z) * 0.018 - Vector2(acc.x, acc.z) * 0.0016
		if target.length() > LEAN_MAX: target = target.normalized() * LEAN_MAX
		tilt_v += (target - tilt) * 90.0 * dt
	else:
		vel = Vector3.ZERO
	tilt_v += -tilt * 60.0 * dt
	tilt_v *= exp(-9.0 * dt)
	tilt += tilt_v * dt
	if tilt.length() > LEAN_MAX: tilt = tilt.normalized() * LEAN_MAX
	sq_v += -sq * 260.0 * dt
	sq_v *= exp(-14.0 * dt)
	sq = clampf(sq + sq_v * dt, -0.25, 0.3)
	last = pos
	position = pos
	yaw = lerp_angle(yaw, -face, minf(1.0, dt * turn_rate))
	var b := Basis(Vector3.UP, yaw)
	var tl := tilt.length()
	if tl > 0.0005:
		b = Basis(Vector3(tilt.y, 0, -tilt.x) / tl, tl) * b
	basis = b.scaled(Vector3(s * (1 + sq * 0.5), s * (1 - sq), s * (1 + sq * 0.5)))

func set_flash(on: bool) -> void:
	if on == flashing: return
	flashing = on
	for m in meshes: (m as MeshInstance3D).material_overlay = flash_mat() if on else null

func set_alpha(a: float) -> void:
	a = clampf(a, 0.0, 1.0)
	if absf(a - alpha) < 0.01: return
	alpha = a
	for m in meshes: (m as MeshInstance3D).transparency = 1.0 - a

# ------------------------------------------------------------ morte: corpo rigido che crolla
func die(world: Node3D, impulse: Vector2) -> void:
	if dying: return
	dying = true
	set_flash(false)
	if ap: ap.speed_scale = 0.0
	var h := 1.7 * base_scale
	var body := RigidBody3D.new()
	body.mass = 60.0 * base_scale
	body.collision_layer = 2
	body.collision_mask = 1
	body.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM
	body.center_of_mass = Vector3(0, h * 0.45, 0)
	body.angular_damp = 1.2
	body.linear_damp = 0.4
	var cs := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(0.55, h, 0.4) * Vector3(maxf(base_scale, 0.6), 1, maxf(base_scale, 0.6))
	cs.shape = box
	cs.position = Vector3(0, h / 2, 0)
	body.add_child(cs)
	var pm := PhysicsMaterial.new()
	pm.bounce = 0.15; pm.friction = 0.9
	body.physics_material_override = pm
	world.add_child(body)
	body.global_transform = Transform3D(Basis(Vector3.UP, yaw), global_position)
	var keep := basis.get_scale()
	get_parent().remove_child(self)
	body.add_child(self)
	transform = Transform3D(Basis.IDENTITY.scaled(keep), Vector3.ZERO)
	var dir := impulse
	if dir.length() < 1.0: dir = Vector2(randf_range(-1, 1), randf_range(-1, 1))
	var push := dir.normalized() * clampf(dir.length() / U.K * 0.35, 1.5, 6.0)
	body.apply_central_impulse(Vector3(push.x, randf_range(1.5, 3.0), push.y) * body.mass)
	# coppia che lo ribalta all'indietro rispetto al colpo
	var axis := Vector3(push.y, 0, -push.x).normalized()
	body.apply_torque_impulse(axis * body.mass * h * randf_range(1.2, 2.0) + Vector3.UP * randf_range(-3, 3))
	var tw := body.create_tween()
	tw.tween_interval(2.6)
	tw.tween_callback(func(): body.freeze = true)
	tw.tween_property(body, "position:y", body.position.y - 1.2 * h, 1.6).set_ease(Tween.EASE_IN)
	tw.tween_callback(body.queue_free)
