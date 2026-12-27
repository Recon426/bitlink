extends Node3D
## Interior/exterior audio blend, sparse one-shot sounds, and the loose shutter.
@export var rooms: Array[AABB] = []
@export var shutter: Node3D
var inside := 0.0
var t := 0.0
var next := {}
var gust := 0.0
@onready var ext := AudioServer.get_bus_index("Exterior")
@onready var inn := AudioServer.get_bus_index("Interior")
@onready var sfx := AudioServer.get_bus_index("Effects")
var last_swing := 0.0

func _ready() -> void:
	for c in get_children(): if c.has_meta("every"): next[c] = randf_range(1.0, c.get_meta("every"))

func _process(dt: float) -> void:
	t += dt
	var cam := get_viewport().get_camera_3d()
	if cam == null: return
	var p := cam.global_position; var target := 0.0
	for r in rooms:                                                 # soft edges, so doorways and broken windows leak
		var q := p.clamp(r.position, r.end); target = maxf(target, 1.0 - clampf(p.distance_to(q) / 0.8, 0.0, 1.0))
		if r.has_point(p):
			var e := minf(minf(p.x - r.position.x, r.end.x - p.x), minf(p.z - r.position.z, r.end.z - p.z)); target = maxf(target, 0.6 + 0.4 * clampf(e / 1.5, 0.0, 1.0))
	inside = lerpf(inside, target, 1.0 - exp(-2.6 * dt))
	AudioServer.set_bus_volume_db(ext, lerpf(0.0, -9.0, inside)); AudioServer.set_bus_volume_db(inn, linear_to_db(maxf(inside, 0.001)))
	(AudioServer.get_bus_effect(ext, 0) as AudioEffectLowPassFilter).cutoff_hz = lerpf(18000.0, 1500.0, pow(inside, 0.6))
	(AudioServer.get_bus_effect(sfx, 0) as AudioEffectReverb).wet = lerpf(0.015, 0.17, inside)
	# wind: slow swells shared by the foliage shader, the shutter and the wind loop
	gust = clampf(0.45 + 0.35 * sin(t * 0.23) + 0.25 * sin(t * 0.61 + 1.7) + 0.12 * sin(t * 1.7), 0.05, 1.0)
	RenderingServer.global_shader_parameter_set("wind", Vector4(0.8, 0.25 + gust * 0.75, 0.6, 1.0))
	if has_node("Wind"): $Wind.volume_db = lerpf(-17.0, -8.0, gust)
	if shutter:
		var a := maxf(0.0, sin(t * 1.35) * 0.5 + sin(t * 0.83 + 2.0) * 0.5) * gust; shutter.rotation.y = -a * 1.1
		if a <= 0.0 and last_swing > 0.0 and gust > 0.35 and has_node("ShutterBang"): $ShutterBang.volume_db = lerpf(-14.0, -3.0, gust); $ShutterBang.play()
		last_swing = a
	for c in next:
		next[c] -= dt
		if next[c] <= 0.0:
			next[c] = c.get_meta("every") * randf_range(0.5, 1.6)
			if c.has_meta("wander"): var w: float = c.get_meta("wander"); c.position = c.get_meta("home") + Vector3(randf_range(-w, w), randf_range(-1, 1), randf_range(-w, w))
			c.pitch_scale = randf_range(0.9, 1.12); c.play()
