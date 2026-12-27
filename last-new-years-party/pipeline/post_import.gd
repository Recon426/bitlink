@tool
extends EditorScenePostImport
## Binds every imported surface to the shared material library by name, so one .tres drives all meshes that use it.

func _post_import(scene: Node) -> Object:
	_walk(scene)
	return scene

func _walk(n: Node) -> void:
	if n is MeshInstance3D and n.mesh:
		for i in n.mesh.get_surface_count():
			var m: Material = n.mesh.surface_get_material(i)
			var key: String = m.resource_name if m else ""
			var path := "res://assets/materials/%s.tres" % key
			if ResourceLoader.exists(path):
				n.mesh.surface_set_material(i, load(path))
			elif key != "":
				push_warning("No library material for '%s' in %s" % [key, get_source_file()])
	for c in n.get_children():
		_walk(c)
