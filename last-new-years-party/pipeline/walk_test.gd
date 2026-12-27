extends SceneTree
## Drives the real player controller through the property with simulated key presses and reports every leg.
## godot --headless --path . -s res://pipeline/walk_test.gd [--fixed-fps 60]
const ROUTE := [["street", 1.6, -21.0], ["drive edge", 6.9, -15.0], ["path", 0.5, -13.0], ["steps", -0.85, -10.2], ["porch", -0.85, -7.6], ["front door", -0.62, -6.4], ["entrance", -0.45, -5.6], ["hall", 0.1, -3.2], ["living opening", -2.2, -2.4], ["living room", -4.9, -1.6], ["fireplace", -7.9, -1.5], ["living back", -4.9, -1.6], ["hall again", -0.8, -2.0], ["dining opening", 0.6, -3.1], ["dining west", 1.5, -2.0], ["dining north", 2.0, -0.7], ["dining kitchen opening", 4.4, -0.5], ["kitchen", 4.4, 1.6], ["kitchen south", 2.6, 0.95], ["corridor", 0.6, 0.9], ["bath door", 0.4, 1.7], ["bathroom", 0.7, 3.6], ["bath door out", 0.4, 1.5], ["corridor west", -3.1, 0.95], ["kid door", -3.15, 1.7], ["kid room", -2.6, 3.4], ["kid door inside", -3.0, 2.7], ["kid door out", -3.15, 1.5], ["corridor far", -5.8, 0.95], ["master door", -5.85, 1.7], ["master bedroom", -6.6, 2.7], ["master out", -5.85, 1.5], ["corridor east", 0.8, 0.9], ["kitchen 2", 3.2, 1.2], ["garage door", 6.4, 0.85], ["garage", 7.7, -0.6], ["garage back", 6.4, 0.85], ["kitchen 3", 4.9, 1.6], ["patio door", 4.95, 5.6], ["patio", 4.6, 8.2], ["garden", 0.8, 12.3], ["fountain", -0.6, 14.6], ["fountain north", -2.0, 18.7], ["spring", -9.6, 20.6]]
var p: CharacterBody3D
var bad := 0
func _initialize() -> void: _go.call_deferred()
func _press(a: String, on: bool) -> void: Input.action_press(a) if on else Input.action_release(a)
func _go() -> void:
	var w: Node = load("res://scenes/main.tscn").instantiate(); root.add_child(w); p = get_first_node_in_group("player"); await _f(30)
	print("spawn ", _pl(), " on floor ", p.is_on_floor())
	for q in ROUTE:
		var best := 1e9; var stuck := 0; var t := 0; var ok := false; _press("forward", true)
		while t < 900 and stuck < 200:
			var d := Vector2(q[1] - p.position.x, -q[2] - p.position.z)
			if d.length() < 0.3: ok = true; break
			p.rotation.y = atan2(-d.x, -d.y) + (0.7 * sin(t * 0.05) if stuck > 40 else 0.0); await physics_frame; t += 1
			if d.length() < best - 0.02: best = d.length(); stuck = 0
			else: stuck += 1
		_press("forward", false); bad += 0 if ok else 1; print("%s %-24s %5.1fs at %s" % ["ok  " if ok else "FAIL", q[0], t / 60.0, _pl()])
		if not ok: p.position = Vector3(q[1], p.position.y + 0.3, -q[2]); await _f(30)
		if p.position.y < -3.0: print("FELL"); break
	var h := p.position.y; _press("jump", true); await _f(2); _press("jump", false); var top := h
	for i in 60: await physics_frame; top = maxf(top, p.position.y)
	print("jump height %.2f" % (top - h)); _press("crouch", true); await _f(40); print("crouch height ", p.shape.shape.height); _press("crouch", false); await _f(40); print("stand height ", p.shape.shape.height)
	_press("sprint", true); _press("forward", true); p.rotation.y = PI; await _f(40); print("sprint speed %.2f" % Vector2(p.velocity.x, p.velocity.z).length()); print("RESULT failed legs: ", bad); quit()
func _f(n: int) -> void: for i in n: await physics_frame
func _pl() -> String: return "(%.2f, %.2f, %.2f)" % [p.position.x, -p.position.z, p.position.y]
