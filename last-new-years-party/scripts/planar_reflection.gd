extends Node3D
## Mirrored-camera reflection for the basin. Runs only when the water is near and in view, on Medium and up.
@export var water_scene: Node3D
@export var max_distance := 16.0
var water: MeshInstance3D
var vp := SubViewport.new()
var cam := Camera3D.new()
var mat: ShaderMaterial
var on := false

func _ready() -> void:
	water = water_scene.find_child("water_basin", true, false)
	vp.own_world_3d = false; vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	vp.positional_shadow_atlas_size = 0; vp.mesh_lod_threshold = 6.0; vp.msaa_3d = Viewport.MSAA_DISABLED; vp.use_taa = false
	add_child(vp); vp.add_child(cam)
	cam.cull_mask = 1 | 16                                              # solid world and foliage; water (2), basin and terrain (4) and ground cover (32) are left out
	mat = water.get_active_material(0) as ShaderMaterial
	var we := get_tree().get_first_node_in_group("environment") as WorldEnvironment
	if we:                                                          # same sky and fog, none of the expensive screen-space work
		var e := we.environment.duplicate() as Environment
		e.ssao_enabled = false; e.ssr_enabled = false; e.ssil_enabled = false; e.sdfgi_enabled = false; e.volumetric_fog_enabled = false; e.glow_enabled = false
		e.tonemap_mode = Environment.TONE_MAPPER_LINEAR; e.adjustment_enabled = false
		cam.environment = e
	mat.set_shader_parameter("reflection_tex", vp.get_texture()); mat.set_shader_parameter("planar", 0.0)

func _process(_d: float) -> void:
	var main := get_viewport().get_camera_3d()
	var use := main != null and Quality.level >= 1 and main.global_position.distance_to(water.global_position) < max_distance and main.global_position.y > water.global_position.y + 0.42 and _in_view(main)
	if use != on:
		on = use; vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS if on else SubViewport.UPDATE_DISABLED
		mat.set_shader_parameter("planar", 1.0 if on else 0.0)
	if not on: return
	var size := Vector2i(get_viewport().get_visible_rect().size * (0.35 if Quality.level < 3 else 0.6))
	if vp.size != size: vp.size = size
	cam.fov = main.fov; cam.near = main.near; cam.far = 90.0
	var h := water.global_position.y + 0.40; var t := main.global_transform; var o := t.origin; o.y = 2.0 * h - o.y
	var r := func(v: Vector3) -> Vector3: return Vector3(v.x, -v.y, v.z)
	cam.global_transform = Transform3D(Basis(-r.call(t.basis.x), r.call(t.basis.y), r.call(t.basis.z)).orthonormalized(), o)   # flipped x keeps it right-handed; the shader un-mirrors u

func _in_view(c: Camera3D) -> bool:
	for a in 8:
		if c.is_position_in_frustum(water.global_position + Vector3(cos(a * PI / 4) * 2, 0.4, sin(a * PI / 4) * 2)): return true
	return c.is_position_in_frustum(water.global_position + Vector3(0, .4, 0))
