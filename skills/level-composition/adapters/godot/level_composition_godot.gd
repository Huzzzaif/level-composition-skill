@tool
extends EditorScript
## Godot 4.2+ adapter for the level-composition audit (uses the EditorInterface
## singleton). NOT YET RUN OR PARSED BY GODOT.
##
## Open this file in the Script Editor, set MODE and the paths below, then
## File > Run (Ctrl+Shift+X). It works on the scene open in the editor.
##
## Tags are node metadata (Inspector > Add Metadata), all prefixed with lc_:
##   lc_role       "hero", "axis", "layout" or "arrival"
##   lc_pair       mirror pair id          lc_row    row id
##   lc_level      height group id         lc_free   bool, skip snapping
##   lc_grid       bool, false = no grid   lc_asymmetric  reason text
##   lc_interact   bool                    lc_anchor bool, pair reference
##   lc_ring       ring id; the centre node has lc_role "ring", the same lc_ring
##                 and optional lc_ring_radius, lc_ring_count, lc_ring_facing,
##                 lc_ring_phase, lc_ring_align
##   lc_floor      floor id; a floor is a node with lc_role "floor" and the same id
##   lc_subaxis    node path (as exported) of a node with lc_role "subaxis"
##   lc_on         node path of the support; the support has lc_top (float);
##                 lc_align true keeps the object square to it
## The node with lc_role "layout" is the axis origin; its forward (-Z) is the
## axis direction. Optional lc_grid (float) and lc_rotation_step on it.

const MODE := "export"            # "export" or "apply"
const EXPORT_PATH := "res://level_layout.json"
const APPLY_PATH := "res://level_layout.fixed.json"

const TAG_KEYS := ["role", "pair", "row", "level", "free", "grid", "asymmetric",
		"interact", "anchor", "free_rotation", "mirror_yaw",
		"ring", "ring_radius", "ring_count", "ring_facing", "ring_phase",
		"ring_align", "floor", "subaxis", "on", "top", "align"]


func _run() -> void:
	var root := EditorInterface.get_edited_scene_root()
	if root == null:
		push_error("level-composition: open a scene first")
		return
	if MODE == "export":
		_export(root, EXPORT_PATH)
	else:
		_apply(root, APPLY_PATH)


func _tags(node: Node) -> Dictionary:
	var tags := {}
	for key in TAG_KEYS:
		if node.has_meta("lc_" + key):
			tags[key] = node.get_meta("lc_" + key)
	return tags


func _vec(v: Vector3) -> Array:
	return [snappedf(v.x, 0.000001), snappedf(v.y, 0.000001), snappedf(v.z, 0.000001)]


func _bounds(node: Node3D) -> Dictionary:
	var box := AABB()
	var first := true
	var stack: Array = [node]
	while not stack.is_empty():
		var n = stack.pop_back()
		if n is VisualInstance3D:
			var b: AABB = n.global_transform * n.get_aabb()
			box = b if first else box.merge(b)
			first = false
		stack.append_array(n.get_children())
	if first:
		box = AABB(node.global_position, Vector3.ZERO)
	return {"min": _vec(box.position), "max": _vec(box.end)}


func _collect(node: Node, out: Array) -> void:
	if node is Node3D and not _tags(node).is_empty():
		out.append(node)
	for child in node.get_children():
		_collect(child, out)


func _export(root: Node, path: String) -> void:
	var nodes: Array = []
	_collect(root, nodes)
	var doc := {"format": "level-composition/1", "frame": "godot", "unit": "m",
			"source": root.scene_file_path.get_file(), "objects": []}
	for n in nodes:
		var tags := _tags(n)
		var fwd: Vector3 = -n.global_transform.basis.z
		if tags.get("role", "") == "layout":
			doc["layout"] = {"origin": _vec(n.global_position), "forward": _vec(fwd),
					"grid": float(n.get_meta("lc_grid", 0.25)),
					"rotation_step": float(n.get_meta("lc_rotation_step", 15.0))}
			continue
		if tags.get("role", "") == "arrival":
			doc["arrival"] = {"position": _vec(n.global_position), "forward": _vec(fwd)}
			continue
		doc["objects"].append({
			"id": str(root.get_path_to(n)),
			"name": str(n.name),
			"position": _vec(n.global_position),
			"rotation": _vec(n.global_rotation_degrees),
			"scale": _vec(n.global_transform.basis.get_scale()),
			"bounds": _bounds(n),
			"tags": tags,
		})
	var f := FileAccess.open(path, FileAccess.WRITE)
	f.store_string(JSON.stringify(doc, "  "))
	f.close()
	print("level-composition: exported %d objects to %s" % [doc["objects"].size(), path])


func _apply(root: Node, path: String) -> void:
	var text := FileAccess.get_file_as_string(path)
	var doc = JSON.parse_string(text)
	if typeof(doc) != TYPE_DICTIONARY or doc.get("frame", "") != "godot":
		push_error("level-composition: %s is not a Godot layout file" % path)
		return
	var applied := 0
	var found := []
	for o in doc.get("objects", []):
		var n = root.get_node_or_null(NodePath(o["id"]))
		if n == null or not (n is Node3D):
			push_warning("level-composition: not found: %s" % o["id"])
			continue
		found.append([n, o])
	# parents first: moving a parent moves its children, so a child set
	# before its parent would be moved twice
	found.sort_custom(func(x, y): return _depth(x[0]) < _depth(y[0]))
	for pair in found:
		var n = pair[0]
		var o = pair[1]
		var p: Array = o["position"]
		var r: Array = o["rotation"]
		n.global_position = Vector3(p[0], p[1], p[2])
		n.global_rotation_degrees = Vector3(r[0], r[1], r[2])
		applied += 1
	print("level-composition: applied %d objects from %s (save the scene to keep it)" % [applied, path])


func _depth(n: Node) -> int:
	var d := 0
	while n.get_parent() != null:
		n = n.get_parent()
		d += 1
	return d
