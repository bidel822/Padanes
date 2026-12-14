extends Node3D
# ============================================================
#  Vista 3D isometrica: Terrain3D per lo sfondo del livello, sprite di Blender come billboard,
#  luci vere, nebbia e bagliore. Il pavimento (pericoli, ombre, chiazze) è una tela 2D stesa a terra;
#  particelle, fendenti e testi sono disegnati sopra, proiettati con la camera.
# ============================================================
const K := 35.0
const W := 1600.0
const H := 1000.0
const YAW := 45.0
const PITCH := 35.0
const ORTHO := 17.0
const CAM_DIST := 46.0
const HOLD_MELEE := 0.8   # armi in mano: scala rispetto al personaggio
const HOLD_RANGED := 0.6
# impugnature (unità dei modelli delle armi, x lungo l'arma e z in su come in tools/armi.py):
# g = dove la stringe la mano destra, s = dove va la sinistra (assente = arma a una mano),
# rot = gradi attorno all'asse del polso (la fisarmonica sta di traverso davanti al petto)
const GRIP := {
	badile = {g = [0, 0], s = [24, 0]}, forcone = {g = [0, 0], s = [26, 0]}, falce = {g = [0, 0], s = [12, -6]},
	mestolo = {g = [0, 0]}, motosega = {g = [-6, 3], s = [5, 10.5]}, spino = {g = [2, 0]},
	fisarmonica = {g = [46, 0], s = [12, 0], rot = -90.0}, mannaia = {g = [4, 0]}, remo = {g = [-8, 0], s = [24, 0]},
	fionda = {g = [9, 0]}, sparachiodi = {g = [10, -7], s = [22, -6]}, cotechini = {g = [8, -9], s = [15, -6]},
	balestra = {g = [3, -3], s = [20, -2.5]}, lanciaforme = {g = [8, -9], s = [19, -6]}, tromba = {g = [15, 1], s = [8, -6]},
	verderame = {g = [6, -3], s = [20, 0]}, doppietta = {g = [10, -2], s = [26, -4]},
}
const SWAP_PUT := 0.42     # parte del cambio in cui riponi l'arma
const SWAP_GRAB := 0.6     # da qui l'altra è in mano
const MODEL_K := 1.2      # scala extra dei modelli 3D di personaggi e nemici   # distanza della camera ortografica: non cambia l'inquadratura, solo l'aria attraversata
const TEX := ["asfalto", "ciottoli", "erba", "fango", "ghiaia", "marciapiede", "marmo_chiaro", "marmo_scuro", "parquet", "piastrelle_caseificio", "piastrelle_piscina", "prato", "terrazzo"]
const FLOOR_TEX := {asphalt = ["asfalto", "marciapiede"], cobble = ["ciottoli", "marmo_chiaro"], dairy = ["piastrelle_caseificio", "terrazzo"], dance = ["parquet", "marmo_scuro"],
	grass = ["erba", "fango"], marble = ["marmo_chiaro", "marmo_scuro"], mud = ["fango", "ghiaia"], park = ["prato", "ghiaia"], pool = ["piastrelle_piscina", "terrazzo"],
	tiles = ["terrazzo", "marmo_chiaro"], villa = ["ghiaia", "prato"]}
const SURROUND := {"resid": ["prato", "asfalto"], "piazza": ["ciottoli", "fango"], "florida": ["prato", "erba"], "sanlorenzo": ["erba", "fango"], "caseificio": ["ghiaia", "fango"],
	"super": ["asfalto", "ghiaia"], "piscina": ["prato", "terrazzo"], "sagra": ["erba", "ghiaia"], "comune": ["ciottoli", "marmo_scuro"], "porcilaia": ["fango", "erba"], "villa": ["erba", "ghiaia"]}
const WALL_BASE := {"villa": "#c89a4a", "resid": "#5a4a5a", "piazza": "#8a5a3a", "florida": "#2a3a2a", "sanlorenzo": "#1a2a1a", "super": "#d8dce4", "piscina": "#b8d8e0", "comune": "#c8b090", "porcilaia": "#5a4a32", "caseificio": "#e0d8c4", "sagra": "#3a1a3a"}

var cam: Camera3D
var env: Environment
var moon: DirectionalLight3D
var terrain: Node3D
var room_root: Node3D
var ent_root: Node3D
var sprites := {}        # id oggetto -> Sprite3D (solo per ciò che non ha un modello 3D)
var seen := {}
var actors := {}         # id -> Actor3D (personaggi, nemici, boss)
var props3d := {}        # id -> modello dell'oggetto di scena
var weapons := {}        # id -> arma impugnata
var seen_a := {}
var seen_p := {}
var seen_w := {}
var last_t := 0.0
var light_pool: Array = []
var player_lights: Array = []
var served := -1
var doors_key := ""
var door_root: Node3D
var room_decals: Array = []
var _vid := 0

var ground_vp: SubViewport
var ground_node: Node2D
var gpen: Pen
var ov_norm: Node2D
var ov_add: Node2D
var ov_top: Node2D
var pen_n: Pen
var pen_a: Pen
var pen_t: Pen
var hud: Control
var base_xf := Transform2D.IDENTITY
var pxs := 1.0
var shake_off := Vector3.ZERO
var ground_fog: FogMaterial
var blade_pts := {}      # id giocatore -> campioni [base, punta, tempo, colore, bagliore, forte] della lama
var trail_mi: MeshInstance3D
var trail_im: ImmediateMesh
var trail_mat: StandardMaterial3D
var debug_zoom := 1.0     # solo per i test (panoramiche e primi piani)

func _ready() -> void:
	G.view = self
	_build_world()
	_build_layers()
	var hl := CanvasLayer.new()
	hl.layer = 5
	add_child(hl)
	hud = preload("res://scripts/hud.gd").new()
	hl.add_child(hud)

# ---------------------------------------------------------------- mondo
func _build_world() -> void:
	env = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("#07050c")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#3a3050")
	env.ambient_light_energy = 0.6
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = 1.2
	env.glow_enabled = true
	env.glow_intensity = 0.85
	env.glow_strength = 1.1
	env.glow_bloom = 0.04
	env.glow_hdr_threshold = 0.95
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	for i in 7: env.set_glow_level(i, [0.0, 0.6, 0.9, 1.0, 0.8, 0.5, 0.0][i])
	# contatto a terra e luce che rimbalza dai lampioni
	env.ssao_enabled = true
	env.ssao_radius = 0.9
	env.ssao_intensity = 2.2
	env.ssao_power = 1.6
	env.ssao_detail = 0.6
	env.ssil_enabled = true
	env.ssil_radius = 4.0
	env.ssil_intensity = 0.9
	# riflessi sull'acqua e sulle superfici bagnate
	env.ssr_enabled = true
	env.ssr_max_steps = 48
	env.ssr_depth_tolerance = 0.4
	# foschia volumetrica: i coni dei lampioni si vedono nell'aria
	env.volumetric_fog_enabled = true
	env.volumetric_fog_density = 0.0          # l'aria è pulita: la foschia sta solo a terra (FogVolume sotto)
	env.volumetric_fog_albedo = Color("#9aa0b8")
	env.volumetric_fog_anisotropy = 0.6
	env.volumetric_fog_length = CAM_DIST + 40.0
	env.volumetric_fog_detail_spread = 1.5
	env.volumetric_fog_ambient_inject = 0.15
	env.volumetric_fog_sky_affect = 0.0
	env.fog_enabled = true
	env.fog_light_color = Color("#2a3a2a")
	env.fog_density = 0.004
	env.fog_height = 1.2
	env.fog_height_density = 0.35
	env.fog_sky_affect = 0.0
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.07
	env.adjustment_saturation = 1.12
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)
	moon = DirectionalLight3D.new()
	moon.rotation_degrees = Vector3(-52, 160, 0)
	moon.light_color = Color("#8a9ad8")
	moon.light_energy = 0.62
	moon.light_angular_distance = 1.2
	moon.shadow_enabled = true
	moon.shadow_blur = 1.4
	moon.shadow_opacity = 0.9
	moon.light_volumetric_fog_energy = 0.25
	moon.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	moon.directional_shadow_max_distance = 170
	add_child(moon)
	# controluce freddo dalle spalle della scena: contorna sagome e spigoli
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-28, -135, 0)
	rim.light_color = Color("#6a88d8")
	rim.light_energy = 0.35
	rim.light_specular = 0.8
	rim.light_volumetric_fog_energy = 0.0
	add_child(rim)
	# foschia bassa sopra l'arena: più densa vicino al suolo, svanisce salendo
	var fog := FogVolume.new()
	fog.size = Vector3(W / K + 30, 7.0, H / K + 30)
	fog.position = Vector3(W / K / 2, 2.5, H / K / 2)
	var fmat := FogMaterial.new()
	fmat.density = 0.09
	fmat.albedo = Color("#b8bcd0")
	fmat.height_falloff = 0.9
	fmat.edge_fade = 0.4
	fog.material = fmat
	add_child(fog)
	ground_fog = fmat
	# terreno fisico per corpi e detriti
	var ground := StaticBody3D.new()
	ground.collision_layer = 1
	var gs := CollisionShape3D.new()
	gs.shape = WorldBoundaryShape3D.new()
	ground.add_child(gs)
	add_child(ground)
	cam = Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = ORTHO
	cam.near = 1.0
	cam.far = 300.0
	cam.current = true
	# profondità: sfoca appena il fondo lontano e il bordo vicino (effetto diorama leggero)
	var ca := CameraAttributesPractical.new()
	ca.dof_blur_far_enabled = true
	ca.dof_blur_far_distance = CAM_DIST + 17.0
	ca.dof_blur_far_transition = 20.0
	ca.dof_blur_near_enabled = true
	ca.dof_blur_near_distance = CAM_DIST - 15.0
	ca.dof_blur_near_transition = 10.0
	ca.dof_blur_amount = 0.06
	cam.attributes = ca
	add_child(cam)
	_place_camera(Vector3(W / 2 / K, 0, H / 2 / K))
	room_root = Node3D.new(); add_child(room_root)
	ent_root = Node3D.new(); add_child(ent_root)
	_build_terrain()

func _place_camera(target: Vector3) -> void:
	var yaw := deg_to_rad(YAW)
	var pit := deg_to_rad(PITCH)
	var back := Vector3(sin(yaw) * cos(pit), sin(pit), cos(yaw) * cos(pit))
	cam.look_at_from_position(target + back * CAM_DIST, target, Vector3.UP)

func _floor_texture(name: String) -> Texture2D:
	var t: Texture2D = load("res://assets/pavimenti/%s.webp" % name)
	var img: Image = t.get_image()
	if img.is_compressed(): img.decompress()
	img.convert(Image.FORMAT_RGBA8)
	img.resize(256, 256, Image.INTERPOLATE_CUBIC)
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)

func _build_terrain() -> void:
	if not ClassDB.class_exists("Terrain3D"):
		push_warning("Terrain3D non disponibile: uso un piano semplice")
		return
	terrain = ClassDB.instantiate("Terrain3D")
	terrain.name = "Terrain3D"
	terrain.set("region_size", 256)
	terrain.set("vertex_spacing", 0.5)
	add_child(terrain)
	terrain.material.world_background = 0   # NONE
	terrain.material.auto_shader_enabled = false
	for i in TEX.size():
		var ta = ClassDB.instantiate("Terrain3DTextureAsset")
		ta.name = TEX[i]
		ta.albedo_texture = _floor_texture(TEX[i])
		ta.uv_scale = 0.22
		terrain.assets.set_texture_asset(i, ta)

func _tid(n: String) -> int: return maxi(0, TEX.find(n))

# rilievi intorno all'arena: colline alte dietro (nord e ovest), basse davanti per non coprire la vista
func _build_ground(R: Dictionary) -> void:
	if terrain == null: return
	var zid: String = "villa" if R.kind == "hub" else R.zone.id
	var fk: Array = FLOOR_TEX.get(R.floor_kind, ["ghiaia", "fango"])
	var su: Array = SURROUND.get(zid, ["erba", "fango"])
	var a0 := _tid(fk[0]); var a1 := _tid(fk[1])
	var s0 := _tid(su[0]); var s1 := _tid(su[1])
	var N := 384
	var sp := 0.5
	var Wm := W / K
	var Hm := H / K
	var org := Vector3(Wm / 2 - N * sp / 2, 0, Hm / 2 - N * sp / 2)
	var noise := FastNoiseLite.new()
	noise.seed = int(R.seed); noise.frequency = 0.035
	var noise2 := FastNoiseLite.new()
	noise2.seed = int(R.seed) + 7; noise2.frequency = 0.12
	var hi := Image.create_empty(N, N, false, Image.FORMAT_RF)
	var ci := Image.create_empty(N, N, false, Image.FORMAT_RF)
	var co := Image.create_empty(N, N, false, Image.FORMAT_RGBA8)
	var fv: int = R.fv
	var fkind: String = R.floor_kind
	for j in N:
		for i in N:
			var x := org.x + i * sp
			var z := org.z + j * sp
			var dx := maxf(0.0, maxf(-x, x - Wm))
			var dz := maxf(0.0, maxf(-z, z - Hm))
			var d := sqrt(dx * dx + dz * dz)
			var n1 := noise.get_noise_2d(x, z)
			var n2 := noise2.get_noise_2d(x, z)
			var h := 0.0
			if d > 0.6:
				var back := x < 0 or z < 0
				var amp := 9.0 if back else 1.6
				var k := smoothstep(0.6, 14.0, d)
				h = k * amp * (0.65 + 0.35 * n1) + k * 1.2 * n2
				if not back: h = minf(h, 1.4) - smoothstep(10.0, 30.0, d) * 3.0
			hi.set_pixel(i, j, Color(h, 0, 0, 1))
			var base := s0
			var over := s1
			var blend := clampi(int((0.5 + 0.5 * n1) * 255), 0, 255)
			var tint := Color(1, 1, 1, 0.5)
			if d <= 0.0:
				base = a0; over = a1; blend = 0
				var px := x * K
				var py := z * K
				match fkind:
					"asphalt":
						if py < 170 or py > H - 150: base = a1
						elif fv == 1 and absf(px - W / 2) < 90: base = _tid("marciapiede")
					"cobble":
						var r := Vector2(px - W / 2, py - H / 2).length()
						if fv == 0 and ((r > 150 and r < 170) or (r > 250 and r < 270)): base = a1
						elif fv == 2 and int(px / 200) % 2 == int(py / 200) % 2: blend = 90
					"park":
						if fv == 0 and (absf(px - W / 2) < 60 or absf(py - H / 2) < 60): base = a1
						else: blend = clampi(int((n1 - 0.3) * 400), 0, 160)
					"dance":
						if fv == 2 and px > 440 and px < W - 440 and py > 300 and py < H - 260:
							base = a1 if (int(px / 60) + int(py / 60)) % 2 == 0 else _tid("marmo_chiaro")
					_:
						blend = clampi(int((n1 - 0.2) * 300), 0, 140)
				tint = Color(1, 1, 1, 0.5).darkened(clampf(0.25 - 0.25 * n2, 0, 0.35))
			else:
				tint = Color(0.75, 0.78, 0.72, 0.5).darkened(clampf(d / 26.0, 0.0, 0.8))
			ci.set_pixel(i, j, Color(Terrain3DUtil.as_float(Terrain3DUtil.enc_base(base) | Terrain3DUtil.enc_overlay(over) | Terrain3DUtil.enc_blend(blend)), 0, 0, 1))
			co.set_pixel(i, j, tint)
	terrain.data.import_images([hi, ci, co], org, 0.0, 1.0)

func _clear_children(n: Node) -> void:
	for c in n.get_children(): c.queue_free()

func _mat(col, unshaded := false, alpha := false) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = col if col is Color else Color(col)
	if unshaded: m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	if alpha: m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.roughness = 0.85
	return m

func _box(parent: Node3D, pos: Vector3, size: Vector3, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)
	return mi

func _vertical_image(parent: Node3D, tex: Texture2D, left_px: float, texel_px: float, z: float) -> void:
	var s := Sprite3D.new()
	s.texture = tex
	s.centered = false
	s.pixel_size = texel_px / K
	s.position = Vector3(left_px / K, 0.0, z)
	s.shaded = true
	s.alpha_cut = SpriteBase3D.ALPHA_CUT_OPAQUE_PREPASS
	s.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	parent.add_child(s)

func _rebuild_room() -> void:
	served = G.room_serial
	_clear_children(room_root)
	for k in sprites.keys(): sprites[k].queue_free()
	sprites.clear()
	for k in actors.keys():
		if is_instance_valid(actors[k]) and not actors[k].dying: actors[k].queue_free()
	actors.clear()
	props3d.clear()   # figli di room_root, già liberati sopra
	for k in weapons.keys(): weapons[k].queue_free()
	weapons.clear()
	doors_key = ""
	var R: Dictionary = G.room
	_build_ground(R)
	var zid: String = "villa" if R.kind == "hub" else R.zone.id
	var Wm := W / K
	var Hm := H / K
	# muri: alti dietro (nord, ovest), bassi davanti (sud, est) per lasciar vedere l'arena
	var wall := _mat(U.shade(WALL_BASE.get(zid, "#3a3040"), -0.6))
	_box(room_root, Vector3(-0.45, 1.6, Hm / 2), Vector3(0.9, 3.2, Hm + 1.8), wall)
	_box(room_root, Vector3(Wm + 0.3, 0.25, Hm / 2), Vector3(0.6, 0.5, Hm + 1.8), wall)
	_box(room_root, Vector3(Wm / 2 - 3.2, 0.25, Hm + 0.3), Vector3(Wm - 6.4 + 1.2, 0.5, 0.6), wall)
	# facciata (render di Blender) appoggiata al muro nord
	if R.kind == "hub":
		var cm := Models.instance("casolare") if Models.has("casolare") else null
		if cm != null:
			# casolare 3D centrato sul muro nord, con la gronda appena dietro la linea del cortile
			var bb: Array = Models.info("casolare").bbox
			room_root.add_child(cm)
			cm.position = Vector3(W / 2 / K - (bb[0] + bb[3]) / 2, 0, -0.3 + bb[1])
			for mi in cm.find_children("*", "MeshInstance3D", true, false): (mi as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		else:
			var t: Texture2D = load("res://assets/facciate/casolare.webp")
			_vertical_image(room_root, t, 800 - 1392 * 0.5, 0.5, -0.35)
		_box(room_root, Vector3(Wm / 2, 1.2, -0.9), Vector3(Wm + 2, 2.4, 0.6), wall)
	else:
		var fid: String = "super_boss" if zid == "super" and R.kind == "boss" else zid
		var p := "res://assets/facciate/%s.webp" % fid
		var fm := Models.instance("f_" + fid) if Models.has("f_" + fid) else null
		if fm != null:
			room_root.add_child(fm)
			fm.position = Vector3(0, 0, -0.05)
			for mi in fm.find_children("*", "MeshInstance3D", true, false): (mi as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		elif ResourceLoader.exists(p): _vertical_image(room_root, load(p), -60, 1720.0 / 2580.0, -0.35)
		else: _box(room_root, Vector3(Wm / 2, 3, -0.6), Vector3(Wm + 2, 6, 0.6), wall)
	# oggetti a pavimento: acqua e sabbia come geometria vera
	for o in R.props:
		if not o.isFloor: continue
		if o.type == "pool":
			var c := Vector3((o.x + o.w / 2) / K, 0, (o.y + o.h / 2) / K)
			var tile := _mat("#d8e8ec")
			var b := 0.35
			_box(room_root, c + Vector3(0, 0.08, -o.h / K / 2 - b / 2), Vector3(o.w / K + b * 2, 0.16, b), tile)
			_box(room_root, c + Vector3(0, 0.08, o.h / K / 2 + b / 2), Vector3(o.w / K + b * 2, 0.16, b), tile)
			_box(room_root, c + Vector3(-o.w / K / 2 - b / 2, 0.08, 0), Vector3(b, 0.16, o.h / K), tile)
			_box(room_root, c + Vector3(o.w / K / 2 + b / 2, 0.08, 0), Vector3(b, 0.16, o.h / K), tile)
			var wm := _water_mat("#2a8aa8")
			_box(room_root, c + Vector3(0, 0.03, 0), Vector3(o.w / K, 0.02, o.h / K), wm)
		elif o.type == "pond":
			var mi := MeshInstance3D.new()
			var cm := CylinderMesh.new()
			cm.top_radius = o.r / K; cm.bottom_radius = o.r / K; cm.height = 0.04
			mi.mesh = cm
			mi.material_override = _water_mat("#1a4a48")
			mi.position = Vector3(o.x / K, 0.02, o.y / K)
			mi.scale = Vector3(1, 1, 0.8)
			room_root.add_child(mi)
		elif o.type == "sandbox":
			_box(room_root, Vector3((o.x + o.w / 2) / K, 0.06, (o.y + o.h / 2) / K), Vector3(o.w / K, 0.12, o.h / K), _mat("#c8aa6a"))
	# chiazze decorative della zona (fogli p_dec_<zona>_n) sparse a terra
	room_decals = []
	if R.kind != "hub":
		var rng := RandomNumberGenerator.new()
		rng.seed = int(R.seed)
		for i in 14:
			var key := "p_dec_%s_%d" % [zid, i % 3]
			if SPR.has(key): room_decals.append({key = key, x = rng.randf_range(80, W - 80), y = rng.randf_range(200, H - 60), s = rng.randf_range(0.7, 1.2)})
	# luci e nebbia della zona
	var zone = R.zone
	if zone != null:
		var amb := U.col(zone.ambient)
		env.ambient_light_color = Color(amb.r, amb.g, amb.b).lightened(0.32)
		env.fog_light_color = U.col(zone.fog).darkened(0.72)
		if ground_fog: ground_fog.albedo = U.col(zone.fog).lerp(Color("#b8bcd0"), 0.55)
	else:
		env.ambient_light_color = Color("#3a3048")
		env.fog_light_color = Color("#2a2a1a")
	var gr: Array = G.GRADES.get(zid if zid != "villa" else "hub", [1, 1, 1])
	moon.light_color = Color("#8a9ad8") * Color(gr[0], gr[1], gr[2])
	var indoor: bool = zid in ["super", "piscina", "caseificio", "comune"]
	env.ambient_light_energy = 0.95 if indoor else 0.75

func _water_mat(col: String) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(col, 0.82)
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.metallic = 0.4
	m.roughness = 0.06
	m.emission_enabled = true
	m.emission = Color(col).darkened(0.6)
	return m

# ---------------------------------------------------------------- strati 2D
func _build_layers() -> void:
	ground_vp = SubViewport.new()
	ground_vp.size = Vector2i(int(W), int(H))
	ground_vp.transparent_bg = true
	ground_vp.disable_3d = true
	ground_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(ground_vp)
	ground_node = Node2D.new()
	ground_vp.add_child(ground_node)
	ground_node.draw.connect(_draw_ground)
	gpen = Pen.new(ground_node)
	var q := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = Vector2(W / K, H / K)
	q.mesh = pm
	q.position = Vector3(W / K / 2, 0.03, H / K / 2)
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.albedo_texture = ground_vp.get_texture()
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR
	q.material_override = m
	q.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(q)
	var cl := CanvasLayer.new()
	cl.layer = 1
	add_child(cl)
	ov_norm = Node2D.new(); cl.add_child(ov_norm)
	ov_add = Node2D.new(); cl.add_child(ov_add)
	var am := CanvasItemMaterial.new()
	am.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	ov_add.material = am
	ov_top = Node2D.new(); cl.add_child(ov_top)
	ov_norm.draw.connect(_draw_over_norm)
	ov_add.draw.connect(_draw_over_add)
	ov_top.draw.connect(_draw_over_top)
	pen_n = Pen.new(ov_norm); pen_a = Pen.new(ov_add); pen_t = Pen.new(ov_top)
	for p in [pen_n, pen_a, pen_t]: p.proj = proj

# punto del mondo (pixel di gioco, altezza h in pixel) -> schermo
func proj(x: float, y: float, h := 0.0) -> Vector2:
	return cam.unproject_position(Vector3(x / K, h / K, y / K) + shake_off)

func screen_to_world(sp: Vector2) -> Vector2:
	var o := cam.project_ray_origin(sp)
	var d := cam.project_ray_normal(sp)
	if absf(d.y) < 1e-4: return Vector2(G.cam.x, G.cam.y)
	var t := -o.y / d.y
	var hit := o + d * t - shake_off
	return Vector2(hit.x * K, hit.z * K)

func xf_at(h: float) -> Transform2D:
	var o := proj(0, 0, h)
	return Transform2D((proj(100, 0, h) - o) / 100.0, (proj(0, 100, h) - o) / 100.0, o)

# ---------------------------------------------------------------- aggiornamento
func _process(_d: float) -> void:
	if G.room == null:
		ent_root.visible = false
		_redraw(); return
	ent_root.visible = true
	if served != G.room_serial: _rebuild_room()
	var sh: float = FX.shake
	shake_off = Vector3(randf_range(-sh, sh), 0, randf_range(-sh, sh)) / K * 0.6
	cam.size = ORTHO / maxf(0.5, G.cam.z) * debug_zoom
	_place_camera(Vector3(G.cam.x / K, 0, G.cam.y / K) + shake_off)
	shake_off = Vector3.ZERO
	# assi dello schermo sul pavimento per i comandi
	var r := cam.global_basis.x
	var dn := -cam.global_basis.y
	Inp.iso_r = Vector2(r.x, r.z).normalized()
	Inp.iso_d = Vector2(dn.x, dn.z).normalized()
	base_xf = xf_at(0)
	pxs = get_viewport().get_visible_rect().size.y / (cam.size * K)
	for p in [pen_n, pen_a, pen_t]:
		p.base = base_xf; p.pxs = pxs
	_sync_entities()
	_sync_lights()
	_sync_doors()
	_redraw()

func _redraw() -> void:
	ground_node.queue_redraw(); ov_norm.queue_redraw(); ov_add.queue_redraw(); ov_top.queue_redraw()
	if hud: hud.queue_redraw()

func _id_of(o) -> int:
	if o is Object: return o.get_instance_id()
	if not o.has("_vid"):
		_vid += 1; o._vid = _vid + 1000000000
	return o._vid

func _sprite(id: int, key: String) -> Sprite3D:
	var s: Sprite3D = sprites.get(id)
	if s == null:
		s = Sprite3D.new()
		s.centered = false
		s.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		s.alpha_cut = SpriteBase3D.ALPHA_CUT_OPAQUE_PREPASS
		s.shaded = true
		s.double_sided = true
		s.region_enabled = true
		s.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		s.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		ent_root.add_child(s)
		sprites[id] = s
	if s.get_meta("key", "") != key:
		s.texture = SPR.tex(key); s.set_meta("key", key)
	seen[id] = true
	return s

# flip in base alla direzione sullo schermo
func screen_flip(ang: float) -> bool: return base_xf.basis_xform(Vector2(cos(ang), sin(ang))).x < 0

func _frame(s: Sprite3D, key: String, anim: String, f: float, size: float, flip: bool) -> void:
	var m = SPR.meta(key)
	var a = m.anims.get(anim)
	if a == null: a = m.anims.values()[0]
	var i := posmod(int(floor(f)), int(a[1]))
	s.region_rect = Rect2(i * m.fw, a[0] * m.fh, m.fw, m.fh)
	s.pixel_size = size / m.ppm
	s.flip_h = flip
	s.offset = Vector2(-(m.fw - m.fx) if flip else -m.fx, -(m.fh - m.fy))

func _place(s: Sprite3D, x: float, y: float, h := 0.0, toward := 0.0) -> void:
	var p := Vector3(x / K, h / K, y / K)
	if toward != 0.0: p += cam.global_basis.z * toward
	s.position = p

# ---------------------------------------------------------------- modelli 3D
func _actor(id: int, key: String) -> Actor3D:
	var a: Actor3D = actors.get(id)
	if a != null and (not is_instance_valid(a) or a.key != key):
		if is_instance_valid(a) and not a.dying: a.queue_free()
		actors.erase(id); a = null
	if a == null:
		if not Models.has(key): return null
		a = Actor3D.new()
		if not a.setup(key):
			a.free(); return null
		ent_root.add_child(a)
		actors[id] = a
	seen_a[id] = true
	return a

func _prop3d(id: int, key: String) -> Node3D:
	var n: Node3D = props3d.get(id)
	if n == null:
		if not Models.has(key): return null
		n = Models.instance(key)
		if n == null: return null
		n.set_meta("key", key)
		var top: Array = Models.info(key).get("top", [])
		var tops := []
		var all := []
		for m in n.find_children("*", "MeshInstance3D", true, false):
			all.append(m)
			for pre in top:
				if String(m.name).begins_with(pre): tops.append(m); break
		n.set_meta("tops", tops)
		n.set_meta("meshes", all)
		if key == "p_fountain": _fontana(all)
		room_root.add_child(n)
		props3d[id] = n
	seen_p[id] = true
	return n

# fontana: i materiali d'acqua del modello diventano shader animati (increspature, veli che scorrono, schiuma)
const _SH_ACQUA := preload("res://shaders/acqua.gdshader")
const _SH_CASCATA := preload("res://shaders/cascata.gdshader")
const _SH_SCHIUMA := preload("res://shaders/schiuma.gdshader")
const _RING := {"Acqua vasca": 1.3, "Acqua coppa": 0.66, "Acqua coppina": 0.46}
func _fontana(meshes: Array) -> void:
	for mi in meshes:
		var m := mi as MeshInstance3D
		if m.mesh == null: continue
		for i in m.mesh.get_surface_count():
			var src := m.mesh.surface_get_material(i)
			if src == null: continue
			var nm := src.resource_name
			var sm := ShaderMaterial.new()
			if nm.begins_with("Acqua"):
				sm.shader = _SH_ACQUA
				sm.set_shader_parameter("ring_r", _RING.get(nm, 1.0))
			elif nm.begins_with("Cascata") or nm.begins_with("Getto"):
				sm.shader = _SH_CASCATA
				if nm.begins_with("Getto"): sm.set_shader_parameter("speed", 3.0); sm.set_shader_parameter("density", 0.4)
			elif nm.begins_with("Schiuma"):
				sm.shader = _SH_SCHIUMA
			else: continue
			m.set_surface_override_material(i, sm)
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

# velocità di un'animazione legata a un contatore di passi (walk): fotogrammi sprite al secondo / 6
func _step_speed(a: Actor3D, walk: float, frames_per_cycle: float, dt: float) -> float:
	var prev: float = a.get_meta("walk", walk)
	a.set_meta("walk", walk)
	if dt <= 0.0: return 0.0
	var fps := absf(walk - prev) / dt / TAU * frames_per_cycle
	return clampf(fps / 6.0, 0.0, 4.0)

func _overlay(nodes: Array, mat: Material) -> void:
	for m in nodes: (m as MeshInstance3D).material_overlay = mat

# un oggetto distrutto va in pezzi: ogni parte diventa un corpo rigido
func _shatter(n: Node3D, from: Vector2) -> void:
	var parts: Array = n.get_meta("meshes", [])
	parts.sort_custom(func(a, b): return a.get_aabb().get_volume() > b.get_aabb().get_volume())
	var c := n.global_position
	var made := 0
	for m in parts:
		if made >= 14: break
		var mi := m as MeshInstance3D
		var bb := mi.get_aabb()
		var gs := mi.global_basis.get_scale()
		var sz := (bb.size * gs).clamp(Vector3(0.06, 0.06, 0.06), Vector3(4, 4, 4))
		if sz.x * sz.y * sz.z < 0.0004: continue
		var gx := mi.global_transform
		var body := RigidBody3D.new()
		body.collision_layer = 2; body.collision_mask = 1
		body.mass = clampf(sz.x * sz.y * sz.z * 200.0, 0.5, 80.0)
		var cs := CollisionShape3D.new()
		var box := BoxShape3D.new(); box.size = sz
		cs.shape = box
		body.add_child(cs)
		room_root.add_child(body)
		var center := gx * bb.get_center()
		body.global_transform = Transform3D(gx.basis.orthonormalized(), center)
		mi.get_parent().remove_child(mi)
		body.add_child(mi)
		mi.transform = Transform3D(Basis.IDENTITY.scaled(gs), -(bb.get_center() * gs))
		var out := (center - Vector3(from.x / K, center.y, from.y / K))
		out.y = 0
		var dir := out.normalized() if out.length() > 0.01 else Vector3(randf_range(-1, 1), 0, randf_range(-1, 1)).normalized()
		body.apply_central_impulse((dir * randf_range(3, 7) + Vector3.UP * randf_range(3, 7)) * body.mass)
		body.apply_torque_impulse(Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1)) * body.mass * 2.0)
		var tw := body.create_tween()
		tw.tween_interval(randf_range(2.5, 3.5))
		tw.tween_callback(func(): body.freeze = true)
		tw.tween_property(body, "position:y", body.position.y - 1.5, 1.2)
		tw.tween_callback(body.queue_free)
		made += 1
	n.queue_free()

func has_actor(o) -> bool:
	return o != null and actors.has(o.get_instance_id())

# Braccia sopra l'animazione di corsa: fendenti, affondi, carica, mira e rinculo. Angoli come in Blender
# (gradi): y negativo porta il braccio in avanti, z positivo lo gira verso sinistra. Restituisce dove guarda il busto.
func _pose_player(a: Actor3D, p, dt: float) -> float:
	var face: float = p.aim
	var s = p.swing
	var m: Dictionary = p.melee
	var chg = p.chg
	# ---- destra: l'arma che hai in mano (durante il cambio la mano è guidata dall'IK in _swap_arm)
	var ih := _inhand(p)
	if ih == "ranged":
		_pose_ranged(a, p, dt)
		return face
	a.set_meta("aimw", 0.0)
	if ih == "":
		return face
	if p.sup != null:
		face = _pose_super(a, p)
	elif s != null:
		var k: float = clampf(s.t / s.dur, 0.0, 1.0)
		var e := 1.0 - pow(1.0 - k, 3)
		if s.type == "thrust":
			var ext := sin(minf(1.0, k * 1.4) * PI / 2)
			if k > 0.75: ext = lerpf(ext, 0.55, (k - 0.75) / 0.25)
			a.set_joint("SpallaD", -4, lerpf(28, -86, ext), lerpf(4, 14, ext))
			a.set_joint("GomitoD", 0, lerpf(-118, -2, ext))
			a.set_joint("ManoD", 0, 90)
			a.add_joint("Schiena", 0, lerpf(-4, 16, ext), lerpf(24, -16, ext))
		else:
			var full: bool = s.arc >= TAU - 0.01
			face = p.weaponAng if full else p.aim + angle_difference(p.aim, p.weaponAng) * 0.4
			var yaw := -rad_to_deg(angle_difference(-a.yaw, p.weaponAng))
			var twist := clampf(yaw * 0.35, -30.0, 30.0)
			var smash: bool = m.id == "mestolo" or (s.fin and m.id == "mannaia") or s.get("style", "") == "smash"
			var pitch := -84.0
			if s.get("style", "") == "grind": pitch = -78.0 + sin(s.t * 50.0) * 6.0
			elif smash: pitch = lerpf(-165, -45, e)
			elif s.fin: pitch = lerpf(-118, -72, e)
			a.add_joint("Schiena", 0, lerpf(-12, 32, e) if smash else 10.0, twist)
			a.set_joint("SpallaD", -6, pitch, clampf(yaw - twist, -105.0, 85.0))
			a.set_joint("GomitoD", 0, -10)
			a.set_joint("ManoD", 0, 72.0 if smash else 14.0 - pitch)
	elif chg != null and chg.kind == "melee":
		var ck: float = p.charge_k()
		a.add_joint("Schiena", 0, 8, -30 * ck)
		a.set_joint("SpallaD", -12, -55, -80 * ck)
		a.set_joint("GomitoD", 0, -45)
		a.set_joint("ManoD", 0, 80)
	else:
		# pronto: lama avanti e un po' in basso, il braccio segue la corsa
		a.set_joint("GomitoD", 0, -50, 0, 0.85)
		a.set_joint("ManoD", 0, 62)
	return face

# arma a distanza nella destra: bassa e pronta, poi in mira quando spari o carichi (la sinistra la regge con l'IK)
func _pose_ranged(a: Actor3D, p, dt: float) -> void:
	var chg = p.chg
	var aiming: bool = (p.clock - p.lastShot) < 0.5 or (chg != null and chg.kind == "ranged")
	var aw: float = move_toward(a.get_meta("aimw", 0.0), 1.0 if aiming else 0.0, dt * (16.0 if aiming else 4.0))
	a.set_meta("aimw", aw)
	var rc: float = p.recoil
	var shake: float = sin(G.time * 70) * 2.0 * p.charge_k() if chg != null and chg.kind == "ranged" else 0.0
	if p.ranged.id == "tromba":
		# alla bocca
		a.set_joint("SpallaD", -6, lerpf(-30, -62, aw) + rc * 8 + shake, lerpf(14, 22, aw))
		a.set_joint("GomitoD", 0, lerpf(-80, -110, aw))
		a.set_joint("ManoD", 0, lerpf(100, 170, aw) - rc * 10)
		a.add_joint("Testa", 0, -8 * aw)
		return
	a.add_joint("Schiena", 0, 4 * aw, -10 * aw)
	a.set_joint("SpallaD", -4, lerpf(-18, -58, aw) + rc * 10 + shake, lerpf(10, 18, aw))
	a.set_joint("GomitoD", 0, lerpf(-72, -44, aw) - rc * 14)
	a.set_joint("ManoD", 0, lerpf(88, 102, aw) - rc * 20)

# posa del braccio armato durante la super: colpi dall'alto, affondi o rotazioni a seconda dell'arma
func _pose_super(a: Actor3D, p) -> float:
	var s = p.sup
	var t: float = s.t
	var face: float = p.aim
	match s.id:
		"badile", "mestolo":
			# su fino al cielo, poi giù di schianto (il mestolo aspetta che la pentola arrivi)
			var t0 := 0.12 if s.id == "badile" else 0.5
			var k := clampf((t - t0 * 0.6) / (t0 * 0.4 + 0.08), 0.0, 1.0)
			var e := 1.0 - pow(1.0 - k, 3)
			var pitch := lerpf(-172, -40, e) if t > t0 * 0.6 else lerpf(-90, -172, t / (t0 * 0.6))
			face = s.get("ang", p.aim) if s.id == "badile" else p.aim
			a.add_joint("Schiena", 0, lerpf(-14, 34, e), 0)
			a.set_joint("SpallaD", -6, pitch, 0)
			a.set_joint("GomitoD", 0, -8)
			a.set_joint("ManoD", 0, 72)
		"forcone":
			# carica a lancia in resta
			face = s.ang
			a.set_joint("SpallaD", -4, -84, 12)
			a.set_joint("GomitoD", 0, -4)
			a.set_joint("ManoD", 0, 90)
			a.add_joint("Schiena", 0, 18, -14)
		"fisarmonica":
			# mantice: il braccio si apre e si chiude a tempo
			var o := sin(t * 10)
			a.add_joint("Schiena", 0, 6, o * 10)
			a.set_joint("SpallaD", -10, -70 + o * 20, -40 + o * 40)
			a.set_joint("GomitoD", 0, -60 + o * 30)
			a.set_joint("ManoD", 0, 60)
		_:
			# trottola: braccio teso di lato, il corpo segue l'arma
			face = p.weaponAng
			var down := 10.0 if s.id == "motosega" else 0.0
			a.add_joint("Schiena", 0, 12, 0)
			a.set_joint("SpallaD", -8, -84 + down + sin(t * 40) * 4, 30)
			a.set_joint("GomitoD", 0, -8)
			a.set_joint("ManoD", 0, 14 + 84 - down)
	return face

# ------------------------------------------------------------ armi: in mano, a tracolla, cambio
func _swap_k(p) -> float:
	return 1.0 - p.swapT / Player.SWAP if p.swapT > 0.0 and p.sup == null else -1.0

# quale arma è in mano adesso ("" = mani vuote, a metà del cambio)
func _inhand(p) -> String:
	if p.sup != null: return "melee"
	var k := _swap_k(p)
	if k < 0.0 or k < SWAP_PUT: return p.hand
	return "" if k < SWAP_GRAB else p.swapTo

func _grip_pt(id: String, which: String) -> Vector3:
	var g: Array = GRIP.get(id, {}).get(which, [0, 0])
	return Vector3(g[0] / 35.0, g[1] / 35.0, 0.0)

# arma riposta sul perno "Petto": quella da mischia di traverso con il manico sopra la spalla destra,
# quella a distanza a tracolla con l'impugnatura dietro il fianco destro e la canna verso la spalla sinistra
func _holster_xf(kind: String, id: String, k: float) -> Transform3D:
	var X: Vector3
	var Gp: Vector3
	if id == "fisarmonica":
		# come uno zaino, di traverso sulla schiena
		X = Vector3(0, 0, 1); Gp = Vector3(-0.3, -0.12, 0.39)
	elif kind == "melee":
		X = Vector3(0.0, -0.75, -0.66).normalized(); Gp = Vector3(-0.22, 0.13, 0.16)
	else:
		X = Vector3(0.0, 0.8, -0.6).normalized(); Gp = Vector3(-0.18, -0.36, 0.12)
	var Z := Vector3(-1, 0, 0)
	var Y := Z.cross(X).normalized()
	if id == "fisarmonica": Y = Vector3.UP
	Z = X.cross(Y)
	var B := Basis(X, Y, Z) * Basis.from_scale(Vector3.ONE * k)
	return Transform3D(B, Gp - B * _grip_pt(id, "g"))

# posizione dell'arma rispetto al corpo (metri del modello: x avanti, y su, z a destra):
# il punto 'anchor' dell'arma sta in 'pos' e l'arma punta lungo X, con il suo "sopra" verso up
func _wxf(k: float, anchor: Vector3, pos: Vector3, X: Vector3, up := Vector3.UP) -> Transform3D:
	X = X.normalized()
	var Y := (up - X * up.dot(X)).normalized()
	var B := Basis(X, Y, X.cross(Y)) * Basis.from_scale(Vector3.ONE * k)
	return Transform3D(B, pos - B * anchor)

# a riposo e in mira l'arma si mette dove deve stare e le mani la vanno a prendere (IK);
# nei colpi da mischia comanda il braccio (pose a mano) e l'arma lo segue
func _place_held(a: Actor3D, p, w: Node3D, id: String, kind: String, dt: float) -> void:
	var two: bool = GRIP.get(id, {}).has("s")
	var xf: Transform3D
	var wt := 1.0
	if kind == "ranged":
		var aw: float = a.get_meta("aimw", 0.0)
		var rc: float = p.recoil
		var lo := _wxf(HOLD_RANGED, _grip_pt(id, "g"), Vector3(0.22, 1.0, 0.18), Vector3(0.85, -0.35, -0.3))
		var hi: Transform3D
		if id == "tromba":
			hi = _wxf(HOLD_RANGED, Vector3(-1.0 / 35.0, 0, 0), Vector3(0.16 - rc * 0.03, 1.6, 0.0), Vector3(1, 0.05 + rc * 0.2, 0))
		elif two:
			hi = _wxf(HOLD_RANGED, _grip_pt(id, "g"), Vector3(0.34 - rc * 0.07, 1.22, 0.13), Vector3(1, rc * 0.3, 0))
		else:
			hi = _wxf(HOLD_RANGED, _grip_pt(id, "g"), Vector3(0.45 - rc * 0.08, 1.3, 0.12), Vector3(1, 0.08 + rc * 0.3, 0))
		xf = lo.interpolate_with(hi, aw)
	else:
		# in guardia finché non colpisci: a due mani di traverso davanti al corpo, a una mano alzata davanti
		var idle: bool = p.swing == null and p.chg == null and p.sup == null
		wt = move_toward(a.get_meta("rw", 0.0), 1.0 if idle else 0.0, dt * (6.0 if idle else 30.0))
		a.set_meta("rw", wt)
		if wt <= 0.001: return
		if id == "fisarmonica":
			xf = _wxf(HOLD_MELEE, _grip_pt(id, "g"), Vector3(0.3, 1.18, 0.34), Vector3(0, 0, 1))
		elif id == "motosega":
			xf = _wxf(HOLD_MELEE, _grip_pt(id, "g"), Vector3(0.22, 1.0, 0.18), Vector3(1, -0.15, -0.12))
		elif not two:
			xf = _wxf(HOLD_MELEE, _grip_pt(id, "g"), Vector3(0.24, 1.02, 0.26), Vector3(0.5, 0.8, -0.05))
		else:
			xf = _wxf(HOLD_MELEE, _grip_pt(id, "g"), Vector3(0.2, 0.95, 0.2), Vector3(0.7, 0.45, -0.5))
	var W := a.global_transform * xf
	a.ik("D", W * _grip_pt(id, "g"), a.global_basis * Vector3(-0.3, -1.0, 0.7), wt)
	w.global_transform = w.global_transform.interpolate_with(W, wt)

# il braccio destro va a riporre l'arma e a prendere l'altra dove stanno sulla schiena
func _swap_arm(a: Actor3D, p, k: float) -> void:
	var hand: Node3D = a.joints.get("ManoD")
	var chest: Node3D = a.joints.get("Petto")
	if hand == null or chest == null: return
	var ids := {melee = [p.melee.id, HOLD_MELEE], ranged = [p.ranged.id, HOLD_RANGED]}
	var hf: Array = ids[p.hand]
	var ht: Array = ids[p.swapTo]
	var Hf: Vector3 = chest.global_transform * _holster_xf(p.hand, hf[0], hf[1]) * _grip_pt(hf[0], "g")
	var Ht: Vector3 = chest.global_transform * _holster_xf(p.swapTo, ht[0], ht[1]) * _grip_pt(ht[0], "g")
	var R0 := hand.global_position
	var tgt: Vector3
	if k < SWAP_PUT: tgt = R0.lerp(Hf, ease(k / SWAP_PUT, -2.0))
	elif k < SWAP_GRAB: tgt = Hf.lerp(Ht, ease((k - SWAP_PUT) / (SWAP_GRAB - SWAP_PUT), -2.0))
	else: tgt = Ht.lerp(R0, ease((k - SWAP_GRAB) / (1.0 - SWAP_GRAB), -2.0))
	a.ik("D", tgt, a.global_basis * Vector3(-0.4, -1.0, 0.8))

# campiona la lama (dal manico alla punta) mentre fende: ne esce una scia 3D attaccata all'arma vera
func _blade_trail(pid: int, p, w: Node3D, mk: String, t: float) -> void:
	if p.swing == null and p.sup == null: return
	var arr: Array = blade_pts.get(pid, [])
	var L: float = Models.info(mk).bbox[3]
	var gt := w.global_transform
	if not gt.is_finite(): return
	var tip: Vector3 = gt * Vector3(L, 0, 0)
	# un salto (teletrasporto, scatto della super) non va unito alla scia di prima
	if not arr.is_empty() and (arr[arr.size() - 1][1] as Vector3).distance_to(tip) > 2.5: arr.clear()
	var strong: bool = p.sup != null or p.swing.charged or p.swing.fin
	arr.append([gt * Vector3(L * 0.22, 0, 0), tip, t, U.col(p.melee.color), U.col(p.melee.glow), strong])
	blade_pts[pid] = arr
	if randf() < 0.6:
		FX.add({x = tip.x * K, y = tip.z * K, z = tip.y * K / FX.ZK, vx = randf_range(-70, 70), vy = randf_range(-70, 70), life = 0.28, size = 3.0, color = p.melee.glow, type = "dot"})

func _build_trails(t: float) -> void:
	if trail_mi == null or not is_instance_valid(trail_mi):
		trail_im = ImmediateMesh.new()
		trail_mat = StandardMaterial3D.new()
		trail_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		trail_mat.vertex_color_use_as_albedo = true
		trail_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		trail_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		trail_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
		trail_mat.albedo_color = Color(1.1, 1.1, 1.1)
		trail_mi = MeshInstance3D.new()
		trail_mi.mesh = trail_im
		trail_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		trail_mi.extra_cull_margin = 1000.0
		add_child(trail_mi)
	trail_im.clear_surfaces()
	for pid in blade_pts.keys():
		var arr: Array = blade_pts[pid]
		while not arr.is_empty() and t - arr[0][2] > (0.2 if arr[0][5] else 0.12): arr.pop_front()
		if arr.size() < 2:
			if arr.is_empty(): blade_pts.erase(pid)
			continue
		# curva morbida tra i campioni (Catmull-Rom), poi un nastro sottile sulla parte esterna della lama
		var pts: Array = []
		for i in range(1, arr.size()):
			var q0: Array = arr[maxi(0, i - 2)]
			var q1: Array = arr[i - 1]
			var q2: Array = arr[i]
			var q3: Array = arr[mini(arr.size() - 1, i + 1)]
			for k in 4:
				var u := k / 4.0
				pts.append([_cr(q0[0], q1[0], q2[0], q3[0], u), _cr(q0[1], q1[1], q2[1], q3[1], u), lerpf(q1[2], q2[2], u)])
		var last: Array = arr[arr.size() - 1]
		pts.append([last[0], last[1], last[2]])
		var col: Color = last[3]
		var hot: Color = Color(1, 0.97, 0.9) if last[5] else last[4]
		var life := 0.2 if last[5] else 0.12
		trail_im.surface_begin(Mesh.PRIMITIVE_TRIANGLES, trail_mat)
		for i in range(1, pts.size()):
			var A: Array = pts[i - 1]
			var B: Array = pts[i]
			var fa := pow(clampf(1.0 - (t - A[2]) / life, 0.0, 1.0), 1.6)
			var fb := pow(clampf(1.0 - (t - B[2]) / life, 0.0, 1.0), 1.6)
			# righe: 55% della lama (trasparente) -> 88% (colore) -> punta (bagliore)
			var rows := [[(A[0] as Vector3).lerp(A[1], 0.55), (B[0] as Vector3).lerp(B[1], 0.55), Color(col, 0.0), Color(col, 0.0)],
				[(A[0] as Vector3).lerp(A[1], 0.88), (B[0] as Vector3).lerp(B[1], 0.88), Color(col, 0.4 * fa), Color(col, 0.4 * fb)],
				[A[1], B[1], Color(hot, 0.85 * fa), Color(hot, 0.85 * fb)]]
			for r in 2:
				var R0: Array = rows[r]
				var R1: Array = rows[r + 1]
				for v in [[R0[0], R0[2]], [R1[0], R1[2]], [R1[1], R1[3]], [R0[0], R0[2]], [R1[1], R1[3]], [R0[1], R0[3]]]:
					trail_im.surface_set_color(v[1]); trail_im.surface_add_vertex(v[0])
		trail_im.surface_end()

static func _cr(p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3, u: float) -> Vector3:
	var u2 := u * u
	return 0.5 * ((2.0 * p1) + (p2 - p0) * u + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * u2 + (3.0 * p1 - p0 - 3.0 * p2 + p3) * u2 * u)

func _weapon(id: int, key: String) -> Node3D:
	var w: Node3D = weapons.get(id)
	if w != null and not is_instance_valid(w):
		weapons.erase(id); w = null
	if w != null and w.get_meta("key", "") != key:
		w.queue_free(); weapons.erase(id); w = null
	if w == null:
		if not Models.has(key): return null
		w = Node3D.new()
		var m := Models.instance(key)
		w.add_child(m)
		for mi in m.find_children("*", "MeshInstance3D", true, false): (mi as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		w.set_meta("key", key)
		ent_root.add_child(w)
		weapons[id] = w
	seen_w[id] = true
	return w

func _sync_entities() -> void:
	seen.clear(); seen_a.clear(); seen_p.clear(); seen_w.clear()
	var t: float = G.time
	var dt := clampf(t - last_t, 0.0, 0.1)
	last_t = t
	var CS: float = G.CHAR_SCALE * MODEL_K
	var R: Dictionary = G.room
	# oggetti del livello
	for o in R.props:
		if o.isFloor: continue
		var key: String = G.prop_key(o)
		var id := _id_of(o)
		var x: float = o.x + o.w / 2 if o.shape == "rect" else o.x
		var y: float = o.y + o.h / 2 if o.shape == "rect" else o.y
		var dx := 0.0
		var size := 1.0
		var blink := false
		if o.has("fuse"):
			var k: float = 1 - o.fuse / o.fuseMax
			dx = sin(t * 70) * (1 + k * 4)
			blink = sin(t * (8 + k * 30)) > 0
			size = 1 + k * 0.12 + (0.03 if blink else 0.0)
		elif o.get("hitT", 0.0) > 0:
			o.hitT -= 1.0 / 60
			dx = cos(o.get("hitAng", 0.0)) * o.hitT * 14 + sin(t * 90) * o.hitT * 7
		var n := _prop3d(id, key)
		if n != null:
			n.position = Vector3((x + dx) / K, 0, y / K)
			n.scale = Vector3.ONE * size
			if o.type == "swing" or o.type == "musico":
				var ap := n.find_child("AnimationPlayer", true, false) as AnimationPlayer
				if ap and not ap.is_playing():
					ap.play("idle")
					if o.type == "musico": ap.seek(o.seed * 0.013, true)   # non tutti a tempo uguale
			var on: bool = blink
			if n.get_meta("blink", false) != on:
				n.set_meta("blink", on)
				_overlay(n.get_meta("meshes"), Actor3D.flash_mat() if on else null)
			var tops: Array = n.get_meta("tops")
			if not tops.is_empty():
				var under := false
				var rad: float = o.get("canopy", 60.0) if o.type == "tree" else 70.0
				for p in G.players:
					if absf(p.x - x) < rad and p.y < y + 10 and p.y > y - rad * 2.3: under = true
				var f := lerpf(n.get_meta("fade", 0.0), 0.7 if under else 0.0, 0.15)
				n.set_meta("fade", f)
				for m in tops: (m as MeshInstance3D).transparency = f
				if o.type == "tree": n.rotation.y = sin(t * 0.7 + o.x) * 0.03
			continue
		# senza modello: lo sprite di prima
		if not SPR.has(key): continue
		var s := _sprite(id, key)
		_frame(s, key, "idle", t * 4 if o.type == "swing" else 0.0, size, false)
		_place(s, x + dx, y)
		s.modulate = Color(1, 0.4, 0.3) * 1.5 if blink else Color.WHITE
	# sopravvissuti di Villa Angeli
	if G.mode == "hub":
		for n in G.npcs:
			var key := "npc%d" % n.seed
			var a := _actor(_id_of(n), key)
			if a != null:
				a.play("idle", 7.0 / 6.0)
				a.tick(dt, Vector3(n.x / K, 0, n.y / K), n.face, 15.0 / 16.0 * CS)
				continue
			if not SPR.has(key): continue
			var s := _sprite(_id_of(n), key)
			_frame(s, key, "idle", (t + n.seed) * 7, 15.0 / 16.0 * CS, screen_flip(n.face))
			_place(s, n.x, n.y)
	# giocatori
	for p in G.players:
		var key: String = p.sprite if p.sprite != "" else "giocatore%d" % (p.idx + 1)
		# a Villa Angeli (zona sicura) casco e maschera si tolgono
		if G.mode == "hub" and p.sprite == "" and Models.has(key + "_sicuro"): key += "_sicuro"
		var pid: int = p.get_instance_id()
		var a := _actor(pid, key)
		# corre finché non si è fermato davvero (niente sfarfallio corsa/attesa quando rallenta o riparte)
		var mvT: float = 0.15 if p.moving else (a.get_meta("mvT", 0.0) - dt if a != null else 0.0)
		if a != null: a.set_meta("mvT", mvT)
		var anim := "down" if p.down else ("dash" if p.dashT > 0 else ("run" if mvT > 0 else "idle"))
		if a != null:
			var sc: float = p.r / 16.0 * CS
			match anim:
				"run": a.play("run", maxf(0.4, _step_speed(a, p.walk, 8.0, dt)))
				"dash": a.play("dash", 14.0 / 6.0, 0.06)
				"down": a.play("down", 7.0 / 6.0, 0.25)
				_: a.play("idle", 7.0 / 6.0)
			if anim != "run": a.set_meta("walk", p.walk)
			var hit: bool = p.hurtFlash > 0.2
			if hit and not a.flashing: a.kick(Vector2(cos(p.aim + PI), sin(p.aim + PI)), 2.5)
			a.set_flash(hit)
			var armed: bool = not p.down and not p.ghost
			var face: float = _pose_player(a, p, dt) if armed else p.aim
			var spin_turn: bool = (p.swing != null and p.swing.arc >= TAU - 0.01) or (p.sup != null and not p.sup.id in ["badile", "mestolo", "forcone", "fisarmonica"])
			a.tick(dt, Vector3(p.x / K, 0, p.y / K), face, sc, 60.0 if spin_turn else 22.0)
			a.visible = not (p.inv > 0 and p.dashT <= 0 and not p.down and sin(t * 40) > 0.6)
			a.set_alpha((0.35 + sin(t * 6) * 0.1) if p.ghost else 1.0)
			# un'arma in mano (destra, con la sinistra sull'impugnatura se è a due mani), l'altra a tracolla
			if armed:
				var mk: String = "w_" + p.melee.id
				var rk: String = "w_" + p.ranged.id
				var wm := _weapon(pid * 4 + 1, mk)
				var w2 := _weapon(pid * 4 + 2, rk)
				var ih := _inhand(p)
				var sk := _swap_k(p)
				var wh: Node3D = null
				var hid := ""
				for q in [["melee", wm, p.melee.id, HOLD_MELEE], ["ranged", w2, p.ranged.id, HOLD_RANGED]]:
					var w: Node3D = q[1]
					if w == null: continue
					if q[0] == ih:
						a.hold_grip("D", w, q[3], _grip_pt(q[2], "g"), Basis(Vector3.UP, deg_to_rad(GRIP.get(q[2], {}).get("rot", 0.0))))
						wh = w; hid = q[2]
					else:
						a.attach("Petto", w, _holster_xf(q[0], q[2], q[3]))
				if sk >= 0.0: _swap_arm(a, p, sk)
				elif wh != null: _place_held(a, p, wh, hid, ih, dt)
				if wh != null and GRIP.get(hid, {}).has("s") and (sk < 0.0 or sk > 0.85):
					var w8: float = 1.0 if sk < 0.0 else (sk - 0.85) / 0.15
					a.ik("S", wh.global_transform * _grip_pt(hid, "s"), a.global_basis * Vector3(-0.3, -1.0, -0.7), w8)
				if ih == "melee" and wm != null: _blade_trail(pid, p, wm, mk, t)
				if ih == "ranged" and w2 != null:
					if a.get_meta("aimw", 0.0) > 0.97:
						# bocca dell'arma nel mondo -> dove nascono proiettili e vampate (avanti, di lato, quota)
						var tip: Vector3 = w2.global_transform * Vector3(Models.info(rk).bbox[3], 0, 0)
						var d := Vector2(tip.x * K - p.x, tip.z * K - p.y)
						var dir := Vector2(cos(p.aim), sin(p.aim))
						p.muz = Vector3(d.dot(dir), d.dot(Vector2(-dir.y, dir.x)), tip.y * K / FX.ZK)
			continue
		if not SPR.has(key): continue
		var s := _sprite(pid, key)
		var f: float = p.walk / TAU * 8 if anim == "run" else t * (14.0 if anim == "dash" else 7.0)
		_frame(s, key, anim, f, p.r / 16.0 * CS, screen_flip(p.aim))
		_place(s, p.x, p.y)
		var al := 1.0
		if p.inv > 0 and p.dashT <= 0 and not p.down and sin(t * 40) > 0.3: al = 0.5
		if p.ghost: al *= 0.35 + sin(t * 6) * 0.1
		var col := Color(4, 3.4, 3.4) if p.hurtFlash > 0.2 else Color.WHITE
		s.modulate = Color(col, al)
	# nemici
	for e in G.enemies:
		var eid: int = e.get_instance_id()
		var L: Dictionary = e.look if e.look != null else {}
		var base_s: float = e.r / e.def.r if e.def != null and e.def.get("r", 0) else 1.0
		var fy := 0.0
		if e.flying: fy = 22 + sin(t * 4 + e.seed) * 5
		if e.fuse > 0: base_s *= 1 + (1 - e.fuse / 0.85) * 0.3
		var fl: bool = e.flash > 0 or (e.fuse > 0 and sin(t * 40) > 0)
		var a := _actor(eid, e.type)
		if a != null:
			var zombie: bool = L.get("kind", "") == "zombie"
			if zombie:
				if e.windup: a.play("windup", 1.0, 0.08)
				elif e.striking: a.play("strike", 1.0, 0.05)
				else: a.play("walk", maxf(0.12, _step_speed(a, e.walk, 8.0, dt)) if e.moving else 0.12)
			else:
				var walker: bool = L.get("kind", "") in ["dog", "nutria", "cow", "piglet", "binder", "duck"]
				if e.windup: a.play("windup", 1.0, 0.08)
				elif walker: a.play("move", _step_speed(a, e.walk, 12.0, dt) if e.moving else 0.0)
				else: a.play("move", (22.0 if e.charging else 10.0) / 6.0)
			var h: float = (fy + e.z) / K
			var sc: float = base_s * CS
			if e.state == "spawn":
				var k := clampf(1 - e.st / 0.7, 0, 1)
				if e.flying: a.set_alpha(k)
				else: h -= (1 - k) * Models.height(e.type) * sc
			else: a.set_alpha(1.0)
			if fl and not a.flashing: a.kick(Vector2(e.kx, e.ky), 3.0)
			a.set_flash(fl)
			var jit := Vector3(randf_range(-1.5, 1.5) / K, 0, 0) if e.windup else Vector3.ZERO
			a.tick(dt, Vector3(e.x / K, h, e.y / K) + jit, e.face, sc)
			a.set_meta("kb", Vector2(e.kx, e.ky))
			a.set_meta("mortal", true)
			continue
		if not SPR.has(e.type): continue
		var s := _sprite(eid, e.type)
		var anim: String
		var f: float
		if L.get("kind", "") == "zombie":
			anim = "windup" if e.windup else ("strike" if e.striking else "walk")
			f = (e.walk / TAU * 8 if e.moving else 0.0) if anim == "walk" else t * 6
		else:
			anim = "windup" if e.windup else "move"
			var walker: bool = L.get("kind", "") in ["dog", "nutria", "cow", "piglet", "binder", "duck"]
			f = t * 6 if anim == "windup" else ((e.walk / TAU * 12 if e.moving else 0.0) if walker else t * (22.0 if e.charging else 10.0))
		_frame(s, e.type, anim, f, base_s * CS, screen_flip(e.face))
		_place(s, e.x + (randf_range(-1.5, 1.5) if e.windup else 0.0), e.y, fy + e.z)
		var al := 1.0
		if e.state == "spawn": al = clampf(1 - e.st / 0.7, 0, 1)
		s.modulate = Color(Color(4, 4, 4) if fl else Color.WHITE, al)
	# boss
	var b = G.boss
	if b != null:
		var key: String = "boss_" + b.id
		var bid: int = b.get_instance_id()
		var a := _actor(bid, key)
		if a != null and not a.dying:
			var jit := randf_range(-1.5, 1.5) / K if b.windup else 0.0
			if b.id == "giostra":
				a.play("spin", 0.0)
				a.tick(dt, Vector3(b.x / K + jit, b.z / K, b.y / K), b.spin, b.r / 70.0 * CS, 1000.0)
				for i in b.kids.size():
					var kd = b.kids[i]
					if not kd.alive: continue
					var ka := _actor(bid + 100 + i, "cavallino")
					if ka == null: continue
					var ang: float = b.spin + i * TAU / b.kids.size()
					ka.play("move", 1.4)
					ka.tick(dt, Vector3((b.x + cos(ang) * b.r * 0.68) / K, (8 + sin(t * 5 + ang) * 5) / K, (b.y + sin(ang) * b.r * 0.68) / K), ang + PI / 2, 0.9 * CS, 30.0)
					ka.set_flash(kd.hurt > 0 or b.flash > 0)
			elif b.id == "polpo":
				a.play("windup" if b.windup else "idle", 1.0 if b.windup else 7.0 / 6.0)
				a.tick(dt, Vector3(b.x / K + jit, b.z / K, b.y / K), PI / 4, b.r / 52.0 * CS, 4.0)
			else:
				if b.windup: a.play("windup", 1.0, 0.08)
				elif b.moving: a.play("walk", maxf(0.3, _step_speed(a, b.walk, 8.0, dt)))
				else: a.play("idle", 5.0 / 6.0)
				a.tick(dt, Vector3(b.x / K + jit, b.z / K, b.y / K), b.face, b.r / 34.0 * CS)
			if b.flash > 0 and not a.flashing: a.kick(Vector2(b.kx, b.ky), 1.5)
			a.set_flash(b.flash > 0)
			if b.dead: a.die(room_root, Vector2(b.kx, b.ky) + Vector2(cos(b.face + PI), sin(b.face + PI)) * 200.0)
		elif a == null and SPR.has(key):
			var s := _sprite(bid, key)
			if b.id == "giostra":
				var P6 := TAU / 6
				_frame(s, key, "spin", fposmod(b.spin, P6) / P6 * 6, b.r / 70.0 * CS, false)
			elif b.id == "polpo":
				_frame(s, key, "windup" if b.windup else "idle", t * (6 if b.windup else 7), b.r / 52.0 * CS, false)
			else:
				var anim := "windup" if b.windup else ("walk" if b.moving else "idle")
				var f: float = b.walk / TAU * 8 if anim == "walk" else (t * 6 if anim == "windup" else t * 5)
				_frame(s, key, anim, f, b.r / 34.0 * CS, screen_flip(b.face))
			_place(s, b.x + (randf_range(-1.5, 1.5) if b.windup else 0.0), b.y, b.z)
			s.modulate = Color(Color(4, 4, 4) if b.flash > 0 else Color.WHITE, 0.6 if b.dead else 1.0)
	# pulizia: chi sparisce durante la stanza crolla (nemici) o va in pezzi (oggetti)
	for id in sprites.keys():
		if not seen.has(id):
			sprites[id].queue_free(); sprites.erase(id)
		else: sprites[id].visible = true
	for id in actors.keys():
		if seen_a.has(id): continue
		var a: Actor3D = actors[id]
		actors.erase(id)
		if not is_instance_valid(a) or a.dying: continue
		if a.get_meta("mortal", false): a.die(room_root, a.get_meta("kb", Vector2.ZERO))
		else: a.queue_free()
	for id in props3d.keys():
		if seen_p.has(id): continue
		var n: Node3D = props3d[id]
		props3d.erase(id)
		if is_instance_valid(n): _shatter(n, Vector2(n.position.x * K, n.position.z * K + 1))
	for id in weapons.keys():
		if not is_instance_valid(weapons[id]):
			weapons.erase(id); continue
		if seen_w.has(id):
			weapons[id].visible = true; continue
		weapons[id].queue_free(); weapons.erase(id)
	_build_trails(t)

func _sync_lights() -> void:
	var R: Dictionary = G.room
	var t: float = G.time
	var L: Array = R.lights
	while light_pool.size() < L.size():
		var ol := OmniLight3D.new()
		ol.shadow_enabled = true
		ol.shadow_blur = 1.5
		ol.shadow_bias = 0.06
		ol.omni_attenuation = 1.6
		add_child(ol)
		light_pool.append(ol)
	for i in light_pool.size():
		var ol: OmniLight3D = light_pool[i]
		if i >= L.size():
			ol.visible = false; continue
		var l: Dictionary = L[i]
		ol.visible = true
		var pr = l.get("prop")
		var pos: Vector3
		if pr != null:
			var hh := 3.55 if pr.type == "lamp" else (3.6 if pr.type == "gazebo" else 2.1)
			pos = Vector3(pr.x / K, hh, pr.y / K)
		elif l.has("dur"): pos = Vector3(l.x / K, 1.3, (l.y + 40) / K)
		else: pos = Vector3(l.x / K, 3.0 if l.get("flash", false) else 3.6, (l.y + 60) / K)
		ol.position = pos
		var fl := 1.0 + (sin(t * 13 + l.x) * 0.08 + sin(t * 29 + l.y) * 0.05 if l.get("flicker", false) else 0.0)
		ol.light_color = U.col(l.color)
		ol.omni_range = l.r / K * 1.15 * fl
		var fk := 1.0
		if l.has("dur"):
			fk = clampf(1.0 - (G.time - l.born) / maxf(0.01, l.dur), 0.0, 1.0)
			fk = fk * fk * l.get("k", 1.0) * 1.8
		ol.light_energy = (2.6 * fk if l.get("flash", false) else 2.4) * fl
		ol.light_volumetric_fog_energy = 0.3 if l.get("flash", false) else 1.0
		ol.shadow_enabled = not l.has("dur")   # i lampi brevi non fanno ombra: costano e non si vedrebbero
	while player_lights.size() < G.players.size():
		var pl := OmniLight3D.new()
		pl.omni_attenuation = 1.2
		pl.shadow_enabled = true
		add_child(pl)
		player_lights.append(pl)
	for i in player_lights.size():
		var pl: OmniLight3D = player_lights[i]
		if i >= G.players.size():
			pl.visible = false; continue
		var p = G.players[i]
		pl.visible = true
		pl.position = Vector3(p.x / K, 2.2, p.y / K + 0.4)
		pl.omni_range = (160.0 if p.down else 300.0) / K
		pl.light_energy = 1.1
		pl.light_color = Color("#ffe8d0").lerp(U.col(p.lensHex), 0.15)

func _sync_doors() -> void:
	var R: Dictionary = G.room
	var key := "%s|%s" % [R.doors.map(func(d): return "%d%s" % [d.x, d.reward]), G.roomCleared]
	if key == doors_key: return
	doors_key = key
	if door_root: door_root.queue_free()
	door_root = Node3D.new()
	room_root.add_child(door_root)
	door_root.position.z = 0.25   # davanti alla facciata 3D
	var zid: String = "villa" if R.kind == "hub" else R.zone.id
	if zid == "villa": return
	var acc: Color = U.col(R.zone.accent) if G.roomCleared else Color("#3a3a44")
	for d in R.doors:
		var x: float = d.x / K
		_box(door_root, Vector3(x, 1.7, -0.15), Vector3(3.6, 3.4, 0.12), _mat("#050308", true))
		var fm := _mat(acc)
		if G.roomCleared:
			fm.emission_enabled = true; fm.emission = acc; fm.emission_energy_multiplier = 1.6
		_box(door_root, Vector3(x - 1.9, 1.75, -0.08), Vector3(0.22, 3.5, 0.2), fm)
		_box(door_root, Vector3(x + 1.9, 1.75, -0.08), Vector3(0.22, 3.5, 0.2), fm)
		_box(door_root, Vector3(x, 3.5, -0.08), Vector3(4.0, 0.22, 0.2), fm)
		if G.roomCleared:
			var ol := OmniLight3D.new()
			ol.light_color = Color("#ffd890"); ol.omni_range = 5.0; ol.light_energy = 1.4
			ol.position = Vector3(x, 1.6, 0.6)
			door_root.add_child(ol)
		else:
			var plank := _mat("#6a4a2a")
			for k in 4: _box(door_root, Vector3(x, 0.8 + k * 0.6, -0.02), Vector3(4.0, 0.36, 0.1), plank).rotation.z = 0.15 if k % 2 else -0.15

func play_efk(effect, x: float, y: float, o: Dictionary) -> void:
	if not ClassDB.class_exists("EffekseerEmitter3D"): return
	var em = ClassDB.instantiate("EffekseerEmitter3D")
	em.set("effect", effect)
	em.position = Vector3(x / K, o.get("oy", 0.0) / K, y / K)
	var sc: float = o.get("scale", 1.0)
	em.scale = Vector3.ONE * sc
	add_child(em)
	if em.has_method("play"): em.play()
	get_tree().create_timer(4.0).timeout.connect(em.queue_free)

# ============================================================
#  DISEGNO: PAVIMENTO (tela in pixel di gioco stesa a terra)
# ============================================================
func _shadow(pen: Pen, x: float, y: float, r: float, a := 0.45) -> void:
	pen.ell(x, y, r * 1.1, r * 0.8, Color(0, 0, 0, a))

func _draw_ground() -> void:
	var pen := gpen
	pen.base = Transform2D.IDENTITY
	if G.room == null: return
	var R: Dictionary = G.room
	var t: float = G.time
	for d in room_decals: _ground_sprite(pen, d.key, d.x, d.y, d.s, 0.85)
	for d in G.decals:
		if d.get("scorch", false):
			pen.glow(d.x, d.y, d.r * 1.3, Color(0.05, 0.03, 0.02, 0.8))
		elif d.has("debris"):
			for i in 7:
				var a: float = d.a + i * 2.4
				var rr: float = d.r * (0.3 + (i * 37 % 10) / 14.0)
				pen.rect(d.x + cos(a) * rr - 3, d.y + sin(a) * rr - 2, 6 + (i % 3) * 2, 4, U.col(d.debris, 0.55))
		else: pen.ell(d.x, d.y, d.r, d.r * 0.7, Color(0.35, 0.59, 0.16, 0.35), d.a)
	if G.hatch != null:
		var h = G.hatch
		pen.glow(h.x, h.y, 90, Color(0.63, 1, 0.31, 0.25 + sin(t * 3) * 0.1))
		pen.ell(h.x, h.y, 38, 30, "#3a3a40"); pen.ell(h.x, h.y, 31, 24, "#55555c")
		for i in range(-24, 25, 12):
			pen.line(h.x + i, h.y - 22, h.x + i, h.y + 22, "#2a2a30", 3); pen.line(h.x - 28, h.y + i * 0.8, h.x + 28, h.y + i * 0.8, "#2a2a30", 3)
		if randf() < 0.25: FX.add({x = h.x + randf_range(-20, 20), y = h.y, z = 5, vx = randf_range(-10, 10), vy = randf_range(-50, -25), life = randf_range(1, 1.6), size = randf_range(10, 16), type = "smoke", color = "#9fdc5a", add = false})
	for f in G.superFx:
		if f.get("ground", false): f.draw.call(pen, f)
	for h in G.hazards: _draw_hazard(pen, h, t)
	# ombre
	for o in R.props:
		if o.isFloor: continue
		var c: Vector2 = G._center(o)
		var rr: float = (minf(o.w, o.h) * 0.55) if o.shape == "rect" else o.r * 1.1
		if o.type in ["lamp", "umbrella", "fontanella", "cuccagna"]: rr = 14
		if not Models.has(G.prop_key(o)): pen.ell(c.x, c.y + 4, maxf(rr, 10) * (1.3 if o.shape == "rect" else 1.0), maxf(rr, 10) * 0.8, Color(0, 0, 0, 0.35))
		if o.has("fuse"):
			var k: float = 1 - o.fuse / o.fuseMax
			var rad: float = G.barrel_rad(o)
			var blink := sin(t * (8 + k * 30)) > 0
			pen.dashed_ell(o.x, o.y, rad, rad, Color(1, 0.24, 0.16, 0.35 + 0.35 * k), 3, 16, 12, -t * 90)
			pen.ell(o.x, o.y, rad * k, rad * k, Color(1, 0.16, 0.08, 0.05 + 0.12 * k * (1.0 if blink else 0.5)))
	for pk in G.pickups: _shadow(pen, pk.x, pk.y, 8 if pk.type == "coin" else (8 if pk.type == "cura" else 24), 0.35)
	for e in G.enemies:
		if e.state == "spawn":
			var k: float = 1 - e.st / 0.7
			pen.glow(e.x, e.y, 50 * k + 10, Color(0.59, 1, 0.35, 0.5))
		_shadow(pen, e.x, e.y, e.r * (0.7 if e.flying else 1.0), 0.3 if e.flying else 0.45)
		if e.spinning:
			for i in 3: pen.arc(e.x, e.y - 8, 82, t * 18 + i * 2.1, t * 18 + i * 2.1 + 1.2, Color(0.67, 1, 0.35, 0.55), 7)
	var b = G.boss
	if b != null and b.id != "polpo": _shadow(pen, b.x, b.y, b.r * (1.2 if b.z > 0 else 1.1), 0.5)
	for l in G.lobs:
		var k: float = l.t / l.T
		_shadow(pen, lerpf(l.x0, l.x1, k), lerpf(l.y0, l.y1, k), 10, 0.3)
	if G.mode == "hub":
		for it in G.interact:
			var near: bool = G.players.any(func(p): return U.hyp(p.x - it.x, p.y - it.y) < it.r)
			var npc: bool = it.get("npc", false)
			pen.dashed_ell(it.x, it.y + (4 if npc else 20), 34 if npc else 70, 26 if npc else 54, Color(1, 0.91, 0.63, 0.8 if near else 0.3), 3, 10, 8, -t * 30)
		pen.rrect(1150, 870, 330, 100, 6, "#2a3a2a")
		var S: Dictionary = G.SAVE
		pen.text("Spedizioni: %d" % S.runs, 1170, 895, 18, "#e8e8d8", -1, null, 0, true)
		pen.text("Antidoti recuperati: %d" % S.wins, 1170, 920, 18, "#e8e8d8", -1, null, 0, true)
		var zn: String = "Tutte!" if S.best >= D.ZONES.size() else D.ZONES[mini(S.best, D.ZONES.size() - 1)].name
		pen.text("Zona più lontana: " + zn, 1170, 945, 18, "#e8e8d8", -1, null, 0, true)
	for p in G.players:
		if p.ghost: continue
		_shadow(pen, p.x, p.y, p.r * 1.1)
		pen.ell_stroke(p.x, p.y + 2, 24, 18, U.col(p.lensHex, 0.6), 3)
		if p.chg != null and not p.down: _draw_charge_ground(pen, p, t)

func _ground_sprite(pen: Pen, key: String, x: float, y: float, s: float, a := 1.0) -> void:
	var m = SPR.meta(key)
	if m == null: return
	var sc: float = (K / m.ppm) * s
	pen.ci.draw_set_transform(Vector2(x, y), 0, Vector2(sc, sc))
	pen.ci.draw_texture_rect_region(SPR.tex(key), Rect2(-m.fx, -m.fy, m.fw, m.fh), Rect2(0, 0, m.fw, m.fh), Color(1, 1, 1, a))
	pen.reset()

func _draw_charge_ground(pen: Pen, p, t: float) -> void:
	var k: float = p.charge_k()
	var full: bool = p.chg.get("full", false)
	if k <= 0 and not full: return
	var col: Color = U.col(p.charge_color())
	var R := lerpf(95, 46, k) + (sin(t * 18) * 4 if full else 0.0)
	pen.glow(p.x, p.y, R * 1.2, Color(col, 0.35 * k + (0.2 if full else 0.0)))
	pen.ring(p.x, p.y, R, Color(col, 0.4 + 0.5 * k), 3)
	pen.dashed_ell(p.x, p.y, R * 0.78, R * 0.78, Color(col, 0.4 + 0.5 * k), 6, 14, 12, -t * 120)
	for i in 6:
		var a := t * (1.5 + k * 4) + i * TAU / 6
		pen.circ(p.x + cos(a) * R, p.y + sin(a) * R, 6, Color(1, 1, 1, 0.5 + 0.5 * k))

func _draw_hazard(pen: Pen, h, t: float) -> void:
	if h.team == "player":
		if h.active:
			var a: float = clampf(1 - (h.t - h.delay) / (h.dur + 0.25), 0.0, 1.0)
			var pc: Color = U.col(h.color)
			if h.type == "line":
				# fascio: alone colorato e anima bianca che si stringono
				var dir := Vector2(cos(h.ang), sin(h.ang))
				var nrm := Vector2(-dir.y, dir.x)
				var o := Vector2(h.x, h.y)
				for k in [[1.0, 0.35], [0.45, 0.6], [0.15, 0.95]]:
					var hw: float = h.w / 2 * k[0] * (0.4 + 0.6 * a)
					var col := pc if k[0] > 0.2 else Color(1, 1, 1)
					pen.poly(PackedVector2Array([o + nrm * hw, o + dir * h.len + nrm * hw, o + dir * h.len - nrm * hw, o - nrm * hw]), Color(col, k[1] * a))
			elif h.kind == "gas" or h.kind == "puddle":
				var fa := minf(1.0, (h.delay + h.dur - h.t + 0.25) * 2)
				pen.circ(h.x, h.y, h.r, Color(pc, 0.3 * fa))
				pen.ring(h.x, h.y, h.r, Color(pc, 0.7 * fa), 3)
				for i in 5: pen.circ(h.x + sin(t * 1.7 + i * 1.3 + h.x) * h.r * 0.55, h.y + cos(t * 2.3 + i * 2.1) * h.r * 0.45, h.r * 0.22, Color(pc, 0.18 * fa))
			elif h.type == "ring":
				pen.ring(h.x, h.y, h.r, Color(pc, 0.7 * a), h.w * 0.35)
			else:
				pen.circ(h.x, h.y, h.r, Color(pc, 0.35 * a))
		return
	var prog := minf(1, h.t / maxf(0.01, h.delay))
	var col: Color = U.col(h.color)
	if h.type == "circle":
		if not h.active:
			pen.circ(h.x, h.y, h.r, Color(col, 0.08 if h.tele else 0.14))
			pen.ring(h.x, h.y, h.r, Color(col, 0.8), 3)
			pen.circ(h.x, h.y, h.r * prog, Color(col, 0.3))
			if h.kind == "stamp":
				pen.alpha = prog * 0.8
				pen.text("APPROVATO", h.x, h.y, h.r * 0.4, col, 0, null, 0, true)
				pen.alpha = 1
		elif h.kind == "puddle" or h.kind == "gas":
			var a := minf(1, (h.delay + h.dur - h.t + 0.25) * 2)
			pen.circ(h.x, h.y, h.r, Color(col, 0.47 * a))
			pen.ring(h.x, h.y, h.r, Color(col, 0.8 * a), 3)
			for i in 3: pen.circ(h.x + sin(t * 2 + i * 2 + h.x) * h.r * 0.5, h.y + cos(t * 3 + i) * h.r * 0.4, 3 + fmod(t * 4 + i, 3), Color(col, 0.8 * a))
		elif h.kind == "ink":
			var a := minf(1, (h.delay + h.dur - h.t + 0.25) * 2)
			pen.circ(h.x, h.y, h.r, Color(0.1, 0.06, 0.16, a))
			pen.ring(h.x, h.y, h.r, Color(0.42, 0.23, 0.6, a), 3)
		elif h.kind == "trap" and h.t < h.delay + 0.6:
			var pts := PackedVector2Array()
			for i in 11:
				var a := i / 10.0 * TAU
				pts.append(Vector2(h.x + cos(a) * 28, h.y + sin(a) * 24 - (i % 2) * 8))
			pen.polyline(pts, "#aaa", 4)
	elif h.type == "line":
		var c := cos(h.ang); var s := sin(h.ang)
		var L: float = h.len
		var w2: float = h.w / 2
		var q := func(u: float, v: float) -> Vector2: return Vector2(h.x + c * u - s * v, h.y + s * u + c * v)
		var rectp := func(u0: float, u1: float, v0: float, v1: float) -> PackedVector2Array: return PackedVector2Array([q.call(u0, v0), q.call(u1, v0), q.call(u1, v1), q.call(u0, v1)])
		if not h.active:
			pen.poly(rectp.call(0, L, -w2, w2), Color(col, 0.1 if h.tele else 0.14))
			var outline: PackedVector2Array = rectp.call(0, L, -w2, w2)
			outline.append(outline[0])
			pen.polyline(outline, Color(col, 0.5 if h.tele else 0.8), 2)
			pen.poly(rectp.call(0, L * prog, -w2, w2), Color(col, 0.2 if h.tele else 0.35))
			if h.tele:
				var dd := 40.0
				while dd < L:
					pen.poly(PackedVector2Array([q.call(dd, -10), q.call(dd + 16, 0), q.call(dd, 10)]), Color(col, 0.6)); dd += 70
		elif not h.tele and h.t < h.delay + h.dur + 0.25:
			var a: float = 1.0 if h.t < h.delay + h.dur else 1 - (h.t - h.delay - h.dur) / 0.25
			if h.kind == "tentacle":
				var pts := PackedVector2Array()
				for i in 13:
					var u := i / 12.0
					pts.append(q.call(L * u, sin(t * 8) * 20 * 4 * u * (1 - u)))
				pen.polyline(pts, Color(0.08, 0.04, 0.09, a), h.w * 0.8)
				pen.polyline(pts, Color(0.88, 0.31, 0.23, a), h.w * 0.6)
			else:
				pen.poly(rectp.call(0, L, -w2, w2), Color(col, 0.55 * a))
				pen.poly(rectp.call(0, L, -h.w * 0.12, h.w * 0.12), Color(1, 1, 1, 0.8 * a))
	elif h.type == "ring" and h.active:
		var a: float = 1 - h.r / h.maxR
		pen.ring(h.x, h.y, h.r, Color(col, 0.9 * a), h.w)
		pen.ring(h.x, h.y, h.r, Color(1, 1, 1, 0.6 * a), 4)
	elif h.type == "ring":
		pen.ring(h.x, h.y, 60, Color(col, 0.6 * prog), 4)

# ============================================================
#  DISEGNO SOPRA LA SCENA (proiettato con la camera)
# ============================================================
func _draw_over_norm() -> void:
	if G.room == null: return
	var pen := pen_n
	pen.reset()
	FX.draw(pen, false)
	for l in G.lobs: _draw_lob(pen, l)
	for p in G.projs:
		if p.kind in ["mixer", "cartp", "wheelp", "axe", "curd", "tortello", "brick", "can", "bottle", "paper", "letter", "fish", "stone", "tomato", "coupon", "stamp", "word", "candy", "cotechino", "bolt", "nail"]: _draw_proj(pen, p, false)
	for p in G.players:
		if not p.down and not actors.has(p.get_instance_id()): _draw_weapon(pen, p)
	for f in G.superFx:
		if not f.get("ground", false) and not f.get("add", false):
			pen.base = base_xf; pen.reset(); f.draw.call(pen, f)
	pen.base = base_xf; pen.reset()

func _draw_over_add() -> void:
	if G.room == null: return
	var pen := pen_a
	var t: float = G.time
	var R: Dictionary = G.room
	pen.reset()
	# nebbia tossica
	if R.zone != null:
		for f in R.fog: pen.glow(f.x, f.y, f.r, U.col(R.zone.fog, f.a))
	FX.draw(pen, true)
	for p in G.players:
		if not has_actor(p): _draw_slash(pen, p)
	pen.base = base_xf; pen.reset()
	for f in G.superFx:
		if not f.get("ground", false) and f.get("add", false):
			pen.base = base_xf; pen.reset(); f.draw.call(pen, f)
	pen.base = base_xf; pen.reset()
	for p in G.players:
		if p.sup != null:
			var d: Dictionary = Supers.get_def(p.sup.id)
			if d.has("draw"): d.draw.call(pen, p, p.sup)
	for p in G.projs: _draw_proj(pen, p, true)
	# lampi e bagliori
	pen.base = Transform2D.IDENTITY; pen.reset()
	for b in G.bolts:
		var pts := PackedVector2Array([proj(b.x0, b.y0 + 25, 25)])
		for i in range(1, 6): pts.append(proj(lerpf(b.x0, b.x1, i / 6.0) + randf_range(-12, 12), lerpf(b.y0, b.y1, i / 6.0) + 25 + randf_range(-12, 12), 25))
		pts.append(proj(b.x1, b.y1 + 25, 25))
		pen.polyline(pts, Color(0.63, 0.86, 1, b.t / 0.15), 3)
	for p in G.players:
		if p.down: continue
		if (p.sup != null or p.superE >= 1) and G.mode == "run":
			var k := 0.5 if p.sup != null else 0.18 + sin(t * 6) * 0.08
			var sp := proj(p.x, p.y, 26)
			pen.glow(sp.x, sp.y, 64 * pxs, U.col(p.melee.glow, k))
		if p.orbitN:
			for i in p.orbitN:
				var o: Vector2 = p.orb_pos(i)
				var sp := proj(o.x, o.y + 20, 20)
				pen.glow(sp.x, sp.y, 16 * pxs, Color(1, 0.94, 0.47, 0.9)); pen.circ(sp.x, sp.y, 4 * pxs, "#fff6b0")
		if not actors.has(p.get_instance_id()):
			var lp := proj(p.x + (-6 if screen_flip(p.aim) else 6), p.y, 57 * p.r / 16.0)
			pen.glow(lp.x, lp.y, 10 * pxs, U.col(p.lensHex, 0.3))
		if p.chg != null:
			var k2: float = p.charge_k()
			var full: bool = p.chg.get("full", false)
			var pulse := 0.3 + sin(t * 22) * 0.14 if full else 0.25 * k2
			var cp := proj(p.x, p.y, 30)
			pen.glow(cp.x, cp.y, 70 * pxs, U.col(p.charge_color(), pulse))
	for e in G.enemies:
		if e.look != null and e.look.get("kind", "") == "zombie" and e.state != "spawn" and not actors.has(e.get_instance_id()):
			var s: float = (e.r / 18.0) * (1.05 if e.look.get("big", false) else 1.0)
			var dir := -1.0 if screen_flip(e.face) else 1.0
			var ep := proj(e.x, e.y, 49 * s * G.CHAR_SCALE)
			pen.glow(ep.x + 9 * s * dir * pxs, ep.y, 9 * s * pxs, Color(1, 0.16, 0.16, 0.9) if e.windup else Color(1, 0.86, 0.24, 0.7))
	for pk in G.pickups:
		if pk.type == "coin": continue
		var sp := proj(pk.x, pk.y, 40 if pk.type != "cura" else 14)
		pen.glow(sp.x, sp.y, (80 if pk.type != "cura" else 24) * pxs, Color(0.4, 1, 0.6, 0.6) if pk.type == "antidoto" else (Color(1, 0.35, 0.43, 0.45) if pk.type == "cura" else Color(1, 0.86, 0.55, 0.45)))
	for o in R.props:
		if o.type == "lamp":
			var sp := proj(o.x, o.y, 106)
			pen.glow(sp.x, sp.y, 40 * pxs, Color(1, 0.82, 0.55, 0.7))
		elif o.type == "torch":
			if randf() < 0.5: FX.add({x = o.x + randf_range(-5, 5), y = o.y, z = 62, vx = randf_range(-10, 10), vy = randf_range(-90, -50), life = randf_range(0.3, 0.6), size = randf_range(3, 6), color = U.pick(["#ffb02a", "#ff6a1a", "#ffe08a"]), drag = 1.0})
		elif o.type == "fountain":
			# spruzzi in cima allo zampillo e dove il velo tocca la vasca
			if randf() < 0.35: FX.add({x = o.x + randf_range(-3, 3), y = o.y, z = 80, vx = randf_range(-30, 30), vy = randf_range(-60, -20), grav = 300.0, life = 0.5, size = 2.0, color = "rgba(190,235,255,0.8)", add = false, drag = 0.5})
			if randf() < 0.5:
				var aa := randf() * TAU
				FX.add({x = o.x + cos(aa) * 44, y = o.y + sin(aa) * 44, z = 20, vx = cos(aa) * randf_range(5, 20), vy = randf_range(-50, -20), grav = 260.0, life = 0.35, size = 2.0, color = "rgba(220,245,255,0.75)", add = false, drag = 0.5})
		if o.has("fuse"):
			var k: float = 1 - o.fuse / o.fuseMax
			var blink := sin(t * (8 + k * 30)) > 0
			var sp := proj(o.x, o.y, 46)
			pen.glow(sp.x, sp.y, (22 + k * 20) * pxs, Color(1, 0.31 if blink else 0.63, 0.16, 0.5 + 0.4 * k))
	if G.mode == "hub" or (R.kind != "hub" and G.roomCleared):
		for d in R.doors:
			var sp := proj(d.x, 0, 70)
			pen.glow(sp.x, sp.y, 110 * pxs, Color(1, 0.78, 0.47, 0.35 + sin(t * 3) * 0.08))

func _draw_weapon(pen: Pen, p) -> void:
	var a: float = p.weaponAng
	var mk: String = "w_" + p.melee.id
	var sa := base_xf.basis_xform(Vector2(cos(a), sin(a))).angle()
	var hp := proj(p.x + cos(a) * 10, p.y + sin(a) * 6, 26)
	var now := Time.get_ticks_msec() / 1000.0
	if SPR.has(mk):
		var m = SPR.meta(mk)
		var f := now * 24 if p.melee.id == "motosega" else (now * (30 if p.swing != null else 6) if p.melee.id == "spino" else 0.0)
		var an = m.anims.get("idle", m.anims.values()[0])
		var i := posmod(int(f), int(an[1]))
		var s: float = (K / m.ppm) * pxs
		var ext := 6.0 if p.swing != null else 0.0
		pen.ci.draw_set_transform_matrix(Transform2D(sa, hp) * Transform2D(0, Vector2(s, -s if cos(sa) < 0 else s), 0, Vector2(ext * pxs / s, 0)))
		pen.ci.draw_texture_rect_region(SPR.tex(mk), Rect2(-m.fx, -m.fy, m.fw, m.fh), Rect2(i * m.fw, an[0] * m.fh, m.fw, m.fh))
	var rk: String = "w_" + p.ranged.id
	if SPR.has(rk):
		var m2 = SPR.meta(rk)
		var ra := base_xf.basis_xform(Vector2(cos(p.aim), sin(p.aim))).angle()
		var rp := proj(p.x - cos(a) * 4, p.y, 22)
		var s2: float = (K / m2.ppm) * pxs
		pen.ci.draw_set_transform_matrix(Transform2D(ra, rp) * Transform2D(0, Vector2(s2, -s2 if cos(ra) < 0 else s2), 0, Vector2(-p.recoil * 6, 0)))
		pen.ci.draw_texture_rect_region(SPR.tex(rk), Rect2(-m2.fx, -m2.fy, m2.fw, m2.fh), Rect2(0, 0, m2.fw, m2.fh))
	pen.reset()

func _draw_slash(pen: Pen, p) -> void:
	if p.slash.is_empty(): return
	var m: Dictionary = p.melee
	pen.base = xf_at(18); pen.reset()
	var S: Array = p.slash
	var cx: float = p.x
	var cy: float = p.y
	var col: Color = U.col(m.color)
	var glow: Color = U.col(m.glow)
	if S[0].get("type", "") == "thrust":
		for s in S:
			var a: float = s.life / s.max
			var w: float = (26.0 if s.get("fin", false) else 16.0) * a
			var dir := Vector2(cos(s.a), sin(s.a))
			var nrm := Vector2(-dir.y, dir.x)
			var c := Vector2(cx, cy)
			pen.poly(PackedVector2Array([c + nrm * w * 0.3, c + dir * (s.r + 20), c - nrm * w * 0.3]), Color(col, 0.5 * a))
			pen.poly(PackedVector2Array([c, c + Vector2(cos(s.a + 0.12), sin(s.a + 0.12)) * s.r, c + dir * (s.r + 30), c + Vector2(cos(s.a - 0.12), sin(s.a - 0.12)) * s.r]), Color(glow, 0.25 * a))
	else:
		for i in range(1, S.size()):
			var s0 = S[i - 1]
			var s1 = S[i]
			var a: float = s1.life / s1.max
			var rIn: float = s1.r * 0.3
			var rOut: float = s1.r * (1.08 if s1.get("fin", false) else 1.0)
			for k in 3:
				var a0 := lerpf(s0.a, s1.a, k / 3.0)
				var a1 := lerpf(s0.a, s1.a, (k + 1) / 3.0)
				var mid := (rIn + rOut) / 2
				pen.poly(PackedVector2Array([Vector2(cx + cos(a0) * mid, cy + sin(a0) * mid), Vector2(cx + cos(a0) * rOut, cy + sin(a0) * rOut), Vector2(cx + cos(a1) * rOut, cy + sin(a1) * rOut), Vector2(cx + cos(a1) * mid, cy + sin(a1) * mid)]), Color(col, 0.6 * a))
				var r2 := rOut * 0.9
				pen.poly(PackedVector2Array([Vector2(cx + cos(a0) * r2, cy + sin(a0) * r2), Vector2(cx + cos(a0) * rOut, cy + sin(a0) * rOut), Vector2(cx + cos(a1) * rOut, cy + sin(a1) * rOut), Vector2(cx + cos(a1) * r2, cy + sin(a1) * r2)]), Color(1, 1, 1, a) if s1.get("ch", false) else Color(glow, a))
		var s = S[S.size() - 1]
		pen.line(cx + cos(s.a) * s.r * 0.4, cy + sin(s.a) * s.r * 0.4, cx + cos(s.a) * s.r, cy + sin(s.a) * s.r, Color(1, 1, 1, 0.8 * s.life / s.max), 3)
	pen.base = base_xf; pen.reset()
	if p.swing != null and randf() < 0.7:
		var s = S[S.size() - 1]
		FX.add({x = cx + cos(s.a) * s.r, y = cy + sin(s.a) * s.r, vx = randf_range(-60, 60), vy = randf_range(-90, -20), life = 0.3, size = 3.0, color = m.glow, type = "dot"})

const PROJ_COL := {stone = "#bbb0a0", nail = "#e0e8f0", pellet = "#ffcf8a", curd = "#fff8e0", tortello = "#f0d890", spore = "#9fff6a", cotechino = "#d06a7a", bolt = "#d0d8e0", acidp = "#3ad87a",
	letter = "#fff4d0", brick = "#c0583a", sting = "#ff5a5a", hook = "#ddddee", can = "#e83a3a", bottle = "#3ac06a", tomato = "#e8302a", stamp = "#e8302a", coupon = "#ffe14a",
	word = "#fff4d0", drop = "#7ae8ff", axe = "#ccccdd", wheelp = "#f0d080", mixer = "#d8d8c8", cartp = "#8a9ab0", fish = "#9ab8c8"}

func _draw_proj(pen: Pen, p, additive: bool) -> void:
	var c: Color = U.col(p.color) if p.color is String and p.color.begins_with("#") else Color.WHITE
	var pz: float = p.z * FX.ZK
	var sp := proj(p.x, p.y, pz)
	var r: float = p.r * pxs
	pen.base = Transform2D.IDENTITY; pen.reset()
	if additive:
		if p.trail.size() > 1 and not (p.kind in ["mixer", "cartp"]):
			for i in range(1, p.trail.size()):
				var a: float = float(i) / p.trail.size()
				var q0: Vector2 = p.trail[i - 1]
				var q1: Vector2 = p.trail[i]
				pen.line(proj(q0.x, q0.y, pz).x, proj(q0.x, q0.y, pz).y, proj(q1.x, q1.y, pz).x, proj(q1.x, q1.y, pz).y, Color(c, a * 0.55), maxf(1, r * (1.3 if p.charged else 1.6) * a))
		if p.team == "enemy" and not (p.kind in ["mixer", "cartp", "axe", "wheelp"]): pen.glow(sp.x, sp.y, r * 2.6, Color(1, 0.24, 0.35, 0.55))
		match p.kind:
			"charged":
				var pr := r * (1 + sin(p.t * 40) * 0.12)
				pen.glow(sp.x, sp.y, pr * 3.4, Color(c, 0.55)); pen.glow(sp.x, sp.y, pr * 1.8, Color(1, 1, 1, 0.8)); pen.circ(sp.x, sp.y, pr * 0.8, Color.WHITE)
			"note":
				var ny := sin(p.t * 14) * 3 * pxs
				pen.glow(sp.x, sp.y + ny, 18 * pxs, Color(c, 0.6)); pen.circ(sp.x - 3 * pxs, sp.y + ny + 4 * pxs, 5 * pxs, c); pen.line(sp.x + 2 * pxs, sp.y + ny + 3 * pxs, sp.x + 2 * pxs, sp.y + ny - 12 * pxs, c, 2)
			"spore", "acidp": pen.glow(sp.x, sp.y, r * 2, Color(PROJ_COL[p.kind], 0.7)); pen.circ(sp.x, sp.y, r * 0.8, PROJ_COL[p.kind])
			"bullet", "pellet", "drop": pen.circ(sp.x, sp.y, r, c if p.kind == "bullet" else U.col(PROJ_COL[p.kind])); pen.circ(sp.x, sp.y, r * 0.5, Color.WHITE)
			_:
				if not PROJ_COL.has(p.kind): pen.circ(sp.x, sp.y, r, c)
	else:
		var col: Color = U.col(PROJ_COL.get(p.kind, "#ffffff"))
		var ang := base_xf.basis_xform(Vector2(p.vx, p.vy)).angle()
		match p.kind:
			"wheelp", "mixer":
				var rr := (maxf(32.0, p.r * 1.25) if p.kind == "wheelp" else 38.0) * pxs
				var c2 := proj(p.x, p.y, maxf(30.0, p.r * 1.2) if p.kind == "wheelp" else p.z + 30)
				pen.circ(c2.x, c2.y, rr, col); pen.circ(c2.x, c2.y, rr * 0.75, col.lightened(0.25))
				pen.line(c2.x - cos(p.t * 12) * rr, c2.y - sin(p.t * 12) * rr, c2.x + cos(p.t * 12) * rr, c2.y + sin(p.t * 12) * rr, col.darkened(0.4), 3)
			"cartp":
				if SPR.has("carrello"): pen.spr("carrello", "move", G.time * 22, p.x, p.y, 26.0 / 26.0, screen_flip(atan2(p.vy, p.vx)))
				else: pen.circ(sp.x, sp.y, 26 * pxs, col)
			"fish":
				pen.ci.draw_set_transform(sp, ang + sin(p.t * 22) * 0.25, Vector2(pxs, pxs))
				pen.ci.draw_colored_polygon(PackedVector2Array([Vector2(-p.r * 1.8, 0), Vector2(-p.r * 2.6, -p.r * 0.8), Vector2(-p.r * 2.6, p.r * 0.8)]), c)
				pen.ci.draw_set_transform(sp, ang + sin(p.t * 22) * 0.25, Vector2(pxs * 1.6, pxs * 0.9))
				pen.ci.draw_circle(Vector2.ZERO, p.r, c)
				pen.ci.draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
			"axe":
				pen.ci.draw_set_transform(sp, p.t * 18, Vector2(pxs, pxs))
				pen.ci.draw_line(Vector2(-14, 0), Vector2(14, 0), Color("#6a4a2a"), 4)
				pen.ci.draw_colored_polygon(PackedVector2Array([Vector2(8, -4), Vector2(18, -14), Vector2(22, 0), Vector2(18, 14), Vector2(8, 4)]), col)
				pen.ci.draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
			"nail", "bolt", "sting":
				pen.ci.draw_set_transform(sp, ang, Vector2(pxs, pxs))
				pen.ci.draw_line(Vector2(-12, 0), Vector2(10, 0), col, 3)
				pen.ci.draw_colored_polygon(PackedVector2Array([Vector2(16, 0), Vector2(8, -4), Vector2(8, 4)]), col)
				pen.ci.draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
			"word":
				var wd: String = ["BAH", "MAH", "NO", "BOH", "EH"][int(p.r + p.dmg) % 5]
				pen.text(wd, sp.x, sp.y, 16 * pxs, "#fff4d0", 0, "#2a1018", 4, true)
			"coupon", "stamp", "letter", "paper", "brick", "can", "bottle":
				pen.ci.draw_set_transform(sp, p.t * 7, Vector2(pxs, pxs))
				pen.ci.draw_rect(Rect2(-10, -7, 20, 14), col)
				pen.ci.draw_rect(Rect2(-10, -7, 20, 14), col.darkened(0.5), false, 1.5)
				pen.ci.draw_set_transform(Vector2.ZERO, 0, Vector2.ONE)
			_:
				pen.circ(sp.x, sp.y, r, col); pen.circ(sp.x - r * 0.3, sp.y - r * 0.3, r * 0.3, col.lightened(0.4))
	pen.base = base_xf; pen.reset()

func _draw_lob(pen: Pen, l: Dictionary) -> void:
	var k: float = l.t / l.T
	var x := lerpf(l.x0, l.x1, k)
	var y := lerpf(l.y0, l.y1, k)
	var sp := proj(x, y, (1.0 - k) * l.get("h0", 30.0) * FX.ZK + sin(k * PI) * 200 + 6)
	var col := "#1a1028"
	match l.kind:
		"brick": col = "#c0583a"
		"mud": col = "#6a4a2a"
		"curd": col = "#fff8e0"
		"carp": col = "#e8a040"
		"tortello": col = "#f0d890"
		"cotechino": col = "#d06a7a"
		"acid": col = "#3ad87a"
	pen.base = Transform2D.IDENTITY; pen.reset()
	pen.ell(sp.x, sp.y, 13 * pxs, 10 * pxs, col, l.t * 8)
	pen.base = base_xf; pen.reset()

func _label(pen: Pen, txt: String, sp: Vector2, size: float, fg, bg = "rgba(10,6,16,0.85)", border = null) -> void:
	var w := pen.text_w(txt, size) + 20
	pen.rect(sp.x - w / 2, sp.y - size * 0.8, w, size * 1.6, bg)
	if border != null: pen.rect_stroke(sp.x - w / 2, sp.y - size * 0.8, w, size * 1.6, border, 1.5)
	pen.text(txt, sp.x, sp.y, size, fg)

func _draw_over_top() -> void:
	if G.room == null: return
	var pen := pen_t
	pen.base = Transform2D.IDENTITY; pen.reset()
	var t: float = G.time
	var R: Dictionary = G.room
	# monete e ricompense
	for pk in G.pickups:
		if pk.type == "coin":
			var tt: float = t + pk.x
			var b := absf(sin(tt * 6)) * 6
			var sp := proj(pk.x, pk.y, 8 + b)
			var sx := absf(cos(tt * 4)) * 0.7 + 0.3
			pen.ell(sp.x, sp.y, 8 * pxs * sx, 8 * pxs, "#ffcf2a")
			pen.ell(sp.x, sp.y, 5 * pxs * sx, 5 * pxs, "#e8a818")
		elif pk.type == "cura":
			var tt2: float = t + pk.x
			var sp2 := proj(pk.x, pk.y, 14 + absf(sin(tt2 * 4)) * 5)
			var s := pxs * (1 + sin(tt2 * 8) * 0.08)
			pen.circ(sp2.x - 4 * s, sp2.y - 3 * s, 6 * s, "#ff4a5e"); pen.circ(sp2.x + 4 * s, sp2.y - 3 * s, 6 * s, "#ff4a5e")
			pen.poly(PackedVector2Array([sp2 + Vector2(-9.5, -1) * s, sp2 + Vector2(9.5, -1) * s, sp2 + Vector2(0, 9) * s]), "#ff4a5e")
		else:
			var sp3 := proj(pk.x, pk.y, 40 + sin(t * 3) * 8)
			reward_icon(pen, pk.type, sp3.x, sp3.y, 1.3 * pxs, t)
	# porte: icona della ricompensa
	if R.kind != "hub" and G.roomCleared:
		for d in R.doors:
			var sp := proj(d.x, 0, 150 + sin(t * 3) * 5)
			reward_icon(pen, d.reward, sp.x, sp.y, 1.3 * pxs, t)
	elif R.kind == "hub":
		for d in R.doors:
			var sp := proj(d.x, 0, 85)
			reward_icon(pen, d.reward, sp.x, sp.y, 0.9 * pxs, t)
	# barili innescati: conto alla rovescia
	for o in R.props:
		if o.has("fuse"):
			var n := ceili(o.fuse)
			var blink := sin(t * (8 + (1 - o.fuse / o.fuseMax) * 30)) > 0
			var sp := proj(o.x, o.y, 88)
			pen.text(str(n), sp.x, sp.y, (26 + (1 - fmod(o.fuse, 1.0)) * 10) * pxs, "#ffffff" if blink else "#ff4a2a", 0, "#000", 5, true)
	# barre della salute dei nemici
	for e in G.enemies:
		if e.hp < e.maxHp and e.state != "spawn":
			var w: float = e.r * 2.4 * pxs
			var sp := proj(e.x, e.y, ((80.0 if e.flying else 68.0) * (e.r / 18.0) * G.CHAR_SCALE + 6))
			pen.rect(sp.x - w / 2 - 1, sp.y - 1, w + 2, 6, Color(0, 0, 0, 0.7))
			pen.rect(sp.x - w / 2, sp.y, w * maxf(0, e.hp / e.maxHp), 4, "#e03a3a")
			if e.burnT > 0: pen.rect(sp.x - w / 2, sp.y + 5, w, 2, "#ff9a2a")
	# giocatori: corona di carica, scudo, rianimazione, etichette, prompt
	for p in G.players:
		var head := proj(p.x, p.y, 98)
		if p.chg != null and not p.down:
			var k: float = p.charge_k()
			var full: bool = p.chg.get("full", false)
			var col: String = p.charge_color()
			pen.ring(head.x, head.y, 13, Color(0.04, 0.02, 0.06, 0.75), 5)
			pen.arc(head.x, head.y, 13, -PI / 2, -PI / 2 + TAU * (1.0 if full else k), ("#ffffff" if sin(t * 22) > 0 else col) if full else col, 4)
		if p.shieldInt and p.shieldT <= 0 and not p.down:
			var c := proj(p.x, p.y, 22 * 1.3)
			pen.alpha = 0.35 + sin(t * 4) * 0.12
			pen.ell_stroke(c.x, c.y, 26 * pxs, 34 * pxs, "#8ad8ff", 2.5)
			pen.alpha = 1
		if p.down:
			var c2 := proj(p.x, p.y, 30)
			if G.players.size() > 1: pen.text("Avvicinati per rianimare", c2.x, c2.y - 50, 14, "#9fff6a")
			if p.reviveProg > 0: pen.arc(c2.x, c2.y, 34, -PI / 2, -PI / 2 + TAU * p.reviveProg, "#7fffd8", 5)
		var it = G.near_interact(p)
		if it != null and G.menu == null:
			var key := "E" if p.dev == "kb" else ("INVIO" if p.dev == "kb2" else "B")
			_label(pen, "[%s] %s" % [key, it.label.call(p)], proj(p.x, p.y, 112), 16, "#ffe9a0", "rgba(10,6,16,0.85)", "#ffe9a0")
		if G.players.size() > 1: pen.text("G%d" % (p.idx + 1), head.x, head.y + 20, 14, p.lensHex, 0, "#000", 3)
	# targhette dei sopravvissuti
	if G.mode == "hub":
		for n in G.npcs:
			var near: bool = G.players.any(func(p): return U.hyp(p.x - n.x, p.y - n.y) < 140)
			pen.alpha = 1.0 if near else 0.6
			_label(pen, n.name, proj(n.x, n.y, 96), 15 if near else 13, n.scarf, "rgba(14,8,18,0.78)")
			pen.alpha = 1
	# fumetto del boss
	var b = G.boss
	if b != null and b.speech != null:
		var s = b.speech
		pen.alpha = minf(1, s.t * 3)
		var sp := proj(b.x, b.y, b.r * 2.2 * G.CHAR_SCALE + 70 + b.z)
		var w := pen.text_w(s.txt, 22, true) + 30
		pen.rrect(sp.x - w / 2, sp.y - 22, w, 40, 14, "#fff8e8", "#140b16", 3)
		pen.poly(PackedVector2Array([sp + Vector2(-10, 17), sp + Vector2(0, 34), sp + Vector2(8, 17)]), "#fff8e8")
		pen.text(s.txt, sp.x, sp.y - 2, 22, "#2a1018", 0, null, 0, true)
		pen.alpha = 1
	# numeri dei danni e scritte
	for tx in FX.texts:
		var a := minf(1.0, tx.life / tx.max * 2)
		var sc: float = 1.0 + maxf(0.0, (tx.life - tx.max + 0.15) * 4) if tx.crit else 1.0
		var sp := proj(tx.x, tx.y0, tx.y0 - tx.y)
		pen.alpha = a
		pen.text(tx.str, sp.x, sp.y, tx.size * sc * clampf(pxs, 0.8, 1.3), tx.color, 0, Color(0, 0, 0, 0.85), 6)
	pen.alpha = 1

# icone delle ricompense (porte, premi a terra) — anche per il HUD
func reward_icon(pen: Pen, type: String, x: float, y: float, s: float, t: float) -> void:
	var ik := "i_r_" + type
	if SPR.has(ik):
		pen.icon(ik, x, y, (66.0 if type == "cure" else 64.0) * s, t * 7)
		return
	match type:
		"boon":
			for i in 8:
				var a := t + i * TAU / 8
				pen.circ(x + cos(a) * 19 * s, y + sin(a) * 19 * s, 4 * s, "#ffd23a")
			pen.circ(x, y, 18 * s, "#ffd23a"); pen.circ(x, y, 9 * s, "#7fffd8")
		"besi":
			for i in 4: pen.ell(x + ((i % 2) * 8 - 4) * s, y + (8 - i * 7) * s, 16 * s, 6 * s, "#ffcf2a")
		"cure":
			pen.ell(x, y + 4 * s, 26 * s, 12 * s, "#e8e0c0"); pen.rrect(x - 20 * s, y - 10 * s, 40 * s, 16 * s, 8 * s, "#c8607a")
		"boss":
			pen.ell(x, y - 4 * s, 20 * s, 18 * s, "#e8e0d0"); pen.circ(x - 7 * s, y - 4 * s, 5 * s, "#000"); pen.circ(x + 7 * s, y - 4 * s, 5 * s, "#000")
			pen.circ(x - 7 * s, y - 4 * s, 2 * s, "#ff3a3a"); pen.circ(x + 7 * s, y - 4 * s, 2 * s, "#ff3a3a")
		"next":
			pen.poly(PackedVector2Array([Vector2(x, y - 24 * s), Vector2(x + 20 * s, y), Vector2(x + 8 * s, y), Vector2(x + 8 * s, y + 20 * s), Vector2(x - 8 * s, y + 20 * s), Vector2(x - 8 * s, y), Vector2(x - 20 * s, y)]), "#ffe9a0")
		"start":
			pen.text("PARTI", x, y, 18 * s, "#ffe9a0", 0, "#000", 4, true)
		"antidoto":
			pen.rrect(x - 12 * s, y - 26 * s, 24 * s, 44 * s, 8 * s, "rgba(120,255,160,0.9)"); pen.rrect(x - 8 * s, y - 34 * s, 16 * s, 10 * s, 3 * s, "#888")
