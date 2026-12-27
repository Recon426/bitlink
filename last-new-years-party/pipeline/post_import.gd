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
			if key.contains("."): key = key.get_slice(".", 0)              # Blender's duplicate suffix
			var path := "res://assets/materials/%s.tres" % key
			if ResourceLoader.exists(path):
				n.mesh.surface_set_material(i, load(path))
			elif key != "":
				push_warning("No library material for '%s' in %s" % [key, get_source_file()])
		_no_leaf_lods(n)
		_flags(n)
	for c in n.get_children():
		_walk(c)

func _flags(n: MeshInstance3D) -> void:
	var m0: Material = n.mesh.surface_get_material(0) if n.mesh.get_surface_count() else null
	var k := m0.resource_path.get_file().get_basename() if m0 else ""
	if k.begins_with("water"):
		n.layers = 2; n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; n.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	elif k in ["terrain", "stone_wet"] or n.name.begins_with("fountain_basin"): n.layers = 4       # hidden from the mirrored camera
	elif k in ["foliage", "ivy", "grass_blade", "fallen_leaf"] or (m0 is ShaderMaterial and m0.shader.resource_path.ends_with("leaf_geo.gdshader")):
		n.gi_mode = GeometryInstance3D.GI_MODE_DISABLED; n.layers = 16           # wind-animated: kept off layer 1 so indoor lights can cache their shadows
	# parts whose shadow is already cast by what lies beneath them (roof deck, subfloor, wall)
	var nm := String(n.name)
	if nm.contains("shingle") or nm.begins_with("floor_") or nm.begins_with("ceil_") or nm.ends_with("_stems") or nm in ["path", "sidewalk", "road", "curb", "patio", "porch_deck"]: n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# tree crowns: full leaf cards near, a quarter as many (larger) cards beyond
	if String(n.name).ends_with("_far"): n.visibility_range_begin = 24.0; n.visibility_range_begin_margin = 3.0
	elif k == "foliage" and get_source_file().contains("tree_"): n.visibility_range_end = 24.0; n.visibility_range_end_margin = 3.0

func _no_leaf_lods(n: MeshInstance3D) -> void:
	## Automatic simplification merges separate leaf cards into huge triangles, so foliage surfaces are rebuilt without it.
	var hit := false
	for i in n.mesh.get_surface_count(): hit = hit or _is_leaf(n.mesh.surface_get_material(i))
	if not hit: return
	var out := ArrayMesh.new(); out.resource_name = n.mesh.resource_name
	for i in n.mesh.get_surface_count():
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, n.mesh.surface_get_arrays(i)); out.surface_set_material(i, n.mesh.surface_get_material(i))
	n.mesh = out

func _is_leaf(m: Material) -> bool:
	return m is ShaderMaterial and m.shader and m.shader.resource_path.get_file() in ["foliage.gdshader", "grass.gdshader", "leaf_geo.gdshader", "fallen_leaf.gdshader"]
