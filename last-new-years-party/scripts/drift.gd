extends Node3D
## Leaves carried slowly round the basin by the current.
@export var speed := 0.045
@export var bob := 0.004
var y0 := 0.0
func _ready() -> void: y0 = position.y
func _process(d: float) -> void:
	rotation.y += speed * d; position.y = y0 + sin(Time.get_ticks_msec() * 0.0017) * bob
