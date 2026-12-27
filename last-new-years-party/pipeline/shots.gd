extends SceneTree
## Review tool: godot --path . -s res://pipeline/shots.gd -- scene=res://x.tscn out=/dir frames=8 size=960x540 name:px,py,pz:tx,ty,tz[:fov] ...
## Without scene= it stands a neutral daylight around any model given with model=res://x.glb
var shots := []
var opt := {"frames": "6", "size": "960x540", "out": "/tmp"}
var cam := Camera3D.new()

func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.contains("="): opt[a.get_slice("=", 0)] = a.get_slice("=", 1)
		else: shots.append(a)
	var s: PackedStringArray = opt.size.split("x")
	root.size = Vector2i(int(s[0]), int(s[1]))
	root.content_scale_size = root.size
	if opt.has("scene"):
		var w: Node = load(opt.scene).instantiate(); print("shot loaded ", Time.get_ticks_msec())
		for h in opt.get("hide", "").split(",", false):         # hide=Particles,Lighting/Probe*: leave parts out of the review
			for n in w.find_children(h, "", true, false): n.free()
		root.add_child(w); print("shot ready ", Time.get_ticks_msec())
	if opt.has("model"):
		var x := 0.0
		for m in opt.model.split(","):
			var n: Node3D = load(m).instantiate(); n.position.x = x; x += float(opt.get("spread", "0")); root.add_child(n)
			if opt.has("row"):                      # fan a multi-prop file out on a shelf
				var k := 0; var per := int(opt.row)
				for c in n.get_children(): c.position = Vector3((k % per) * float(opt.get("gap", "0.4")), 0, int(k / per) * -float(opt.get("gap", "0.4"))); k += 1
	if not opt.has("scene"): _studio()
	root.add_child(cam); _run.call_deferred()

func _fast() -> void:                                       # fast=1: skip the costliest passes so a software renderer can keep up
	await process_frame
	var q: Node = root.get_node("Quality"); q.apply(2 if opt.fast == "3" else 0)
	var sun := get_first_node_in_group("sun") as DirectionalLight3D
	if sun: sun.directional_shadow_max_distance = 40.0; sun.shadow_enabled = not opt.has("noshadow")
	var e: Environment = (get_first_node_in_group("environment") as WorldEnvironment).environment
	if opt.fast == "1": e.ambient_light_energy = 0.2
	e.ssr_enabled = opt.fast == "3"; e.volumetric_fog_enabled = opt.fast == "2"; e.sdfgi_enabled = opt.fast == "2"; root.scaling_3d_scale = 1.0; root.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR; root.use_taa = false; root.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA

func _studio() -> void:
	var e := WorldEnvironment.new(); e.environment = Environment.new(); var v := e.environment
	v.background_mode = Environment.BG_SKY; v.sky = Sky.new(); v.sky.sky_material = ProceduralSkyMaterial.new()
	v.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; v.tonemap_mode = Environment.TONE_MAPPER_AGX; v.ssao_enabled = true
	var l := DirectionalLight3D.new(); l.rotation_degrees = Vector3(-42, 38, 0); l.shadow_enabled = true; l.light_energy = 1.6; l.light_angular_distance = 1.0
	root.add_child(e); root.add_child(l)

func _run() -> void:
	if opt.has("fast"): await _fast()
	RenderingServer.environment_set_sdfgi_frames_to_converge(RenderingServer.ENV_SDFGI_CONVERGE_IN_5_FRAMES)      # stills are taken after a few frames
	var t0 := Time.get_ticks_msec()
	for sh in shots:
		var p: PackedStringArray = sh.split(":")
		var a := p[1].split_floats(","); var b := p[2].split_floats(",")
		cam.fov = float(p[3]) if p.size() > 3 else 70.0
		cam.far = 600.0; cam.near = 0.05
		cam.look_at_from_position(Vector3(a[0], a[1], a[2]), Vector3(b[0], b[1], b[2])); cam.make_current()
		for i in int(opt.frames):
			await process_frame
			if opt.has("time"): print("shot frame ", i, " ", Time.get_ticks_msec() - t0)
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_jpg("%s/%s.jpg" % [opt.out, p[0]], 0.9)
		var I := func(t: int, k: int) -> int: return RenderingServer.viewport_get_render_info(root.get_viewport_rid(), t, k)
		print("shot %s %d ms | visible: %d objects %d draws %.2fM tris | shadow: %d draws %.2fM tris | vram %d MB" % [p[0], Time.get_ticks_msec(), I.call(0, 0), I.call(0, 2), I.call(0, 1) / 1e6, I.call(1, 2), I.call(1, 1) / 1e6, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED) / 1048576])
	quit()
