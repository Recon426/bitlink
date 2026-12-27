extends SceneTree
## Presets, menu, flashlight, focus zoom, sound sources and room blending. godot --headless --path . --fixed-fps 60 -s res://pipeline/system_test.gd
var bad := 0
func _initialize() -> void: _go.call_deferred()
func ok(n: String, c: bool) -> void: print("ok   " if c else "FAIL ", n); bad += 0 if c else 1
func f(n: int) -> void: for i in n: await process_frame
func key(a: String) -> void:
	var e := InputEventAction.new(); e.action = a; e.pressed = true; root.push_input(e); await f(2)
func _go() -> void:
	var w: Node = load("res://scenes/main.tscn").instantiate(); root.add_child(w); await f(5); var q: Node = root.get_node("Quality"); var p: Node = get_first_node_in_group("player"); var env: Environment = (get_first_node_in_group("environment") as WorldEnvironment).environment; var saved: int = q.level
	for l in 4: q.apply(l); await f(2); ok("preset %d" % l, q.level == l and env.sdfgi_enabled == (l >= 1))
	q.apply(saved)
	await key("flashlight"); ok("flashlight on", p.torch.visible); await key("flashlight"); ok("flashlight off", not p.torch.visible)
	q.toggle(); ok("menu pauses", paused and q.menu.visible); q.toggle(); ok("menu resumes", not paused)
	Input.action_press("focus"); await f(60); ok("focus zoom", p.cam.fov < 45.0); Input.action_release("focus"); await f(60)
	var silent := 0; var n := 0
	for a in w.find_children("*", "", true, false):
		if a is AudioStreamPlayer3D or a is AudioStreamPlayer: n += 1; silent += 1 if a.stream == null and a.name != "Steps" else 0
	ok("%d sound sources have streams" % n, silent == 0)
	for s in p.sounds: ok("footsteps " + s, p.sounds[s].streams_count > 0)
	var loops := 0; for a in ["fountain", "wind", "leaves", "crickets", "flies", "room"]: loops += 1 if load("res://audio/%s.ogg" % a).loop else 0
	ok("six loops loop", loops == 6)
	var at: Node = w.get_node("Atmosphere"); await f(120); ok("outdoors reads outdoors", at.inside < 0.1); p.position = Vector3(-4.5, 0.1, 1.5); await f(200); ok("indoors reads indoors", at.inside > 0.8)
	ok("eight skeletons", w.find_children("Skeleton_*", "", true, false).size() == 8); print("RESULT failures: ", bad); quit()
