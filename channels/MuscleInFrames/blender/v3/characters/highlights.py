"""Illustrative muscle regions in V3 rest space, independent of camera or pose."""


def regions(move, obj):
    name = obj.data.name.split(".")[0]
    if move == "traps" and name in ("Singlet", "Top"):
        return [((-.09, .077, 1.457), (.101, .112, .09))]
    if move == "back_zone" and name in ("Singlet", "Top"):
        return [((-.116, .086, 1.383), (.099, .14, .16))]
    if move == "core_zone" and name in ("Core", "Singlet"):
        return [((.088, .085, 1.168), (.12, .14, .119))]
    if move == "hip_side" and name == "Waist":
        return [((-.072, .16, .955), (.15, .12, .105))]
    if move == "glute_zone" and name == "Waist":
        return [((-.112, y, .94), (.126, .145, .124)) for y in (-.11, .11)]
    if move == "legs_zone" and name == "Leg":
        return [((.083, .123, .735), (.106, .11, .155))]
    if move == "hamstring" and name == "Leg":
        return [((-.068, .12, .715), (.103, .1, .162))]
    move = {"chest_zone": "floor_press", "shoulder_zone": "lateral",
            "biceps_zone": "curl", "triceps_zone": "kickback",
            "calf_zone": "calf_raise", "mobility_zone": "lateral"}.get(move, move)
    if move in ("curl", "hammer") and name == "Upper arm":
        return [((.055, .258, 1.302), (.092, .084, .122))]
    if move == "hammer" and name == "Forearm":
        return [((.028, 0, -.116), (.06, .058, .097))]
    if move == "kickback" and name == "Upper arm":
        return [((-.044, .26, 1.289), (.077, .081, .134))]
    if move == "front_raise" and name == "Upper arm":
        return [((.061, .244, 1.448), (.096, .112, .117))]
    if move == "floor_press" and name in ("Singlet", "Top"):
        return [((.151, .087, 1.406), (.106, .119, .091))]
    if move in ("reverse_lunge", "rdl", "bird_dog") and name == "Waist":
        return [((-.134, y, .936), (.126, .143, .119)) for y in (-.092, .092)]
    if move == "rdl" and name == "Leg":
        return [((-.08, .117, .707), (.098, .103, .17))]
    if move in ("reverse_lunge", "march") and name == "Leg":
        return [((.083, .123, .755), (.11, .11, .143))]
    if move == "calf_raise" and name == "Leg":
        return [((-.042, .145, .332), (.084, .079, .123))]
    if move == "bird_dog" and name in ("Core", "Singlet"):
        return [((0, .146, 1.16), (.175, .104, .106))]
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
        steps = 4 if scene.frame_end == 4 * half else 2
        for step in range(steps + 1):
            hold = scene.get("isometric_hold", False) and 0 < step < steps
            glow.default_value = 0.54 if step % 2 or hold else 0.05
            glow.keyframe_insert("default_value", frame=step * half)
        mix = nodes.new("ShaderNodeMixShader")
        mix.location = (410, 400)
        link(mask, mix.inputs[0])
        link(nodes["Principled BSDF"].outputs[0], mix.inputs[1])
        link(accent.outputs[0], mix.inputs[2])
        output = nodes["Material Output"]
        output.location = (640, 400)
        link(mix.outputs[0], output.inputs[0])
    if not count or (move in ("squat", "lateral", "press") and count != (3 if move == "squat" else 2)):
        raise RuntimeError(f"Unexpected V3 geometry for {move}: {count} regions")
