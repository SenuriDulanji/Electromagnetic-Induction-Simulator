def create_field_line(magnet, angle, radius=2.0, thickness=0.02):
    # Magnet origin
    cx, cy, cz = magnet.location

    curve_data = bpy.data.curves.new(f"field_curve_{angle}", type='CURVE')
    curve_data.dimensions = '3D'

    polyline = curve_data.splines.new('POLY')
    polyline.points.add(32)

    for i, t in enumerate([j * 0.2 for j in range(33)]):
        x = cx + radius * math.cos(angle) * math.cos(t)
        y = cy + radius * math.sin(angle) * math.cos(t)
        z = cz + radius * math.sin(t)
        polyline.points[i].co = (x, y, z, 1)

    curve_obj = bpy.data.objects.new(f"field_line_{angle}", curve_data)
    bpy.context.collection.objects.link(curve_obj)

    # Thickness
    curve_data.bevel_depth = thickness
    curve_data.bevel_resolution = 3

    # Emission material
    mat = bpy.data.materials.get("FieldLineMat")
    if not mat:
        mat = bpy.data.materials.new("FieldLineMat")
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        for n in nodes: 
            nodes.remove(n)
        output = nodes.new("ShaderNodeOutputMaterial")
        emission = nodes.new("ShaderNodeEmission")
        emission.inputs["Color"].default_value = (0.1, 0.6, 1, 1)  # cyan glow
        emission.inputs["Strength"].default_value = 10
        mat.node_tree.links.new(emission.outputs[0], output.inputs[0])

    curve_obj.data.materials.append(mat)

    return curve_obj

magnet = bpy.data.objects["Magnet"]  # use your magnet name
for i in range(12):
    angle = (i / 12) * 2 * math.pi
    create_field_line(magnet, angle, radius=magnet.dimensions.x * 0.7, thickness=0.05)
