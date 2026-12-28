class_name ProjectileLayer
extends Node2D
## Draws many sprites of one rotation atlas with MultiMeshes (spec §11: no Node per bullet).
## One MultiMeshInstance2D per pre-rendered frame, each with a quad whose UVs cover that frame,
## so rotation always comes from the pre-rendered frames (style guide §10), never from the
## engine, and no custom shader is needed (works the same on every renderer).

var atlas: SpriteAtlas
var capacity := 0
var _layers: Array[MultiMeshInstance2D] = []
var _counts := PackedInt32Array()


func setup(a: SpriteAtlas, max_instances: int, alpha: float = 1.0) -> void:
	for l in _layers:
		l.queue_free()
	_layers.clear()
	atlas = a
	capacity = max_instances
	_counts.resize(SpriteAtlas.FRAMES)
	var s := float(a.frame_size) * a.unit
	var verts := PackedVector2Array([Vector2(-s / 2, -s / 2), Vector2(s / 2, -s / 2), Vector2(s / 2, s / 2), Vector2(-s / 2, s / 2)])
	for k in SpriteAtlas.FRAMES:
		var u0 := float(k) / SpriteAtlas.FRAMES
		var u1 := float(k + 1) / SpriteAtlas.FRAMES
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = verts
		arrays[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(u0, 0), Vector2(u1, 0), Vector2(u1, 1), Vector2(u0, 1)])
		arrays[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3])
		var quad := ArrayMesh.new()
		quad.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_2D
		mm.mesh = quad
		mm.instance_count = max_instances
		mm.visible_instance_count = 0
		var mmi := MultiMeshInstance2D.new()
		mmi.multimesh = mm
		mmi.texture = a.texture
		mmi.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		add_child(mmi)
		_layers.append(mmi)
	modulate = Color(1, 1, 1, alpha)


func begin() -> void:
	_counts.fill(0)


## Adds one sprite at a whole-pixel position with a whole-number scale (frames are even-sized,
## so the quad's corners land on game pixels).
func put(pos: Vector2, frame: int, scale_: int = 1) -> void:
	var n := _counts[frame]
	if n >= capacity:
		return
	_layers[frame].multimesh.set_instance_transform_2d(n, Transform2D(0.0, Vector2(scale_, scale_), 0.0, GameView.snap(pos)))
	_counts[frame] = n + 1


func finish() -> void:
	for k in _layers.size():
		_layers[k].multimesh.visible_instance_count = _counts[k]
