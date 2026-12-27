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
	if opt.has("scene"): root.add_child(load(opt.scene).instantiate())
	if opt.has("model"):
		var x := 0.0
		for m in opt.model.split(","):
			var n: Node3D = load(m).instantiate(); n.position.x = x; x += float(opt.get("spread", "0")); root.add_child(n)
			if opt.has("row"):                      # fan a multi-prop file out on a shelf
				var k := 0; var per := int(opt.row)
				for c in n.get_children(): c.position = Vector3((k % per) * float(opt.get("gap", "0.4")), 0, int(k / per) * -float(opt.get("gap", "0.4"))); k += 1
	if not opt.has("scene"): _studio()
	root.add_child(cam); _run.call_deferred()

func _studio() -> void:
	var e := WorldEnvironment.new(); e.environment = Environment.new(); var v := e.environment
	v.background_mode = Environment.BG_SKY; v.sky = Sky.new(); v.sky.sky_material = ProceduralSkyMaterial.new()
	v.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; v.tonemap_mode = Environment.TONE_MAPPER_AGX; v.ssao_enabled = true
	var l := DirectionalLight3D.new(); l.rotation_degrees = Vector3(-42, 38, 0); l.shadow_enabled = true; l.light_energy = 1.6; l.light_angular_distance = 1.0
	root.add_child(e); root.add_child(l)

func _run() -> void:
	for sh in shots:
		var p: PackedStringArray = sh.split(":")
		var a := p[1].split_floats(","); var b := p[2].split_floats(",")
		cam.fov = float(p[3]) if p.size() > 3 else 70.0
		cam.far = 600.0; cam.near = 0.05
		cam.look_at_from_position(Vector3(a[0], a[1], a[2]), Vector3(b[0], b[1], b[2])); cam.make_current()
		for i in int(opt.frames): await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_jpg("%s/%s.jpg" % [opt.out, p[0]], 0.9)
		print("shot ", p[0], " ", Time.get_ticks_msec())
	quit()
