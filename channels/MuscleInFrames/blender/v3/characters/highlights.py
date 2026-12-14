"""Illustrative muscle regions in V3 rest space, independent of camera or pose."""


def regions(move, obj):
    name = obj.data.name.split(".")[0]
    if move == "squat":
        if name == "Waist":
            return [
                ((-0.134, 0.092, 0.936), (0.126, 0.143, 0.119)),
                ((-0.134, -0.092, 0.936), (0.126, 0.143, 0.119)),
            ]
        if name == "Leg":
            return [
                ((0.087, 0.14, 0.726), (0.11, 0.115, 0.161)),
                ((-0.112, 0.141, 0.894), (0.105, 0.136, 0.127)),
            ]
    if name == "Upper arm":
        if move == "lateral":
            return [((0.023, 0.274, 1.448), (0.116, 0.097, 0.106))]
        if move == "press":
            return [
                ((0.055, 0.242, 1.462), (0.116, 0.119, 0.103)),
                ((-0.028, 0.296, 1.281), (0.089, 0.078, 0.099)),
            ]
    return []


def apply_regions(scene, move, half):
    # Store coordinates on the mesh so subdivision and skeletal deformation
    # carry the masks with them. Each side gets a private material.
    count = 0
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        zones = regions(move, obj)
        if not zones:
            continue
        count += 1
        data = obj.data
        attr = data.attributes.new("V3_rest", "FLOAT_VECTOR", "POINT")
        for v in data.vertices:
            x, y, z = v.co
            attr.data[v.index].vector = (x, y if data.name.startswith("Waist") else abs(y), z)
        mat = data.materials[0].copy()
        mat.name = "Focus " + move + " " + obj.name
        data.materials[0] = mat
        tree = mat.node_tree
        nodes = tree.nodes
        link = tree.links.new
        rest = nodes.new("ShaderNodeAttribute")
        rest.attribute_name = "V3_rest"
        rest.location = (-1250, 450)
        masks = []
        for i, (center, radii) in enumerate(zones):
            socket = rest.outputs["Vector"]
            for j, (op, vec) in enumerate(
                [("SUBTRACT", center), ("MULTIPLY", tuple(1 / r for r in radii)), ("LENGTH", None)]
            ):
                node = nodes.new("ShaderNodeVectorMath")
                node.operation = op
                node.location = (-1020 + 190 * j, 500 - i * 330)
                link(socket, node.inputs[0])
                if vec:
                    node.inputs[1].default_value = vec
                socket = node.outputs["Value" if op == "LENGTH" else "Vector"]
            fade = nodes.new("ShaderNodeMapRange")
            fade.interpolation_type = "SMOOTHSTEP"
            fade.location = (-450, 500 - i * 330)
            link(socket, fade.inputs[0])
            for index, value in enumerate((0.76, 1.06, 1.0, 0.0), 1):
                fade.inputs[index].default_value = value
            masks.append(fade.outputs[0])
        mask = masks[0]
        if len(masks) > 1:
            combine = nodes.new("ShaderNodeMath")
            combine.operation = "MAXIMUM"
            combine.location = (-240, 450)
            link(mask, combine.inputs[0])
            link(masks[1], combine.inputs[1])
            mask = combine.outputs[0]
        accent = nodes.new("ShaderNodeBsdfPrincipled")
        accent.location = (0, 850)
        accent.inputs["Base Color"].default_value = (1, 0.053, 0.012, 1)
        accent.inputs["Emission Color"].default_value = (1, 0.035, 0.004, 1)
        glow = accent.inputs["Emission Strength"]
        for k, value in [(0, 0.05), (half, 0.54), (2 * half, 0.05)]:
            glow.default_value = value
            glow.keyframe_insert("default_value", frame=k)
        mix = nodes.new("ShaderNodeMixShader")
        mix.location = (410, 400)
        link(mask, mix.inputs[0])
        link(nodes["Principled BSDF"].outputs[0], mix.inputs[1])
        link(accent.outputs[0], mix.inputs[2])
        output = nodes["Material Output"]
        output.location = (640, 400)
        link(mix.outputs[0], output.inputs[0])
    if count != (3 if move == "squat" else 2):
        raise RuntimeError(f"Unexpected V3 geometry for {move}: {count} regions")
