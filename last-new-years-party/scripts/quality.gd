extends Node
## Autoload. Graphics presets plus the pause menu. Nothing is drawn on screen while exploring.
## Esc: menu, F1-F4: preset, F3 is High; F10: frame-time readout.

signal changed(level: int)
const NAMES := ["Low", "Medium", "High", "Ultra"]
const FILE := "user://settings.cfg"
var level := 2
var dof := true
var volume := 0.9
var sensitivity := 1.0
var menu: CanvasLayer
var readout: Label
var title: Label

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var c := ConfigFile.new()
	if c.load(FILE) == OK:
		level = clampi(c.get_value("video", "level", 2), 0, 3); volume = c.get_value("audio", "volume", 0.9); sensitivity = c.get_value("input", "sensitivity", 1.0)
	_build_menu()
	_apply_all.call_deferred()

func _apply_all() -> void:
	apply(level)
	AudioServer.set_bus_volume_db(0, linear_to_db(maxf(volume, 0.0001)))
	var p := get_tree().get_first_node_in_group("player")
	if p: p.sensitivity = 0.0022 * sensitivity

func apply(l: int) -> void:
	level = l
	var vp := get_viewport(); var rid := vp.get_viewport_rid()
	vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR2 if l < 2 else Viewport.SCALING_3D_MODE_BILINEAR
	vp.scaling_3d_scale = [0.59, 0.77, 1.0, 1.0][l]
	vp.use_taa = l >= 2                                             # FSR2 brings its own temporal pass
	vp.mesh_lod_threshold = [4.0, 2.5, 1.5, 1.0][l]
	vp.positional_shadow_atlas_size = [1024, 2048, 4096, 4096][l]
	RenderingServer.directional_shadow_atlas_set_size([2048, 3072, 4096, 8192][l], true)
	# PCSS: light_angular_distance on the sun gives distance-dependent penumbrae; the filter sets the sample count
	RenderingServer.directional_soft_shadow_filter_set_quality([RenderingServer.SHADOW_QUALITY_SOFT_LOW, RenderingServer.SHADOW_QUALITY_SOFT_LOW, RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM, RenderingServer.SHADOW_QUALITY_SOFT_HIGH][l])
	RenderingServer.environment_set_ssao_quality([RenderingServer.ENV_SSAO_QUALITY_LOW, RenderingServer.ENV_SSAO_QUALITY_LOW, RenderingServer.ENV_SSAO_QUALITY_MEDIUM, RenderingServer.ENV_SSAO_QUALITY_HIGH][l], l < 3, 0.5, 2, 50, 300)
	RenderingServer.gi_set_use_half_resolution(l < 3)
	RenderingServer.environment_set_volumetric_fog_volume_size([48, 64, 96, 128][l], [48, 64, 96, 128][l])
	dof = l > 0
	var we := get_tree().get_first_node_in_group("environment") as WorldEnvironment
	if we:
		var e := we.environment
		e.ssao_enabled = true
		e.ssr_enabled = l >= 2
		e.ssil_enabled = l >= 3
		e.sdfgi_enabled = l >= 1
		e.sdfgi_use_occlusion = l >= 2
		e.volumetric_fog_enabled = l >= 1
		e.fog_enabled = true
	var sun := get_tree().get_first_node_in_group("sun") as DirectionalLight3D
	if sun: sun.directional_shadow_max_distance = [28.0, 40.0, 60.0, 80.0][l]
	for g in get_tree().get_nodes_in_group("scatter"):
		if g is MultiMeshInstance3D and g.multimesh:
			g.multimesh.visible_instance_count = int(g.multimesh.instance_count * [0.4, 0.65, 1.0, 1.0][l])
			if g.has_meta("range"): g.visibility_range_end = g.get_meta("range") * [0.6, 0.8, 1.0, 1.35][l]
			if g.has_meta("begin"): g.visibility_range_begin = g.get_meta("begin") * [0.6, 0.8, 1.0, 1.35][l]
	for p in get_tree().get_nodes_in_group("particles"): if p is GPUParticles3D: p.amount_ratio = [0.35, 0.6, 1.0, 1.0][l]
	changed.emit(l)
	if title: title.text = "Graphics: " + NAMES[l]

func _unhandled_input(e: InputEvent) -> void:
	if e.is_action_pressed("ui_cancel"): toggle(); get_viewport().set_input_as_handled()
	elif e is InputEventKey and e.pressed and not e.echo:
		if e.keycode >= KEY_F1 and e.keycode <= KEY_F4: apply(e.keycode - KEY_F1); _save()
		elif e.keycode == KEY_F10: readout.visible = not readout.visible

func _process(_d: float) -> void:
	if readout.visible:
		readout.text = "%d fps  %.1f ms gpu  %d draws  %.2fM prims  [%s]" % [Engine.get_frames_per_second(), RenderingServer.viewport_get_measured_render_time_gpu(get_viewport().get_viewport_rid()), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1e6, NAMES[level]]

func toggle() -> void:
	menu.visible = not menu.visible
	get_tree().paused = menu.visible
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if menu.visible else Input.MOUSE_MODE_CAPTURED
	if not menu.visible: _save()

func _save() -> void:
	var c := ConfigFile.new(); c.set_value("video", "level", level); c.set_value("audio", "volume", volume); c.set_value("input", "sensitivity", sensitivity); c.save(FILE)

func _build_menu() -> void:
	var rl := CanvasLayer.new(); add_child(rl); readout = Label.new(); readout.position = Vector2(12, 8); readout.modulate.a = 0.7; readout.visible = false; rl.add_child(readout)
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	menu = CanvasLayer.new(); menu.layer = 10; menu.visible = false; add_child(menu)
	var bg := ColorRect.new(); bg.color = Color(0.03, 0.035, 0.03, 0.72); bg.set_anchors_preset(Control.PRESET_FULL_RECT); menu.add_child(bg)
	var cc := CenterContainer.new(); cc.set_anchors_preset(Control.PRESET_FULL_RECT); menu.add_child(cc)
	var box := VBoxContainer.new(); box.custom_minimum_size.x = 440; box.add_theme_constant_override("separation", 14); cc.add_child(box)
	var h := Label.new(); h.text = "The Last New Year's Party"; h.add_theme_font_size_override("font_size", 30); box.add_child(h)
	title = Label.new(); title.text = "Graphics: " + NAMES[level]; box.add_child(title)
	var row := HBoxContainer.new(); box.add_child(row)
	for i in 4:
		var b := Button.new(); b.text = NAMES[i]; b.size_flags_horizontal = Control.SIZE_EXPAND_FILL; b.pressed.connect(apply.bind(i)); row.add_child(b)
	_slider(box, "Volume", volume, func(v): volume = v; AudioServer.set_bus_volume_db(0, linear_to_db(maxf(v, 0.0001))))
	_slider(box, "Mouse sensitivity", sensitivity / 2.0, func(v): sensitivity = maxf(v * 2.0, 0.05); var p := get_tree().get_first_node_in_group("player"); if p: p.sensitivity = 0.0022 * sensitivity)
	var k := Label.new(); k.modulate.a = 0.65; k.text = "WASD walk · Shift run · Ctrl crouch · Space jump\nF flashlight · Right mouse look closely · F1–F4 graphics · F10 timing"; box.add_child(k)
	var b1 := Button.new(); b1.text = "Return"; b1.pressed.connect(toggle); box.add_child(b1)
	var b2 := Button.new(); b2.text = "Leave"; b2.pressed.connect(func(): _save(); get_tree().quit()); box.add_child(b2)

func _slider(box: Control, t: String, v: float, f: Callable) -> void:
	var l := Label.new(); l.text = t; box.add_child(l)
	var s := HSlider.new(); s.min_value = 0.0; s.max_value = 1.0; s.step = 0.01; s.value = v; s.value_changed.connect(f); box.add_child(s)
