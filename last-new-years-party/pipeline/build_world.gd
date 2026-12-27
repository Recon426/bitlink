extends SceneTree
## Assembles scenes/main.tscn from the generated and library assets. Needs a rendering driver (MultiMesh buffers), so not --headless.
## Positions are written in plan coordinates: x east, y north, z up, house floor at 0; yaw 0 faces south.
const GEN := "res://assets/generated/"
const PH := "res://assets/polyhaven/"
var world: Node3D
var cache := {}
var lay: Dictionary
var solid: Node3D

func P(x: float, y: float, z := 0.0) -> Vector3: return Vector3(x, z, -y)
func grp(n: String, parent: Node = null) -> Node3D:
	var g := Node3D.new(); g.name = n; (parent if parent else world).add_child(g); return g

func _initialize() -> void: _build.call_deferred()

func _build() -> void:
	for d in ["scenes/meshes", "scenes/scatter", "scenes/collision"]:
		DirAccess.make_dir_recursive_absolute("res://" + d)
		for f in DirAccess.get_files_at("res://" + d): DirAccess.remove_absolute("res://%s/%s" % [d, f])
	lay = JSON.parse_string(FileAccess.get_file_as_string("res://tools/layout.json"))
	world = Node3D.new(); world.name = "World"           # kept out of the tree so no script runs while building
	solid = grp("Collision")
	_architecture(); _collision(); _living(); _entry(); _dining(); _kitchen(); _bedrooms(); _bath(); _garage(); _yard(); _vehicles(); _fountain(); _vegetation(); _decals(); _light(); _particles(); _audio(); _player()
	_own(world, world)
	var ps := PackedScene.new(); var e := ps.pack(world); e = e if e else ResourceSaver.save(ps, "res://scenes/main.tscn")
	print("SAVED ", e, " nodes ", world.get_child_count()); quit()

func _own(n: Node, o: Node) -> void:
	for c in n.get_children():
		c.owner = o
		if c.scene_file_path == "": _own(c, o)

# ---- placing ------------------------------------------------------------------------------------------
func inst(par: Node, path: String, pos := Vector3.ZERO, yaw := 0.0, sc: Variant = 1.0, tilt := Vector3.ZERO) -> Node3D:
	var n: Node3D = (load(path) as PackedScene).instantiate(); par.add_child(n, true); n.position = pos
	var s: Vector3 = sc if sc is Vector3 else Vector3.ONE * float(sc)
	n.basis = Basis(Vector3.UP, deg_to_rad(yaw)) * Basis.from_euler(tilt * PI / 180.0) * Basis.from_scale(s); return n

func mesh_of(file: String, node: String) -> Mesh:
	var key := file.get_file().get_basename() + "_" + node
	if cache.has(key): return cache[key]
	var sc: Node = (load(file) as PackedScene).instantiate(); var m := sc.find_child(node, true, false) as MeshInstance3D
	if m == null: push_error("missing %s in %s" % [node, file]); return null
	var out := m.mesh.duplicate() as Mesh; var p := "res://scenes/meshes/%s.res" % key.validate_filename()
	ResourceSaver.save(out, p, ResourceSaver.FLAG_COMPRESS); out.take_over_path(p); cache[key] = out; sc.free(); return out

func prop(par: Node, node: String, pos: Vector3, yaw := 0.0, tilt := Vector3.ZERO, sc := 1.0, file := GEN + "props_story.glb") -> MeshInstance3D:
	var n := MeshInstance3D.new(); n.mesh = mesh_of(file, node); n.name = node; par.add_child(n, true); n.position = pos
	n.basis = Basis(Vector3.UP, deg_to_rad(yaw)) * Basis.from_euler(tilt * PI / 180.0) * Basis.from_scale(Vector3.ONE * sc)
	var b := n.mesh.get_aabb().get_longest_axis_size() * sc
	n.visibility_range_end = clampf(b * 75.0, 9.0, 60.0); n.visibility_range_end_margin = 1.0
	if b < 0.12: n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if b < 0.5: n.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	return n

func aabb_of(n: Node, t := Transform3D.IDENTITY) -> AABB:
	var out := AABB(); var first := true
	for c in n.find_children("*", "MeshInstance3D", true, false):
		var x := t; var k: Node = c; var ch: Array = []
		while k != n: ch.push_front(k); k = k.get_parent()
		for q in ch: x = x * (q as Node3D).transform
		var b: AABB = x * (c as MeshInstance3D).mesh.get_aabb()
		out = b if first else out.merge(b); first = false
	return out

func body(shape: Shape3D, tr: Transform3D, surf := "concrete", nm := "Solid") -> StaticBody3D:
	var b := StaticBody3D.new(); b.name = nm; b.set_meta("surf", surf); var c := CollisionShape3D.new(); c.shape = shape; c.name = "Shape"; b.add_child(c); solid.add_child(b, true); b.transform = tr; return b

func box(pos: Vector3, size: Vector3, surf := "concrete", yaw := 0.0, nm := "Solid") -> void:
	var s := BoxShape3D.new(); s.size = size; body(s, Transform3D(Basis(Vector3.UP, deg_to_rad(yaw)), pos), surf, nm)

func boxed(n: Node3D, surf := "wood", shrink := 0.96) -> Node3D:          # box collider hugging a piece of furniture
	var a := aabb_of(n); var s := BoxShape3D.new(); var sc := n.basis.get_scale(); s.size = a.size * sc * shrink
	body(s, Transform3D(n.basis.orthonormalized(), n.transform * a.get_center()), surf, String(n.name) + "Box"); return n

func trimesh(n: Node, surf: String, only := "") -> void:
	for m in n.find_children("*" if only == "" else only, "MeshInstance3D", true, false):
		var p := "res://scenes/collision/%s_%s.res" % [n.name, m.name]; var s: Shape3D = m.mesh.create_trimesh_shape(); ResourceSaver.save(s, p, ResourceSaver.FLAG_COMPRESS); s.take_over_path(p)
		body(s, n.transform * m.transform, surf, m.name)

func ph(par: Node, id: String, pos: Vector3, yaw := 0.0, sc: Variant = 1.0, tilt := Vector3.ZERO) -> Node3D: return inst(par, PH + id + ".glb", pos, yaw, sc, tilt)

# ---- building -----------------------------------------------------------------------------------------
func _architecture() -> void:
	var g := grp("House"); inst(g, GEN + "house.glb"); inst(g, GEN + "fixtures.glb"); inst(g, GEN + "ivy.glb")
	var sh := inst(g, GEN + "shutter_loose.glb", P(1.70, -6.16, 0.68)); sh.name = "LooseShutter"
	var o := grp("Grounds"); inst(o, GEN + "grounds.glb")

func _collision() -> void:
	var j: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(GEN + "house_collision.json"))
	for c in j.col:
		var s := BoxShape3D.new(); s.size = Vector3(c.s[0], c.s[2], c.s[1]); var r := Vector3(c.r[0], c.r[1], c.r[2]) * PI / 180.0
		var b := Basis(Vector3.UP, r.z) * Basis(Vector3(0, 0, -1), r.y) * Basis(Vector3.RIGHT, r.x); body(s, Transform3D(b, P(c.c[0], c.c[1], c.c[2])), c.surf, "Wall")
	var og := grp("Occluders")
	for c in j.occ: var o := OccluderInstance3D.new(); var bo := BoxOccluder3D.new(); bo.size = Vector3(c.s[0], c.s[2], c.s[1]); o.occluder = bo; o.position = P(c.c[0], c.c[1], c.c[2]); og.add_child(o, true)
	var gr: Node = world.get_node("Grounds").get_child(0); gr.name = "grounds"; for k in ["terrain_1_*", "terrain_2_*"]: trimesh(gr, "grass", k)
	for n in ["driveway", "path", "sidewalk", "road", "curb", "rill", "spring_rocks"]: trimesh(gr, "concrete", n)
	trimesh(world.get_node("House").get_child(0), "wood", "rubble_*")
	var gj: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(GEN + "grounds.json"))
	for f in gj.fences:
		var a := P(f[0][0], f[0][1], 1.0); var b := P(f[1][0], f[1][1], 1.0); var d := b - a; box((a + b) / 2, Vector3(d.length(), 4.0, 0.16), "wood", rad_to_deg(atan2(-d.z, d.x)), "Fence")
	for w in [[P(-28, -16, 1), Vector3(0.5, 6, 40)], [P(29, -16, 1), Vector3(0.5, 6, 40)], [P(0, -32.2, 1), Vector3(58, 6, 0.5)], [P(24.5, -1, 1), Vector3(9, 6, 0.3)], [P(-22.5, -1, 1), Vector3(11, 6, 0.3)]]: box(w[0], w[1], "grass", 0, "Bounds")

func skel(par: Node, k: String, pos: Vector3, yaw: float, tilt := Vector3.ZERO) -> Node3D: var n := inst(par, GEN + "skeleton_%s.glb" % k, pos, yaw, 1.0, tilt); n.name = "Skeleton_" + k; return n

func _living() -> void:
	var g := grp("LivingRoom")
	boxed(ph(g, "sofa_03", P(-6.35, -4.15), 180, Vector3(1, 0.86, 1))); skel(g, "couch_him", P(-6.62, -4.02, 0.475), 180); skel(g, "couch_her", P(-6.02, -4.02, 0.475), 180)
	boxed(ph(g, "ArmChair_01", P(-3.85, -2.75), -135, Vector3(1, 0.93, 1))); skel(g, "armchair", P(-3.90, -2.70, 0.47), -135)
	boxed(ph(g, "CoffeeTable_01", P(-6.45, -2.75), 6, Vector3(0.86, 0.8, 0.86))); boxed(ph(g, "wooden_bookshelf_worn", P(-2.62, -0.95), -90, Vector3(1, 0.98, 0.9))); boxed(ph(g, "side_table_01", P(-3.05, -3.25), 0)); box(P(-6.4, -0.05, 0.27), Vector3(1.35, 0.54, 0.95), "wood")
	ph(g, "potted_plant_01", P(-8.35, -5.35), 40, 0.95); ph(g, "throw_pillows_01", P(0, 0, -50)).free()
	prop(g, "throw_pillows_01_pillow01", P(-7.2, -3.35, 0.0), 30, Vector3(-78, 0, 0), 0.8, PH + "throw_pillows_01.glb")
	prop(g, "crt_tv", P(-6.4, -0.36, 0.535), 0); prop(g, "vcr", P(-6.72, -0.33, 0.29), 0)
	for i in 6: prop(g, "vhs_%d" % i, P(-6.0 + 0.012 * (i % 2), -0.30, 0.29 + 0.026 * i if i < 4 else 0.05 + 0.026 * (i - 4)), 90 + [3, -6, 9, -2, 12, 30][i])
	prop(g, "vhs_3", P(-5.6, -0.95, 0.016), 62); prop(g, "vhs_1", P(-5.35, -0.8, 0.014), 15); prop(g, "remote", P(-6.1, -2.95, 0.43), 24)
	# banner over the television, its right half torn loose
	prop(g, "banner_left", P(-6.95, 0.08, 2.35), 0); prop(g, "banner_right", P(-5.05, 0.09, 2.30), 0)
	prop(g, "streamer_a", P(-8.8, -5.6, 2.58), 52); prop(g, "streamer_b", P(-4.4, -5.8, 2.60), 70); prop(g, "streamer_c", P(-3.6, -0.02, 2.5), 180); prop(g, "streamer_a", P(-2.4, -5.6, 2.55), 138)
	prop(g, "streamer_heap", P(-7.3, -2.0, 0.014), 40); prop(g, "streamer_heap", P(-4.6, -4.5, 0.012), 170)
	# balloons: long flat, still taped up or lying where they settled
	for b in [["balloon_0", P(-8.86, 0.02, 2.45), 45], ["balloon_1", P(-8.80, 0.04, 2.38), 10], ["balloon_2", P(-8.78, -0.02, 2.50), 80], ["balloon_0", P(-2.33, -5.75, 2.2), 30], ["balloon_2", P(-2.36, -5.66, 2.28), 90], ["balloon_1", P(-5.02, -4.25, 0.86), 20]]: prop(g, b[0], b[1], b[2])
	for b in [["balloon_1", P(-7.9, -2.6, 0.05), 30], ["balloon_0", P(-3.2, -4.9, 0.05), 100], ["balloon_2", P(-4.7, -1.0, 0.05), 200], ["balloon_0", P(-7.45, -4.2, 0.60), 60]]: prop(g, b[0], b[1], b[2], Vector3(84, 0, 0))
	prop(g, "bottle", P(-6.75, -2.62, 0.425), 10); prop(g, "flute", P(-6.30, -2.60, 0.425)); prop(g, "flute", P(-6.95, -2.95, 0.455), 40, Vector3(0, 0, 88)); prop(g, "hat_stripe", P(-6.55, -2.98, 0.425), 30); prop(g, "horn", P(-6.15, -2.68, 0.425), 70); prop(g, "plate_b", P(-6.9, -2.75, 0.425), 0); prop(g, "tumbler", P(-6.42, -2.42, 0.425)); prop(g, "cutlery", P(-6.72, -2.86, 0.428), 35)
	prop(g, "camera", P(-6.2, -2.45, 0.425), 205); prop(g, "photo_loose", P(-6.02, -2.6, 0.427), 12); prop(g, "photo_loose", P(-6.05, -3.35, 0.014), 60); prop(g, "photo_loose", P(-5.7, -3.2, 0.014), 160)
	prop(g, "bottle", P(-5.55, -3.45, 0.042), 60, Vector3(90, 0, 0)); prop(g, "flute_broken", P(-5.35, -3.15, 0.012), 0); prop(g, "glass_shards", P(-5.3, -3.05, 0.012), 0); prop(g, "hat_star", P(-3.55, -2.25, 0.012), 50); prop(g, "hat_crushed", P(-7.6, -3.3, 0.012), 0); prop(g, "cork", P(-5.9, -1.5, 0.026), 30, Vector3(90, 0, 0)); prop(g, "horn", P(-4.9, -3.7, 0.012), 200)
	prop(g, "phone", P(-3.05, -3.25, 0.555), 25); prop(g, "y2k_note", P(-2.29, -3.30 - 1.75, 1.45), -90)
	# mantel: family, clock stopped at midnight
	prop(g, "frame_beach", P(-8.72, -0.55, 1.295), 78); prop(g, "frame_xmas", P(-8.72, -1.65, 1.295), 100); prop(g, "candle", P(-8.72, -0.80, 1.295)); prop(g, "candle", P(-8.73, -1.42, 1.295), 40, Vector3.ZERO, 0.85); prop(g, "clock", P(-8.89, -1.1, 1.98), 90, Vector3(0, 0, -5), 1.15); prop(g, "frame_family", P(-3.2, 0.10, 1.62), 0, Vector3(0, 0, 7)); prop(g, "frame_wedding", P(-8.90, -4.95, 1.6), 90, Vector3(0, 0, -4))
	# shelf of music
	ph(g, "boombox", P(-2.60, -0.95, 2.03), -84, 0.75); prop(g, "flute", P(-2.7, -1.45, 2.03))
	for i in 3: prop(g, "cd_%d" % i, P(-3.25 + 0.17 * i, -1.25 - 0.13 * (i % 2), 0.013), 40 * i); prop(g, "cdcase_%d" % i, P(-3.05 - 0.21 * i, -1.55, 0.012), 25 + 50 * i)
	for i in 5: prop(g, "cassette_%d" % (i % 2), P(-3.4 + 0.14 * i, -0.65 - 0.11 * (i % 3), 0.013), 33 * i)
	for i in 8: prop(g, "book_encyclopedia_set_01_book0%d" % (i + 1), P(-2.62, -1.46 + 0.042 * i, 0.945), -90, Vector3(0, 0, 0), 1.0, PH + "book_encyclopedia_set_01.glb")
	for i in 9: prop(g, "book_encyclopedia_set_01_book0%d" % (i % 9 + 1), P(-2.62, -0.86 + 0.036 * i, 1.255 if i < 6 else 0.665), -90, Vector3(0, 0, -7 if i == 5 else 0), 0.92, PH + "book_encyclopedia_set_01.glb")
	for i in 7: prop(g, "vhs_%d" % (i % 6), P(-2.66, -1.35 + 0.03 * i, 0.72), -90, Vector3(0, 0, 90), 1.0)
	for i in 5: prop(g, "cdcase_%d" % (i % 3), P(-2.66, -0.55 - 0.02 * (i % 2), 0.39 + 0.0105 * i), 85 + 6 * i)
	prop(g, "frame_beach", P(-2.72, -1.40, 1.255), -80); prop(g, "candle", P(-2.70, -0.35, 1.63)); prop(g, "tumbler", P(-2.72, -1.1, 1.63)); prop(g, "hat_stripe", P(-2.70, -0.75, 1.63), 40)
	prop(g, "newspaper", P(-3.45, -3.62, 0.014), 35)

func _entry() -> void:
	var g := grp("Entrance"); skel(g, "door_reach", P(-0.62, -4.22, 0.012), -4)
	boxed(ph(g, "side_table_01", P(-1.88, -5.45), 90)); prop(g, "invitation", P(-1.9, -5.4, 0.555), 70); prop(g, "invitation", P(-1.82, -5.6, 0.557), 120); ph(g, "ornate_mirror_01", P(-2.10, -5.42, 1.52), 90); ph(g, "wicker_basket_01", P(-1.8, -1.0, 0.0), 80)
	prop(g, "hat_crushed", P(-1.35, -3.55, 0.024), 120); prop(g, "balloon_1", P(0.50, -1.85, 2.42), -90); prop(g, "balloon_0", P(0.49, -1.75, 2.50), -70); prop(g, "streamer_b", P(-2.1, -4.9, 2.62), 8); prop(g, "streamer_c", P(-1.9, -1.4, 2.5), 0); prop(g, "streamer_heap", P(-0.9, -2.4, 0.02), 95); prop(g, "newspaper", P(-1.55, -4.6, 0.02), 160); prop(g, "bottle", P(0.12, -2.9, 0.042), 140, Vector3(90, 0, 0)); prop(g, "frame_family", P(0.51, -5.2, 1.6), -90, Vector3(0, 0, -9)); prop(g, "frame_wedding", P(-0.2, 1.51, 1.55), 0)
	ph(g, "dining_chair_02", P(-1.55, -2.2, 0.22), 35, 1.0, Vector3(88, 0, 0)); ph(g, "wooden_broom", P(-7.9, 0.42, 0.13), 90, 1.0, Vector3(-8, 0, 0)); ph(g, "cardboard_box_01", P(-8.4, 1.0), 14)

func _dining() -> void:
	var g := grp("DiningRoom"); var T := 0.753
	boxed(ph(g, "dining_table", P(3.8, -2.85), 0, Vector3(1, 0.93, 1)))
	for c in [[3.05, -1.85, 4], [3.85, -1.80, -9], [4.65, -1.95, 14], [3.15, -3.90, 184], [2.32, -2.85, 96]]: boxed(ph(g, "dining_chair_02", P(c[0], c[1]), c[2]))
	ph(g, "dining_chair_02", P(5.55, -2.55, 0.225), -60, 1.0, Vector3(-90, 0, 0)); ph(g, "dining_chair_02", P(4.35, -4.95, 0.22), 200, 1.0, Vector3(0, 0, 88))
	skel(g, "dining_fall", P(5.35, -4.15, 0.012), 38); prop(g, "hat_star", P(5.95, -4.85, 0.012), 20); prop(g, "flute_broken", P(4.75, -4.35, 0.012), 60); prop(g, "glass_shards", P(4.65, -4.30, 0.012), 10)
	for s in [[3.05, -2.42, 0, "plate_a"], [3.85, -2.40, 0, "plate_b"], [4.62, -2.44, 0, "plate_a"], [3.10, -3.30, 180, "plate_b"], [4.45, -3.28, 180, "plate_empty"], [2.93, -2.86, 90, "plate_a"]]:
		prop(g, s[3], P(s[0], s[1], T), s[2]); var d := Vector3(0.19, 0, 0).rotated(Vector3.UP, deg_to_rad(s[2])); prop(g, "cutlery", P(s[0], s[1], T + 0.003) + d, s[2] + 4)
	for s in [[3.32, -2.60, 0], [4.12, -2.62, 0], [3.36, -3.12, 0], [4.66, -2.72, 1], [4.75, -3.05, 0]]: prop(g, "flute", P(s[0], s[1], T + (0.03 if s[2] else 0.0)), 50 * s[0], Vector3(0, 0, 88 * s[2]))
	prop(g, "bottle", P(3.72, -2.98, T), 0); prop(g, "bottle", P(4.25, -2.98, T + 0.04), 65, Vector3(90, 0, 0)); prop(g, "candle", P(3.50, -2.84, T)); prop(g, "candle", P(4.06, -2.84, T), 80, Vector3.ZERO, 1.1); prop(g, "hat_stripe", P(4.55, -2.98, T), 200); prop(g, "hat_star", P(3.42, -3.42, T), 90); prop(g, "horn", P(3.95, -3.22, T), 130); prop(g, "horn", P(2.98, -2.62, T), 20); prop(g, "tumbler", P(4.0, -3.42, T)); prop(g, "streamer_heap", P(3.98, -2.55, T + 0.005), 15)
	boxed(ph(g, "vintage_wooden_drawer_01", P(6.42, -2.6), -90, Vector3(1, 0.92, 0.95))); var Z := 1.0
	prop(g, "cake", P(6.52, -2.55, Z), 30); prop(g, "bottle", P(6.62, -3.10, Z)); prop(g, "bottle", P(6.50, -3.22, Z), 40); prop(g, "bottle_broken", P(6.55, -1.98, Z), 90); prop(g, "tumbler", P(6.38, -2.12, Z)); prop(g, "plate_empty", P(6.35, -2.95, Z)); prop(g, "frame_xmas", P(6.74, -2.05, Z), -80); ph(g, "alarm_clock_01", P(0, 0)).free()
	prop(g, "balloon_2", P(6.86, -0.12, 2.4), -90); prop(g, "balloon_0", P(6.84, -0.2, 2.48), -60); prop(g, "balloon_1", P(2.7, -5.86, 2.42), 180); prop(g, "balloon_1", P(2.6, -4.6, 0.05), 50, Vector3(84, 0, 0)); prop(g, "balloon_2", P(3.98, -1.88, 0.92), 0); prop(g, "streamer_a", P(0.75, -5.5, 2.6), 45); prop(g, "streamer_a", P(3.8, -2.9, 2.62), 40); prop(g, "streamer_b", P(6.8, -5.6, 2.6), 135); prop(g, "frame_family", P(6.90, -4.6, 1.6), -90, Vector3(0, 0, 5)); ph(g, "potted_plant_01", P(1.15, -5.4), 140, 0.8)

func _kitchen() -> void:
	var g := grp("Kitchen"); boxed(ph(g, "electric_stove", P(2.22, 3.78), 90, Vector3(1.5, 1.07, 0.95)), "metal"); box(P(2.15, 4.75, 0.45), Vector3(0.68, 0.9, 1.1)); box(P(2.15, 3.05, 0.45), Vector3(0.68, 0.9, 0.55)); box(P(2.25, 2.35, 0.85), Vector3(0.78, 1.7, 0.9), "metal"); box(P(3.1, 5.6, 0.45), Vector3(2.5, 0.9, 0.7))
	ph(g, "vintage_microwave", P(2.16, 4.90, 0.92), 90, 0.52); ph(g, "pot_enamel_01", P(2.12, 3.60, 0.92), 30); ph(g, "brass_pan_01", P(3.85, 5.55, 0.92), 200); ph(g, "wooden_bowl_01", P(2.42, 5.55, 0.92)); ph(g, "plastic_bottle_gallon", P(2.15, 3.12, 0.92), 60); ph(g, "trashbag", P(6.45, 1.0), 20); ph(g, "metal_trash_can", P(5.75, 0.62), 0, 0.72); ph(g, "wooden_bowl_01", P(3.6, 3.3, 0.02), 0, 1.0, Vector3(12, 0, 160))
	for i in 3: prop(g, "plate_empty", P(3.30, 5.58, 0.775 + 0.017 * i), 40 * i, Vector3(3, 0, 4))
	prop(g, "bottle", P(4.12, 5.7, 0.92)); prop(g, "bottle", P(4.02, 5.82, 0.92), 50); prop(g, "flute", P(3.7, 5.75, 0.92)); prop(g, "tumbler", P(2.3, 4.42, 0.92)); prop(g, "bottle_broken", P(4.6, 4.7, 0.045), 60, Vector3(90, 0, 0)); prop(g, "glass_shards", P(4.5, 4.55, 0.01)); prop(g, "plate_a", P(2.3, 5.25, 0.92))
	prop(g, "calendar", P(2.18, 0.285, 1.85), 180, Vector3(0, 0, -3)); prop(g, "kid_drawing", P(5.75, 0.285, 1.45), 180, Vector3(0, 0, 6)); prop(g, "newspaper", P(5.6, 2.2, 0.01), 75); prop(g, "clock", P(6.90, 1.95, 2.0), -90, Vector3(0, 0, 8), 0.9)
	boxed(ph(g, "side_table_01", P(5.9, 4.0), 10, Vector3(1.9, 1.3, 1.7))); ph(g, "dining_chair_02", P(5.95, 3.2), 175); ph(g, "dining_chair_02", P(5.3, 4.85, 0.22), 60, 1.0, Vector3(88, 0, 0)); prop(g, "plate_b", P(5.8, 3.9, 0.72)); prop(g, "tumbler", P(6.05, 4.1, 0.72))

func _bedrooms() -> void:
	var g := grp("MasterBedroom"); boxed(ph(g, "GothicBed_01", P(-5.55, 4.85), 180)); boxed(ph(g, "painted_wooden_nightstand", P(-6.65, 5.60), 0)); ph(g, "alarm_clock_01", P(-6.6, 5.58, 0.615), 15); boxed(ph(g, "vintage_wooden_drawer_01", P(-8.35, 2.0 + 0.45), 90, Vector3(0.8, 0.95, 0.8)))
	prop(g, "frame_wedding", P(-4.71, 3.2, 1.65), -90, Vector3(0, 0, -7)); prop(g, "frame_family", P(-8.0, 1.71, 1.6), 180, Vector3(0, 0, 4)); ph(g, "vintage_suitcase", P(-5.1, 2.4), 65); prop(g, "photo_loose", P(-6.5, 3.4, 0.015), 200); prop(g, "photo_loose", P(-6.75, 5.45, 0.617), 20); ph(g, "wicker_basket_01", P(-8.4, 5.5), 20); prop(g, "newspaper", P(-5.8, 2.6, 0.015), 110)
	var k := grp("KidsRoom"); ph(k, "old_bed_frame", P(-3.95, 4.72), 0); box(P(-3.95, 4.75, 0.35), Vector3(0.95, 0.7, 2.0), "carpet"); box(P(-1.28, 5.05, 0.37), Vector3(0.78, 0.74, 1.25)); boxed(ph(k, "vintage_wooden_drawer_01", P(-1.32, 2.55), -90, Vector3(0.7, 0.8, 0.75))); prop(k, "computer", P(-1.22, 5.05, 0.745), -90); ph(k, "dining_chair_02", P(-2.0, 5.1), 75)
	boxed(ph(k, "Television_01", P(-1.30, 2.6, 0.875), -90, 0.9)); ph(k, "gamepad", P(-2.3, 2.7, 0.022), 100, 0.42); ph(k, "american_football", P(-3.1, 3.0, 0.10), 40, 0.62); ph(k, "cassette_player", P(-1.35, 4.6, 0.80), 0, 1.0, Vector3(-90, 30, 0)); prop(k, "kid_poster", P(-4.50, 3.1, 1.55), 90, Vector3(0, 0, -3)); prop(k, "kid_poster", P(-0.91, 3.9, 1.6), -90, Vector3(0, 0, 5)); prop(k, "kid_drawing", P(-2.3, 1.72, 1.45), 180); prop(k, "kid_drawing", P(-2.9, 4.1, 0.016), 30, Vector3(-90, 0, 0)); prop(k, "hat_star", P(-3.2, 4.3, 0.012), 70); prop(k, "streamer_c", P(-4.45, 5.85, 2.4), -10); ph(k, "book_encyclopedia_set_01", P(0, 0)).free()
	for i in 4: prop(k, "book_encyclopedia_set_01_book0%d" % (i + 1), P(-2.55 + 0.05 * i, 5.55 - 0.25 * i, 0.03 + 0.012 * i), 40 * i, Vector3(0, 0, 90), 1.0, PH + "book_encyclopedia_set_01.glb")

func _bath() -> void:
	var g := grp("Bathroom"); box(P(0.92, 5.55, 0.27), Vector3(1.6, 0.54, 0.76), "tile"); box(P(-0.45, 4.35, 0.35), Vector3(0.68, 0.7, 0.45), "tile"); box(P(-0.48, 2.75, 0.41), Vector3(0.52, 0.82, 0.84), "tile"); ph(g, "rubber_duck_toy", P(0.55, 5.5, 0.23), 160, 0.38, Vector3(10, 0, 6)); ph(g, "wicker_basket_01", P(1.45, 2.05), 90); prop(g, "tumbler", P(-0.58, 2.45, 0.83)); prop(g, "flute", P(-0.40, 3.08, 0.83)); prop(g, "newspaper", P(-0.1, 3.7, 0.01), 20)

func _garage() -> void:
	var g := grp("Garage"); var z := -0.3; boxed(ph(g, "covered_car", P(10.6, -2.55, z), 180), "carpet"); boxed(ph(g, "metal_tool_chest", P(7.45, -2.9, z), 90, 1.1), "metal"); ph(g, "old_tyre", P(12.95, -5.2, z + 0.295), 96, 1.0, Vector3(-14, 0, 0)); ph(g, "old_tyre", P(12.7, -6.2, z + 0.085), 0, 1.0, Vector3(90, 0, 0)); ph(g, "old_tyre", P(12.72, -6.16, z + 0.25), 30, 1.0, Vector3(90, 0, 0)); ph(g, "ladder_sectioned_01", P(13.1, -0.6, z), -90, 1.0, Vector3(-12, 0, 0)); box(P(9.4, 1.12, 0.1), Vector3(2.2, 0.95, 0.62)); box(P(7.35, -4.75, 0.6), Vector3(0.5, 1.9, 1.9)); box(P(11.96, 1.08, 0.2), Vector3(1.45, 1.0, 0.7), "metal")
	for b in [[8.0, 0.75, 0, 12], [7.85, 0.05, 0, -8], [7.98, 0.70, 0.34, 40], [7.62, -6.6, 0, 80], [8.1, -6.8, 0, 15]]: ph(g, "cardboard_box_01", P(b[0], b[1], z + b[2]), b[3], 1.0)
	ph(g, "rusted_spade_01", P(13.18, 0.4, z + 0.56), -90, 1.0, Vector3(-9, 0, 0)); ph(g, "wooden_broom", P(8.9, 1.3, z + 0.13), 0, 1.0, Vector3(-6, 0, 5)); ph(g, "plastic_bottle_gallon", P(9.9, 1.1, 0.63), 40); ph(g, "watering_can_metal_01", P(10.25, 1.05, 0.63), 60); ph(g, "american_football", P(8.6, -6.4, z + 0.12), 10, 0.62)

func gz(x: float, y: float) -> float: return _hit(x, y)
var tmesh: Array[MeshInstance3D] = []
func _hit(x: float, y: float) -> float:                                   # terrain height by triangle test
	if tmesh.is_empty():
		for m in world.get_node("Grounds/grounds").find_children("terrain_*", "MeshInstance3D", true, false): tmesh.append(m); m.set_meta("tm", m.mesh.generate_triangle_mesh())
	for m in tmesh:
		var r: Dictionary = m.get_meta("tm").intersect_ray(Vector3(x, 50, -y), Vector3.DOWN)
		if r: return r.position.y
	return -0.45

func _yard() -> void:
	var g := grp("Yard"); var gd := func(x: float, y: float, dz := 0.0) -> Vector3: return P(x, y, gz(x, y) + dz)
	boxed(ph(g, "painted_wooden_bench", gd.call(-6.9, 13.2, -0.04), 118, Vector3(1.1, 0.78, 1.0))); boxed(ph(g, "wooden_picnic_table", P(6.0, 14.6, gz(6.0, 14.6) - 0.03), 24, 0.85)); boxed(ph(g, "plastic_monobloc_chair_01", P(3.1, 9.3, -0.395), 200)); ph(g, "plastic_monobloc_chair_01", P(5.2, 9.9, -0.08), 60, 1.0, Vector3(92, 0, 0)); ph(g, "plastic_monobloc_chair_01", P(8.9, 12.4, gz(8.9, 12.4) + 0.02), 130, 1.0, Vector3(14, 0, 8))
	boxed(ph(g, "planter_box_01", P(1.95, 10.4, -0.40), 90)); boxed(ph(g, "planter_box_01", P(-3.0, -9.35, gz(-3.0, -9.35) - 0.03), 3)); ph(g, "garden_gnome", gd.call(-4.9, -9.6, -0.05), 20, 0.75, Vector3(6, 0, 9)); boxed(ph(g, "fire_hydrant", gd.call(-13.5, -21.3, -0.08), 10), "metal"); boxed(ph(g, "metal_trash_can", gd.call(14.3, -6.3, 0.0), 0), "metal"); ph(g, "metal_trash_can", gd.call(15.0, -5.4, 0.28), 60, 1.0, Vector3(90, 0, 0)); ph(g, "trashbag", gd.call(14.4, -5.4, -0.02), 70); ph(g, "garden_hose_wall_mounted_01", P(7.12, 5.2, 0.55), 90); ph(g, "watering_can_metal_01", gd.call(-0.6, 12.9, 0.0), 60, 1.0, Vector3(0, 0, 0)); ph(g, "wicker_basket_01", gd.call(-6.2, 12.55, -0.01), 30)
	boxed(ph(g, "tree_stump_01", gd.call(-16.0 + 3.2, 3.4, 0.02), 30, 0.8)); boxed(ph(g, "dead_tree_trunk", gd.call(3.2, 19.2, 0.02), 35, 1.3)); boxed(ph(g, "dead_tree_trunk", gd.call(-13.0, -11.0, 0.0), 140, 1.1)); ph(g, "root_cluster_01", gd.call(-13.6, 24.6, 0.35), 200, 0.7)
	for q in [[14.4, -12.2, 200], [14.3, -14.3, 150], [16.8, -11.9, 20]]: ph(g, "single_root", gd.call(q[0], q[1], 0.03), q[2], 1.1)
	for q in [["pine_roots_a", 13.6, -13.1, 90], ["pine_roots_b", 14.6, -15.0, 40], ["pine_roots_a", -10.4, 12.7, 10]]: prop(g, q[0], gd.call(q[1], q[2], 0.0), q[3], Vector3.ZERO, 1.0, PH + "pine_roots.glb")
	var sw := inst(g, GEN + "swing_seat.glb", P(12.75, 17.0, gz(13.6, 17.0) + 2.13), 0, 1.0, Vector3(7, 0, 0)); sw.name = "Swing"
	prop(g, "newspaper", P(-1.9, -7.6, -0.02), 60); boxed(ph(g, "mid_century_lounge_chair", P(1.45, -7.35, -0.03), 205)); prop(g, "bottle", P(0.7, -7.0, -0.03)); prop(g, "flute", P(0.85, -7.15, -0.03)); prop(g, "balloon_0", P(-0.28, -6.22, 2.2), 0); prop(g, "balloon_2", P(-0.2, -6.22, 2.3), 40); prop(g, "streamer_b", P(-2.0, -8.45, 2.42), 4); prop(g, "hat_stripe", P(4.4, 8.4, -0.39), 20); prop(g, "bottle", P(3.6, 8.9, -0.36), 40, Vector3(90, 0, 0)); prop(g, "horn", P(-1.1, -10.6, -0.39), 20)
	box(P(6.6, -21.2, 0), Vector3(0.12, 2.4, 0.4), "wood")
	for s in [[-1.84, 0], [1.84, 0]]: box(P(13.6 + s[0], 17.0, 0.6), Vector3(0.2, 2.4, 1.6), "metal")

func _vehicles() -> void:
	var g := grp("Vehicles")
	for k in lay.cars:
		var c: Array = lay.cars[k]; var n := inst(g, GEN + "car_%s.glb" % k, P(c[0], c[1], c[2]), c[3]); n.name = k
		var t := Transform3D(Basis(Vector3.UP, deg_to_rad(c[3])), P(c[0], c[1], c[2])); var a := aabb_of(n); var lo := BoxShape3D.new(); lo.size = Vector3(a.size.x * 0.97, 0.95 if k != "pickup" else 1.1, a.size.z * 0.86); body(lo, t * Transform3D(Basis(), Vector3(a.get_center().x, lo.size.y / 2, 0)), "metal", k + "Body")
		var hi := BoxShape3D.new(); hi.size = Vector3(a.size.x * (0.40 if k == "sedan" else 0.55 if k == "wagon" else 0.28), a.size.y - 0.05, a.size.z * 0.68); body(hi, t * Transform3D(Basis(), Vector3(-0.35 if k != "pickup" else 0.3, hi.size.y / 2, 0)), "metal", k + "Cabin")
	inst(g.get_node("sedan"), GEN + "vines_sedan.glb"); inst(g.get_node("pickup"), GEN + "vines_pickup.glb")
	var seats: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(GEN + "car_seats.json")); var s: Array = seats.sedan.driver; var sd: Node3D = g.get_node("sedan")
	skel(g, "driver", sd.transform * P(s[0], s[1], s[2]), lay.cars.sedan[3] + 90)

func _fountain() -> void:
	var g := grp("Fountain"); g.position = P(lay.fountain[0], lay.fountain[1], -0.42); inst(g, GEN + "fountain.glb").name = "Stone"
	var w := inst(g, GEN + "fountain_water.glb"); w.name = "Water"
	var st: Node = g.get_node("Stone")
	var t: Node3D = st; g.name = "Fountain"
	for m in st.find_children("*", "MeshInstance3D", true, false):
		var p := "res://scenes/collision/%s.res" % m.name; var s: Shape3D = m.mesh.create_trimesh_shape(); ResourceSaver.save(s, p, ResourceSaver.FLAG_COMPRESS); s.take_over_path(p); body(s, g.transform * t.transform * m.transform, "concrete", m.name)
	skel(g, "garden_him", P(-2.25, -2.10, 0.02), -38 + 180 - 190 + 5); skel(g, "garden_her", P(-1.62, -2.60, 0.02), -25)
	prop(g, "flute", P(-2.75, -2.85, 0.04), 40, Vector3(0, 0, 88)); prop(g, "flute", P(-1.05, -2.82, 0.045), 200, Vector3(0, 0, 86)); prop(g, "bottle", P(-1.93, -3.35, 0.05), 25, Vector3(90, 0, 0)); prop(g, "flute", P(-1.25, -1.98, 0.61)); prop(g, "hat_stripe", P(-0.9, -3.2, 0.0), 50)
	var pr := Node3D.new(); pr.name = "PlanarReflection"; pr.set_script(load("res://scripts/planar_reflection.gd")); g.add_child(pr); pr.set("water_scene", w)
	var d := Node3D.new(); d.name = "FloatingLeaves"; d.set_script(load("res://scripts/drift.gd")); g.add_child(d); d.position.y = 0.404; var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = true; mm.mesh = mesh_of(GEN + "ground_plants.glb", "leaf_a"); mm.instance_count = 46; var r := RandomNumberGenerator.new(); r.seed = 5
	for i in 46: var a := r.randf() * TAU if i < 30 else 2.2 + r.randf_range(-0.5, 0.5); var q := r.randf_range(1.05, 1.90) if i < 30 else r.randf_range(1.6, 1.93); mm.set_instance_transform(i, Transform3D(Basis(Vector3.UP, r.randf() * TAU).scaled(Vector3(1, 0.35, 1) * r.randf_range(0.7, 1.2)), Vector3(cos(a) * q, 0, sin(a) * q))); mm.set_instance_custom_data(i, Color(r.randf(), r.randf(), r.randf(), 0))
	ResourceSaver.save(mm, "res://scenes/scatter/floating.res", ResourceSaver.FLAG_COMPRESS); mm.take_over_path("res://scenes/scatter/floating.res"); var mi := MultiMeshInstance3D.new(); mi.name = "Leaves"; mi.multimesh = mm; mi.layers = 2; mi.gi_mode = GeometryInstance3D.GI_MODE_DISABLED; d.add_child(mi)

# ---- vegetation ---------------------------------------------------------------------------------------
const SPECIES := {  # file, node, draw distance, casts shadow
	"grass_a": ["gen:ground_plants", "grass_a", 26, 0], "grass_b": ["gen:ground_plants", "grass_b", 32, 0], "grass_c": ["gen:ground_plants", "grass_c", 18, 0], "tuft_green": ["gen:ground_plants", "tuft_green", 75, 0], "tuft_dry": ["gen:ground_plants", "tuft_dry", 75, 0],
	"leaf_a": ["gen:ground_plants", "leaf_a", 24, 0], "leaf_b": ["gen:ground_plants", "leaf_b", 24, 0],
	"fern_a": ["ph:fern_02", "fern_02_a", 40, 1], "fern_b": ["ph:fern_02", "fern_02_b", 40, 1], "fern_c": ["ph:fern_02", "fern_02_c", 40, 1], "fern_d": ["ph:fern_02", "fern_02_d", 40, 1], "nettle_a": ["ph:nettle_plant", "nettle_plant_tall_a_LOD0", 32, 1], "nettle_b": ["ph:nettle_plant", "nettle_plant_tall_b_LOD0", 32, 1],
	"weed_a": ["ph:weed_plant_02", "weed_plant_02_a_LOD0", 22, 0], "weed_b": ["ph:weed_plant_02", "weed_plant_02_b_LOD0", 22, 0], "weed_c": ["ph:weed_plant_02", "weed_plant_02_c_LOD0", 22, 0], "weed_d": ["ph:weed_plant_02", "weed_plant_02_d_LOD0", 22, 0], "dandelion_a": ["ph:dandelion_01", "dandelion_01_a_LOD0", 24, 0], "dandelion_b": ["ph:dandelion_01", "dandelion_01_b_LOD0", 24, 0], "dandelion_c": ["ph:dandelion_01", "dandelion_01_c_LOD0", 24, 0], "dandelion_d": ["ph:dandelion_01", "dandelion_01_d_LOD0", 24, 0],
	"periwinkle_1": ["ph:periwinkle_plant", "periwinkle_plant_01_LOD0", 28, 0], "periwinkle_2": ["ph:periwinkle_plant", "periwinkle_plant_02_LOD0", 28, 0], "periwinkle_3": ["ph:periwinkle_plant", "periwinkle_plant_03_LOD0", 28, 0], "empodium_a": ["ph:flower_empodium", "flower_empodium_a_LOD0", 30, 0], "empodium_b": ["ph:flower_empodium", "flower_empodium_b_LOD0", 30, 0], "empodium_c": ["ph:flower_empodium", "flower_empodium_c_LOD0", 30, 0], "gazania_a": ["ph:flower_gazania", "flower_gazania_e_LOD0", 30, 0], "gazania_b": ["ph:flower_gazania", "flower_gazania_f_LOD0", 30, 0], "gazania_c": ["ph:flower_gazania", "flower_gazania_g_LOD0", 30, 0],
	"shrub3_a": ["ph:shrub_03", "shrub_03_a", 34, 0], "shrub3_b": ["ph:shrub_03", "shrub_03_b", 34, 0], "shrub3_c": ["ph:shrub_03", "shrub_03_c", 34, 0], "shrub_a": ["ph:shrub_02", "shrub_02_a", 60, 1], "shrub_b": ["ph:shrub_02", "shrub_02_b", 60, 1], "shrub_c": ["ph:shrub_02", "shrub_02_c", 60, 1], "shrub_d": ["ph:shrub_02", "shrub_02_d", 60, 1],
	"bush_a": ["gen:bushes", "bush_a", 0, 1], "bush_b": ["gen:bushes", "bush_b", 0, 1], "bush_c": ["gen:bushes", "bush_c", 0, 1], "branch_a": ["ph:dry_branches_medium_01", "dry_branches_medium_01_a", 34, 1], "branch_b": ["ph:dry_branches_medium_01", "dry_branches_medium_01_b", 34, 1], "branch_c": ["ph:dry_branches_medium_01", "dry_branches_medium_01_c", 34, 1],
	"rock_a": ["ph:rock_moss_set_02", "rock_moss_set_02_rock07", 0, 1], "rock_b": ["ph:rock_moss_set_02", "rock_moss_set_02_rock08", 0, 1], "rock_c": ["ph:rock_moss_set_02", "rock_moss_set_02_rock09", 0, 1], "rock_d": ["ph:rock_moss_set_02", "rock_moss_set_02_rock10", 0, 1], "confetti": ["", "", 11, 0]}

func _vegetation() -> void:
	var tg := grp("Trees")
	for t in lay.trees:
		var n := inst(tg, GEN + "tree_%s.glb" % t[0], P(t[1], t[2], t[3]), t[4], t[5]); n.name = "Tree"
		if absf(t[1]) < 24 and absf(t[2]) < 28: var s := CylinderShape3D.new(); s.radius = {"oak_a": 0.5, "oak_b": 0.44, "maple_a": 0.36, "maple_b": 0.3, "dead_a": 0.34}.get(t[0], 0.13) * t[5]; s.height = 3.0; body(s, Transform3D(Basis(), P(t[1], t[2], t[3] + 1.3)), "wood", "Trunk")
	var sg := grp("Scatter"); var dir := "res://build/scatter"; var by := {}
	for f in DirAccess.get_files_at(dir):
		if not f.ends_with(".bin"): continue
		var sp: String = f.get_basename().get_slice("@", 0); var d: Array = SPECIES[sp]; var buf := FileAccess.get_file_as_bytes(dir + "/" + f).to_float32_array()
		if not by.has(sp): by[sp] = grp(sp, sg)
		var nodes := ["_wood", "_leaves"] if sp.begins_with("bush") else ["", "_far"] if sp in ["grass_a", "grass_b"] else [""]
		for sub in nodes:
			var m: Mesh
			if sp == "confetti":
				var q := PlaneMesh.new(); q.size = Vector2(0.013, 0.013); q.material = load("res://assets/materials/confetti.tres"); m = q
			else: m = mesh_of((GEN if d[0].begins_with("gen") else PH) + d[0].get_slice(":", 1) + ".glb", d[1] + sub)
			var mm := MultiMesh.new(); mm.transform_format = MultiMesh.TRANSFORM_3D; mm.use_custom_data = true; mm.mesh = m; mm.instance_count = buf.size() / 16; mm.buffer = buf
			var p := "res://scenes/scatter/%s%s.res" % [f.get_basename().replace("@", "_"), sub]; ResourceSaver.save(mm, p, ResourceSaver.FLAG_COMPRESS); mm.take_over_path(p)
			var n := MultiMeshInstance3D.new(); n.multimesh = mm; n.name = f.get_basename().replace("@", "_") + sub; by[sp].add_child(n)
			n.gi_mode = GeometryInstance3D.GI_MODE_DISABLED if not sp.begins_with("rock") else GeometryInstance3D.GI_MODE_STATIC; n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if d[3] else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if d[2] > 0: n.visibility_range_end = d[2] + 9.0; n.visibility_range_end_margin = 2.0; n.set_meta("range", d[2] + 9.0); n.add_to_group("scatter", true)
			if sp in ["grass_a", "grass_b"]:                                          # full blades close by, a third as many wider ones beyond
				if sub == "": n.visibility_range_end = 15.0; n.set_meta("range", 15.0)
				else: n.visibility_range_begin = 15.0; n.set_meta("begin", 15.0)
			if d[2] in [18, 22, 24, 26, 11]: n.layers = 32
			elif not sp.begins_with("rock") and not sp.begins_with("branch"): n.layers = 16                         # ground cover the mirror can do without

func _decals() -> void:
	var g := grp("Decals"); var k := 0
	# type, position, size, axis the decal looks along, spin, strength
	var L := [["stain", P(-6.6, -2.9, 2.7), 2.2, "up", 20], ["stain", P(-3.4, -4.4, 2.7), 1.6, "up", 80], ["stain", P(3.0, -1.6, 2.7), 2.4, "up", 200], ["stain", P(5.6, -4.4, 2.7), 1.5, "up", 10], ["stain", P(-0.9, -2.2, 2.7), 1.8, "up", 130], ["stain", P(3.6, 4.1, 2.7), 2.0, "up", 60], ["stain", P(-6.0, 3.6, 2.7), 2.0, "up", 0], ["stain", P(-2.6, 3.8, 2.7), 2.2, "up", 90], ["stain", P(0.6, 3.6, 2.7), 1.8, "up", 40], ["stain", P(-5.5, 0.9, 2.7), 1.3, "up", 40],
		["leak", P(-7.9, 0.13, 1.7), 1.7, "n", 0], ["leak", P(-3.6, 0.13, 1.8), 1.5, "n", 0], ["leak", P(-8.92, -3.9, 1.0), 1.4, "w", 0], ["leak", P(6.93, -1.0, 1.75), 1.8, "e", 0], ["leak", P(6.93, -5.0, 1.6), 1.6, "e", 0], ["leak", P(0.53, -5.2, 1.75), 1.6, "e", 0], ["leak", P(-2.13, -5.3, 1.8), 1.5, "w", 0], ["leak", P(-8.92, 5.2, 1.7), 1.8, "w", 0], ["leak", P(-4.67, 4.6, 1.75), 1.8, "e", 0], ["leak", P(-2.6, 5.92, 0.6), 1.3, "n", 0], ["leak", P(6.92, 5.0, 1.7), 1.7, "e", 0], ["leak", P(1.73, 3.5, 1.7), 1.7, "e", 0],
		["crack", P(-2.27, -5.2, 1.6), 1.8, "e", 40], ["crack", P(-5.0, 0.13, 1.5), 1.7, "n", 100], ["crack", P(1.4, 0.13, 1.4), 1.8, "n", 10], ["crack", P(0.67, -5.0, 1.3), 1.7, "w", 200], ["crack", P(-4.53, 3.9, 1.6), 1.8, "w", 0], ["crack", P(-7.0, 1.67, 1.5), 1.9, "s", 70], ["crack", P(-1.9, -3.0, 2.7), 2.0, "up", 0], ["crack", P(4.6, -2.8, 2.7), 2.4, "up", 60],
		["mud", P(-0.75, -5.2, 0.0), 1.8, "dn", 0], ["mud", P(-1.0, -7.4, -0.03), 2.4, "dn", 90], ["mud", P(-5.6, -5.0, 0.0), 1.8, "dn", 30], ["mud", P(10.1, -6.6, -0.3), 3.2, "dn", 0], ["mud", P(5.4, 5.3, 0.0), 1.8, "dn", 60], ["moss", P(-7.5, 4.2, 0.0), 2.8, "dn", 0], ["moss", P(-5.0, -2.3, 0.0), 1.9, "dn", 40], ["moss", P(4.9, 3.0, 0.0), 1.4, "dn", 0], ["moss", P(11.7, -3.8, -0.3), 2.2, "dn", 80], ["damp", P(-6.4, -2.4, 0.0), 2.6, "dn", 0], ["damp", P(3.8, -4.4, 0.0), 2.4, "dn", 10], ["damp", P(3.2, 3.6, 0.0), 2.6, "dn", 0], ["damp", P(5.35, -4.2, 0.0), 1.7, "dn", 0], ["damp", P(-0.65, -4.1, 0.0), 1.7, "dn", 40], ["moss", P(3.4, 9.6, -0.4), 2.6, "dn", 0], ["moss", P(6.6, 7.4, -0.4), 2.0, "dn", 50], ["moss", P(8.4, -10.2, -0.35), 2.4, "dn", 20], ["moss", P(12.0, -21.0, -0.7), 2.4, "dn", 0], ["mud", P(3.6, -26.5, -0.7), 4.5, "dn", 0], ["moss", P(-12.0, -29.0, -0.7), 4.0, "dn", 0], ["leak", P(9.2, 1.42, 1.2), 1.7, "n", 0], ["leak", P(-6.7, -6.17, 0.25), 1.2, "n", 0], ["leak", P(1.0, -6.17, 1.6), 1.8, "n", 0]]
	for q in L:
		var d := Decal.new(); d.texture_albedo = load("res://assets/textures/decal_%s.webp" % q[0]); d.size = Vector3(q[2], 0.36, q[2]); d.position = q[1]; d.name = "%s_%d" % [q[0], k]; k += 1; g.add_child(d)
		var up: Vector3 = {"up": Vector3.DOWN, "dn": Vector3.UP, "n": P(0, -1), "s": P(0, 1), "w": P(1, 0), "e": P(-1, 0)}[q[3]]; var z := Vector3.DOWN if absf(up.y) < 0.5 else Vector3.BACK; var x := up.cross(z); d.basis = Basis(x, up, z) * Basis(Vector3.UP, deg_to_rad(q[4]))
		d.upper_fade = 0.6; d.lower_fade = 0.6; d.normal_fade = 0.55; d.distance_fade_enabled = true; d.distance_fade_begin = 22.0; d.distance_fade_length = 6.0; d.cull_mask = 0xFFFFF

# ---- light and air ------------------------------------------------------------------------------------
const SUN := Vector3(-0.60, 0.80, 0.56)                                       # towards the sun: afternoon, west-south-west
const SKYLIGHT := 4.0
func _light() -> void:
	var g := grp("Lighting"); var we := WorldEnvironment.new(); we.name = "Environment"; we.add_to_group("environment", true); g.add_child(we); var e := Environment.new(); we.environment = e
	e.background_mode = Environment.BG_SKY; var sky := Sky.new(); var pm := PanoramaSkyMaterial.new(); pm.panorama = load("res://assets/textures/sky.hdr"); sky.sky_material = pm; sky.radiance_size = Sky.RADIANCE_SIZE_256; e.sky = sky; e.sky_rotation = Vector3(0, deg_to_rad(166.0), 0); e.background_energy_multiplier = 0.95
	e.ambient_light_source = Environment.AMBIENT_SOURCE_SKY; e.ambient_light_energy = 0.75; e.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
	e.tonemap_mode = Environment.TONE_MAPPER_AGX; e.tonemap_exposure = 1.4
	e.ssao_enabled = true; e.ssao_radius = 0.9; e.ssao_intensity = 2.0; e.ssao_power = 1.5; e.ssao_light_affect = 0.12; e.ssao_ao_channel_affect = 0.3
	e.ssr_enabled = true; e.ssr_max_steps = 48; e.ssr_fade_in = 0.1; e.ssr_fade_out = 1.5; e.ssil_radius = 3.0; e.ssil_intensity = 0.8
	e.sdfgi_enabled = true; e.sdfgi_use_occlusion = true; e.sdfgi_cascades = 4; e.sdfgi_min_cell_size = 0.2; e.sdfgi_energy = 1.4; e.sdfgi_bounce_feedback = 0.45; e.sdfgi_read_sky_light = true; e.sdfgi_y_scale = Environment.SDFGI_Y_SCALE_75_PERCENT
	e.fog_enabled = true; e.fog_mode = Environment.FOG_MODE_EXPONENTIAL; e.fog_light_color = Color(0.62, 0.68, 0.70); e.fog_density = 0.0055; e.fog_aerial_perspective = 0.35; e.fog_sky_affect = 0.12; e.fog_sun_scatter = 0.05; e.fog_height = -0.6; e.fog_height_density = 0.05
	e.volumetric_fog_enabled = true; e.volumetric_fog_density = 0.0042; e.volumetric_fog_albedo = Color(0.90, 0.92, 0.88); e.volumetric_fog_anisotropy = 0.4; e.volumetric_fog_length = 48.0; e.volumetric_fog_detail_spread = 1.8; e.volumetric_fog_ambient_inject = 0.15; e.volumetric_fog_sky_affect = 0.2; e.volumetric_fog_gi_inject = 0.5
	e.glow_enabled = true; e.glow_intensity = 0.35; e.glow_bloom = 0.02; e.glow_hdr_threshold = 1.3; e.glow_blend_mode = Environment.GLOW_BLEND_MODE_SOFTLIGHT
	e.adjustment_enabled = true; e.adjustment_contrast = 1.10; e.adjustment_saturation = 0.94; e.adjustment_brightness = 1.0
	var gr := Gradient.new(); gr.offsets = [0.0, 0.25, 0.6, 1.0]; gr.colors = [Color(0.004, 0.012, 0.018), Color(0.238, 0.250, 0.246), Color(0.612, 0.600, 0.576), Color(1.0, 0.985, 0.94)]; var gt := GradientTexture1D.new(); gt.gradient = gr; e.adjustment_color_correction = gt     # cool shadows, warm highlights
	var s := DirectionalLight3D.new(); s.name = "Sun"; s.add_to_group("sun", true); g.add_child(s); s.basis = Basis.looking_at(-SUN); s.light_color = Color(1.0, 0.885, 0.72); s.light_energy = 2.9; s.light_angular_distance = 0.7; s.shadow_enabled = true; s.shadow_bias = 0.035; s.shadow_normal_bias = 1.3; s.shadow_blur = 1.0; s.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS; s.directional_shadow_max_distance = 60.0; s.directional_shadow_split_1 = 0.08; s.directional_shadow_split_2 = 0.22; s.directional_shadow_split_3 = 0.5; s.directional_shadow_blend_splits = true; s.light_volumetric_fog_energy = 1.0
	for p in [["Living", P(-5.6, -2.9, 1.35), Vector3(6.8, 2.75, 6.2)], ["Entry", P(-0.8, -2.9, 1.35), Vector3(2.8, 2.75, 6.2)], ["Dining", P(3.8, -2.9, 1.35), Vector3(6.4, 2.75, 6.2)], ["Kitchen", P(4.4, 3.1, 1.35), Vector3(5.2, 2.75, 5.8)], ["Corridor", P(-3.6, 0.9, 1.35), Vector3(10.8, 2.75, 1.4)], ["Master", P(-6.8, 3.8, 1.35), Vector3(4.4, 2.75, 4.4)], ["Kids", P(-2.7, 3.8, 1.35), Vector3(3.8, 2.75, 4.4)], ["Bath", P(0.5, 3.8, 1.35), Vector3(2.6, 2.75, 4.4)], ["Garage", P(10.2, -3.0, 1.1), Vector3(6.4, 2.9, 9.0)]]:
		var r := ReflectionProbe.new(); r.name = "Probe" + p[0]; r.position = p[1]; r.size = p[2]; r.interior = true; r.box_projection = true; r.enable_shadows = false; r.update_mode = ReflectionProbe.UPDATE_ONCE; r.max_distance = 14.0; r.cull_mask = 1 | 4; r.mesh_lod_threshold = 6.0; r.blend_distance = 0.25; r.ambient_mode = ReflectionProbe.AMBIENT_DISABLED; g.add_child(r)
		var f := FogVolume.new(); f.name = "Dust" + p[0]; f.size = p[2]; f.position = p[1]; var fm := FogMaterial.new(); fm.density = 0.030; fm.albedo = Color(0.93, 0.88, 0.78); fm.edge_fade = 0.12; f.material = fm; g.add_child(f)
	# Sky light through every opening: soft area lights, so rooms read by daylight alone. Shadows only where furniture shows them.
	for q in [["LivingS", P(-5.6, -5.86, 1.4), Vector2(3.6, 1.5), P(0, 1, -0.25), 1.0, true], ["LivingW", P(-8.86, -3.4, 1.45), Vector2(1.9, 1.3), P(1, 0, -0.2), 0.8, false], ["LivingRoof", P(-5.0, -2.3, 2.62), Vector2(1.7, 1.4), Vector3.DOWN, 0.9, false], ["DiningS", P(3.7, -5.86, 1.45), Vector2(2.9, 1.3), P(0, 1, -0.25), 1.15, true], ["DiningKitchen", P(3.8, 0.05, 1.3), Vector2(2.3, 1.8), P(0, -1, -0.1), 0.6, false], ["DiningHall", P(0.72, -3.1, 1.3), Vector2(2.1, 1.8), P(1, 0, -0.05), 0.35, false], ["Door", P(-0.65, -5.8, 1.1), Vector2(0.8, 1.9), P(0, 1, -0.1), 0.6, false],
		["KitchenN", P(3.1, 5.84, 1.55), Vector2(1.5, 1.0), P(0, -1, -0.2), 0.7, false], ["Slider", P(5.45, 5.8, 1.1), Vector2(1.8, 1.9), P(0, -1, -0.1), 1.0, true], ["KitchenE", P(6.86, 3.4, 1.55), Vector2(1.5, 1.0), P(-1, 0, -0.2), 0.6, false], ["KitchenRoof", P(4.9, 3.0, 2.62), Vector2(1.2, 1.0), Vector3.DOWN, 0.5, false],
		["MasterN", P(-7.0, 5.84, 1.5), Vector2(1.7, 1.2), P(0, -1, -0.2), 0.7, false], ["MasterW", P(-8.86, 3.7, 1.5), Vector2(1.7, 1.2), P(1, 0, -0.2), 0.7, false], ["MasterRoof", P(-7.5, 4.3, 2.62), Vector2(2.6, 2.4), Vector3.DOWN, 0.9, false], ["KidsN", P(-2.75, 5.84, 1.5), Vector2(1.6, 1.2), P(0, -1, -0.25), 0.95, true], ["BathN", P(0.55, 5.84, 1.7), Vector2(0.75, 0.65), P(0, -1, -0.4), 0.6, false], ["HallW", P(-8.86, 0.9, 1.5), Vector2(0.55, 1.1), P(1, 0, -0.1), 0.7, false],
		["GarageDoor", P(10.2, -7.35, 0.35), Vector2(4.5, 1.1), P(0, 1, 0.05), 1.1, false], ["GarageE", P(13.26, -2.9, 1.45), Vector2(1.3, 1.0), P(-1, 0, -0.2), 0.5, false], ["GarageN", P(9.8, 1.36, 1.45), Vector2(1.1, 1.0), P(0, -1, -0.2), 0.45, false], ["GarageRoof", P(11.7, -3.6, 2.5), Vector2(1.5, 1.9), Vector3.DOWN, 0.6, false]]:
		var a := AreaLight3D.new(); a.name = "Sky" + q[0]; a.position = q[1]; a.area_size = q[2]; a.basis = Basis.looking_at(q[3], Vector3.BACK if q[3] == Vector3.DOWN else Vector3.UP); a.light_color = Color(0.80, 0.90, 1.0); a.light_energy = q[4] * SKYLIGHT; a.area_range = 8.0; a.shadow_enabled = q[5]; a.light_specular = 0.6; a.shadow_caster_mask = 1 | 4; a.light_volumetric_fog_energy = 0.25; a.distance_fade_enabled = true; a.distance_fade_begin = 22.0; a.distance_fade_length = 6.0; a.distance_fade_shadow = 14.0; g.add_child(a)
	var rf := ReflectionProbe.new(); rf.name = "ProbeGarden"; rf.position = P(-3.5, 15.5, 2.6); rf.size = Vector3(20, 9, 18); rf.update_mode = ReflectionProbe.UPDATE_ONCE; rf.max_distance = 40; rf.mesh_lod_threshold = 6.0; rf.cull_mask = 1 | 4 | 16; rf.intensity = 0.8; rf.ambient_mode = ReflectionProbe.AMBIENT_DISABLED; g.add_child(rf)
	for m in [[P(-3.5, 15.5, 0.0), Vector3(9, 1.7, 9), 0.03], [P(-10, 21, 1.0), Vector3(13, 2.2, 10), 0.028], [P(2, 34, 2.5), Vector3(60, 5, 14), 0.022], [P(-30, 0, 1), Vector3(24, 4, 60), 0.018]]: var f := FogVolume.new(); f.name = "Mist"; f.shape = RenderingServer.FOG_VOLUME_SHAPE_ELLIPSOID; f.position = m[0]; f.size = m[1]; var fm := FogMaterial.new(); fm.density = m[2]; fm.albedo = Color(0.86, 0.92, 0.92); fm.edge_fade = 0.6; fm.height_falloff = 0.6; f.material = fm; g.add_child(f, true)

func soft(col: Color, shaded := true, size := 0.01, stretch := 1.0) -> QuadMesh:
	var m := StandardMaterial3D.new(); m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA; m.albedo_color = col; m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES; m.billboard_keep_scale = true; m.shading_mode = BaseMaterial3D.SHADING_MODE_PER_PIXEL if shaded else BaseMaterial3D.SHADING_MODE_UNSHADED; m.vertex_color_use_as_albedo = true; m.backlight_enabled = true; m.backlight = Color(0.7, 0.7, 0.65)
	m.albedo_texture = load("res://assets/textures/puff.webp"); m.roughness = 1.0; m.metallic_specular = 0.0; m.distance_fade_mode = BaseMaterial3D.DISTANCE_FADE_PIXEL_ALPHA; m.distance_fade_min_distance = 0.35; m.distance_fade_max_distance = 1.4
	var q := QuadMesh.new(); q.size = Vector2(size, size * stretch); q.material = m; return q

func parts(par: Node, nm: String, pos: Vector3, ext: Vector3, n: int, life: float, mesh: Mesh, vel: Vector3, spread: float, v0: float, v1: float, grav: Vector3, turb := 0.0, range := 20.0) -> GPUParticles3D:
	var p := GPUParticles3D.new(); p.name = nm; p.position = pos; p.amount = n; p.lifetime = life; p.preprocess = life; p.draw_pass_1 = mesh; p.randomness = 0.6; p.visibility_aabb = AABB(-ext - Vector3.ONE * 1.5, ext * 2 + Vector3.ONE * 3.0); p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF; p.gi_mode = GeometryInstance3D.GI_MODE_DISABLED; p.visibility_range_end = range; p.layers = 2; p.add_to_group("particles", true)
	var m := ParticleProcessMaterial.new(); m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX; m.emission_box_extents = ext; m.direction = vel; m.spread = spread; m.initial_velocity_min = v0; m.initial_velocity_max = v1; m.gravity = grav; m.scale_min = 0.6; m.scale_max = 1.5
	if turb > 0: m.turbulence_enabled = true; m.turbulence_noise_strength = turb; m.turbulence_noise_scale = 2.2; m.turbulence_influence_min = 0.04; m.turbulence_influence_max = 0.14
	var c := Gradient.new(); c.offsets = [0.0, 0.18, 0.8, 1.0]; c.colors = [Color(1, 1, 1, 0), Color(1, 1, 1, 1), Color(1, 1, 1, 1), Color(1, 1, 1, 0)]; var ct := GradientTexture1D.new(); ct.gradient = c; m.color_ramp = ct; p.process_material = m; par.add_child(p, true); return p

func _particles() -> void:
	var g := grp("Particles"); var dust := soft(Color(1, 0.95, 0.85, 0.55), true, 0.007)
	for r in [["DustLiving", P(-5.6, -2.9, 1.3), Vector3(3.2, 1.2, 2.9), 420], ["DustDining", P(3.8, -2.9, 1.3), Vector3(3.0, 1.2, 2.9), 300], ["DustEntry", P(-0.8, -2.9, 1.3), Vector3(1.3, 1.2, 2.9), 140], ["DustKitchen", P(4.4, 3.1, 1.3), Vector3(2.4, 1.2, 2.7), 240], ["DustMaster", P(-6.8, 3.8, 1.3), Vector3(2.0, 1.2, 2.0), 260], ["DustKids", P(-2.7, 3.8, 1.3), Vector3(1.8, 1.2, 2.0), 160], ["DustGarage", P(10.2, -3.0, 1.0), Vector3(3.0, 1.2, 4.2), 260]]: parts(g, r[0], r[1], r[2], r[3], 14.0, dust, Vector3.UP, 180, 0.005, 0.03, Vector3(0, -0.002, 0), 0.25, 16.0)
	for h in [["GritMaster", P(-7.5, 4.3, 2.6)], ["GritLiving", P(-5.0, -2.3, 2.6)], ["GritKitchen", P(4.9, 3.0, 2.6)]]: parts(g, h[0], h[1], Vector3(0.7, 0.05, 0.6), 16, 2.2, soft(Color(0.55, 0.5, 0.42, 0.8), true, 0.010), Vector3.DOWN, 20, 0.1, 0.4, Vector3(0, -2.6, 0), 0.0, 14.0)
	parts(g, "Pollen", P(-2, 13, 1.8), Vector3(15, 2.2, 10), 700, 16.0, soft(Color(1.0, 0.95, 0.72, 0.6), true, 0.014), Vector3(1, 0.1, 0.4), 60, 0.05, 0.25, Vector3.ZERO, 0.6, 30.0); parts(g, "PollenFront", P(0, -14, 1.8), Vector3(16, 2.2, 7), 500, 16.0, soft(Color(1.0, 0.95, 0.72, 0.6), true, 0.014), Vector3(1, 0.1, 0.4), 60, 0.05, 0.25, Vector3.ZERO, 0.6, 30.0)
	for l in [["LeavesBack", P(-3, 16, 7.5), Vector3(14, 1.5, 9)], ["LeavesFront", P(4, -14, 7.5), Vector3(15, 1.5, 7)]]:
		var f := parts(g, l[0], l[1], l[2], 70, 11.0, mesh_of(GEN + "ground_plants.glb", "leaf_b"), Vector3(0.8, -0.6, 0.5), 35, 0.2, 0.7, Vector3(0.05, -0.09, 0.03), 1.6, 45.0); f.visibility_aabb = AABB(Vector3(-18, -10, -14), Vector3(40, 13, 30)); var pm := f.process_material as ParticleProcessMaterial; pm.angle_min = -180; pm.angle_max = 180; pm.angular_velocity_min = -90; pm.angular_velocity_max = 90; pm.particle_flag_rotate_y = true; pm.turbulence_influence_max = 0.3; pm.scale_min = 0.9; pm.scale_max = 1.5; pm.color_ramp = null
	var F := P(lay.fountain[0], lay.fountain[1], -0.42)
	parts(g, "FountainMist", F + Vector3(0, 0.75, 0), Vector3(1.2, 0.25, 1.2), 46, 4.0, soft(Color(0.85, 0.92, 0.95, 0.045), true, 0.9), Vector3.UP, 60, 0.05, 0.16, Vector3(0.03, 0.01, 0.0), 0.3, 22.0)
	var tri: Array = JSON.parse_string(FileAccess.get_file_as_string(GEN + "fountain_impacts.json")); var pts := PackedVector3Array(); for q in tri: pts.append(Vector3(q[0], 0, q[1]))
	var img := Image.create(pts.size(), 1, false, Image.FORMAT_RGBF); for i in pts.size(): img.set_pixel(i, 0, Color(pts[i].x, 0, pts[i].z))
	var tex := ImageTexture.create_from_image(img)
	for s in [["Splash", 420, 0.42, 0.6, 1.55, 38.0, 0.012, 0.55], ["Droplets", 150, 0.65, 1.2, 2.2, 24.0, 0.009, 0.8], ["SplashPuff", 70, 0.5, 0.15, 0.5, 50.0, 0.13, 0.10]]:
		var p := parts(g, s[0], F + Vector3(0, 0.41, 0), Vector3(1.4, 0.4, 1.4), s[1], s[2], soft(Color(0.9, 0.96, 1.0, s[7]), true, s[6], 1.6 if s[6] < 0.1 else 1.0), Vector3.UP, s[5], s[3], s[4], Vector3(0, -9.0 if s[6] < 0.1 else -0.6, 0), 0.0, 24.0); var m := p.process_material as ParticleProcessMaterial; m.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_POINTS; m.emission_point_texture = tex; m.emission_point_count = pts.size(); p.preprocess = 1.0
	for b in [["Gnats", P(-6.4, 17.6, 1.5), Vector3(0.7, 0.5, 0.7), 60], ["GnatsCar", P(9.0, -12.4, 1.7), Vector3(0.8, 0.4, 0.6), 34], ["FliesKitchen", P(3.2, 4.6, 1.5), Vector3(0.9, 0.4, 0.7), 14]]: var p := parts(g, b[0], b[1], b[2], b[3], 5.0, soft(Color(0.03, 0.03, 0.025, 0.9), false, 0.008), Vector3.UP, 180, 0.15, 0.5, Vector3.ZERO, 3.0, 16.0); (p.process_material as ParticleProcessMaterial).turbulence_influence_max = 0.5

# ---- sound --------------------------------------------------------------------------------------------
func snd(par: Node, nm: String, file: String, pos: Variant, db: float, bus: String, dist := 20.0, unit := 2.0, auto := true) -> Node:
	var a: Node
	if pos == null: a = AudioStreamPlayer.new()
	else: a = AudioStreamPlayer3D.new(); a.position = pos; a.max_distance = dist; a.unit_size = unit; a.attenuation_filter_cutoff_hz = 9000.0
	a.name = nm; a.stream = load("res://audio/%s.ogg" % file); a.volume_db = db; a.bus = bus; a.autoplay = auto; par.add_child(a, true); return a

func rnd(files: Array) -> AudioStreamRandomizer:
	var r := AudioStreamRandomizer.new()
	for f in files: r.add_stream(-1, load("res://audio/%s.ogg" % f))
	return r

func _audio() -> void:
	var g := grp("Atmosphere"); g.set_script(load("res://scripts/atmosphere.gd")); var rooms: Array[AABB] = []
	for r in [[-9.0, -6.0, 7.0, 6.0, 0.0], [7.0, -7.4, 13.4, 1.5, -0.3]]: rooms.append(AABB(Vector3(r[0], r[4] - 0.1, -r[3]), Vector3(r[2] - r[0], 2.9, r[3] - r[1])))
	g.set("rooms", rooms); g.set("shutter", world.get_node("House/LooseShutter"))
	snd(g, "Wind", "wind", null, -12, "Exterior"); snd(g, "Room", "room", null, -14, "Interior")
	var F := P(lay.fountain[0], lay.fountain[1], 0.3); snd(g, "Fountain", "fountain", F, 2, "Exterior", 34, 3.2); snd(g, "Spring", "fountain", P(-11.8, 22.9, 0.9), -11, "Exterior", 9, 1.2).pitch_scale = 1.45
	for l in [P(15.6, -13.2, 7), P(-9.8, -14.2, 7), P(-11.2, 13.6, 7), P(6.5, 21.5, 7)]: snd(g, "Leaves", "leaves", l, -4, "Exterior", 30, 5.0)
	for c in [P(16, 6, 0), P(-14, 10, 0), P(-6, -18, 0)]: snd(g, "Crickets", "crickets", c, -12, "Exterior", 22, 3.0)
	snd(g, "Flies", "flies", P(3.2, 4.6, 1.4), -16, "Effects", 7, 1.0); snd(g, "ShutterBang", "shutter", P(1.7, -6.2, 1.4), -4, "Effects", 26, 3.0, false)
	for s in [["Birds", ["bird_0", "bird_1", "bird_2"], P(-9, 16, 8), 13.0, 9.0, -6, "Exterior", 60, 9.0], ["BirdsFar", ["bird_3", "bird_4", "bird_5"], P(14, -16, 8), 19.0, 11.0, -8, "Exterior", 60, 9.0], ["Creaks", ["creak_0", "creak_1", "creak_2", "creak_3", "creak_4"], P(-2, 0, 2.6), 17.0, 5.0, -8, "Effects", 16, 2.5], ["DripMaster", ["drip"], P(-7.3, 4.0, 0.2), 3.2, 0.0, -10, "Effects", 9, 1.2], ["DripBath", ["drip"], P(0.9, 5.5, 0.3), 5.5, 0.0, -9, "Effects", 9, 1.2]]:
		var a := snd(g, s[0], "drip", s[2], s[5], s[6], s[7], s[8], false); a.stream = rnd(s[1]); a.set_meta("every", s[3]); if s[4] > 0.0: a.set_meta("wander", s[4]); a.set_meta("home", s[2])

func _player() -> void:
	var p := CharacterBody3D.new(); p.name = "Player"; p.set_script(load("res://scripts/player.gd")); p.add_to_group("player", true); world.add_child(p); p.position = P(1.6, -20.2, -0.35); p.rotation.y = deg_to_rad(8); p.floor_snap_length = 0.3; p.floor_max_angle = deg_to_rad(50)
	var s := CollisionShape3D.new(); s.name = "Shape"; var c := CapsuleShape3D.new(); c.radius = 0.24; c.height = 1.74; s.shape = c; s.position.y = 0.87; p.add_child(s)
	var h := Node3D.new(); h.name = "Head"; h.position.y = 1.63; p.add_child(h); var cam := Camera3D.new(); cam.name = "Camera"; cam.fov = 72; cam.near = 0.05; cam.far = 400; cam.current = true; cam.attributes = CameraAttributesPractical.new(); h.add_child(cam)
	var l := SpotLight3D.new(); l.name = "Flashlight"; l.position = Vector3(0.18, -0.16, -0.05); l.spot_range = 17; l.spot_angle = 27; l.spot_angle_attenuation = 1.2; l.spot_attenuation = 1.1; l.light_energy = 5.0; l.light_color = Color(1, 0.90, 0.74); l.light_size = 0.03; l.shadow_enabled = true; l.light_volumetric_fog_energy = 0.7; l.visible = false; cam.add_child(l)
	var sc := ShapeCast3D.new(); sc.name = "Ceiling"; var sp := SphereShape3D.new(); sp.radius = 0.22; sc.shape = sp; sc.position.y = 0.75; sc.target_position = Vector3(0, 0.76, 0); sc.enabled = false; p.add_child(sc)
	var st := AudioStreamPlayer3D.new(); st.name = "Steps"; st.bus = "Effects"; st.max_polyphony = 3; st.position.y = 0.1; p.add_child(st); var k := AudioStreamPlayer.new(); k.name = "Click"; k.stream = load("res://audio/click.ogg"); k.volume_db = -10; k.bus = "Effects"; p.add_child(k)
