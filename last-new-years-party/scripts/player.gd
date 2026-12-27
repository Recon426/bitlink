class_name Player
extends CharacterBody3D
## First-person explorer: walk, sprint, crouch, jump, step climbing, flashlight, surface-aware footsteps.

const WALK := 2.1
const SPRINT := 4.4
const CROUCH := 1.1
const JUMP := 3.6
const STAND_H := 1.74
const CROUCH_H := 1.0
const STEP_H := 0.36
const MASK := 1

@export var sensitivity := 0.0022
@onready var head: Node3D = $Head
@onready var cam: Camera3D = $Head/Camera
@onready var torch: SpotLight3D = $Head/Camera/Flashlight
@onready var shape: CollisionShape3D = $Shape
@onready var ceiling: ShapeCast3D = $Ceiling
@onready var steps: AudioStreamPlayer3D = $Steps
@onready var click: AudioStreamPlayer = $Click

var sounds := {}
var pitch := 0.0
var stride := 0.0
var bob := 0.0
var crouching := false
var was_floor := true
var fall_speed := 0.0
var eye_offset := 0.0        # smooths step climbing
var dof := 0.0
var attrs: CameraAttributesPractical

func _ready() -> void:
	for s in ["wood", "carpet", "tile", "concrete", "grass", "leaves", "glass", "metal"]:
		var r := AudioStreamRandomizer.new()
		r.random_pitch = 1.12; r.random_volume_offset_db = 2.5
		for i in 4:
			var p := "res://audio/step_%s_%d.ogg" % [s, i]
			if ResourceLoader.exists(p): r.add_stream(-1, load(p))
		sounds[s] = r
	torch.visible = false
	attrs = cam.attributes as CameraAttributesPractical
	if DisplayServer.get_name() != "headless": Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var z := cam.fov / 72.0
		rotate_y(-e.relative.x * sensitivity * z)
		pitch = clampf(pitch - e.relative.y * sensitivity * z, -1.5, 1.5)
		head.rotation.x = pitch
	elif e.is_action_pressed("flashlight"):
		torch.visible = not torch.visible
		click.play()

func _physics_process(dt: float) -> void:
	var want := Input.is_action_pressed("crouch")
	if want: crouching = true
	elif crouching:
		ceiling.force_shapecast_update()
		if not ceiling.is_colliding(): crouching = false
	var cap := shape.shape as CapsuleShape3D
	cap.height = move_toward(cap.height, CROUCH_H if crouching else STAND_H, dt * 4.0)
	shape.position.y = cap.height * 0.5

	var v := Input.get_vector("left", "right", "forward", "back")
	var dir := (global_basis * Vector3(v.x, 0, v.y)).normalized() * minf(v.length(), 1.0)
	var speed := CROUCH if crouching else (SPRINT if Input.is_action_pressed("sprint") and v.y < 0.1 else WALK)
	var floor_now := is_on_floor()
	var accel := 11.0 if floor_now else 2.0
	velocity.x = lerpf(velocity.x, dir.x * speed, 1.0 - exp(-accel * dt))
	velocity.z = lerpf(velocity.z, dir.z * speed, 1.0 - exp(-accel * dt))
	if not floor_now: velocity.y -= 9.8 * dt
	elif Input.is_action_just_pressed("jump") and not crouching: velocity.y = JUMP
	fall_speed = minf(fall_speed, velocity.y) if not floor_now else fall_speed
	if floor_now and velocity.y <= 0.0: _climb(dt)
	move_and_slide()

	if is_on_floor():
		if not was_floor and fall_speed < -2.0: _step(clampf(-fall_speed * 1.2 - 2.0, 0.0, 6.0)); eye_offset -= 0.06
		fall_speed = 0.0
		var hv := Vector2(velocity.x, velocity.z).length()
		stride += hv * dt
		if hv > 0.3 and stride > (0.62 if crouching else 0.74 + hv * 0.12):
			stride = 0.0
			_step(-12.0 if crouching else -4.0 if hv < 3.0 else 0.0)
	was_floor = is_on_floor()

func _climb(dt: float) -> void:
	## Try the move STEP_H higher; if that is clear, stand on whatever is there.
	var m := Vector3(velocity.x, 0, velocity.z) * dt
	if m.length() < 0.001 or not test_move(global_transform, m * 1.5): return
	var up := global_transform.translated(Vector3.UP * STEP_H)
	if test_move(global_transform, Vector3.UP * STEP_H): return
	var ahead := m.normalized() * 0.12 + m
	if test_move(up, ahead): return
	var hit := KinematicCollision3D.new()
	if test_move(up.translated(ahead), Vector3.DOWN * STEP_H, hit) and hit.get_normal().y > 0.7:
		var rise := STEP_H + hit.get_travel().y
		if rise > 0.02:
			global_position.y += rise + 0.005
			eye_offset -= rise

func _process(dt: float) -> void:
	eye_offset = lerpf(eye_offset, 0.0, 1.0 - exp(-11.0 * dt))
	var hv := Vector2(velocity.x, velocity.z).length() if is_on_floor() else 0.0
	bob += hv * dt * 4.1
	var a := clampf(hv / SPRINT, 0.0, 1.0)
	var h := (shape.shape as CapsuleShape3D).height - 0.11
	head.position = Vector3(cos(bob * 0.5) * 0.010 * a, h + eye_offset + sin(bob) * 0.018 * a, 0)
	cam.rotation.z = lerpf(cam.rotation.z, -Input.get_axis("left", "right") * 0.006, 1.0 - exp(-6.0 * dt))
	torch.rotation = Vector3(sin(bob * 0.5) * 0.012, cos(bob * 0.37) * 0.014, 0) * a
	# Looking closely: a gentle zoom with shallow focus on whatever is in the centre of view.
	var look := Input.is_action_pressed("focus")
	cam.fov = lerpf(cam.fov, 42.0 if look else 72.0, 1.0 - exp(-7.0 * dt))
	dof = move_toward(dof, 1.0 if look else 0.0, dt * 2.5)
	if attrs:
		var on := dof > 0.01 and Quality.dof
		attrs.dof_blur_far_enabled = on
		if on:
			var q := PhysicsRayQueryParameters3D.create(cam.global_position, cam.global_position - cam.global_basis.z * 40.0, MASK, [get_rid()])
			var r := get_world_3d().direct_space_state.intersect_ray(q)
			var d := cam.global_position.distance_to(r.position) if r else 40.0
			attrs.dof_blur_far_distance = lerpf(attrs.dof_blur_far_distance, d * 1.25 + 0.4, 1.0 - exp(-6.0 * dt))
			attrs.dof_blur_far_transition = attrs.dof_blur_far_distance * 1.2
			attrs.dof_blur_amount = 0.07 * dof

func _step(db: float) -> void:
	var q := PhysicsRayQueryParameters3D.create(global_position + Vector3.UP * 0.3, global_position + Vector3.DOWN * 0.6, MASK, [get_rid()])
	var r := get_world_3d().direct_space_state.intersect_ray(q)
	var surf := "wood"
	if r and r.collider.has_meta("surf"): surf = r.collider.get_meta("surf")
	if surf == "plaster": surf = "wood"
	if not sounds.has(surf) or sounds[surf].streams_count == 0: return
	steps.stream = sounds[surf]; steps.volume_db = db - 6.0; steps.play()
