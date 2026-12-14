from math import cos, pi, sin

import bpy
from mathutils import Vector


def character(male):
    sc = bpy.context.scene

    def mat(name, rgb, rough=0.48, metal=0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metal
        return m

    skin = mat("Bronze", (0.53, 0.171, 0.079))
    hair = mat("Espresso", (0.026, 0.009, 0.014), 0.39)
    black = mat("Iris", (0.008, 0.003, 0.006), 0.21)
    teal = mat("Jade", (0.006, 0.32, 0.269))
    ink = mat("Midnight", (0.009, 0.033, 0.061))
    lime = mat("Ice", (0.19, 0.88, 0.69))
    coral = mat("Tangerine", (0.99, 0.12, 0.018))
    cream = mat("Ivory", (0.96, 0.847, 0.71))
    steel = mat("Knurled steel", (0.45, 0.53, 0.58), 0.26, 0.79)
    rubber = mat("Graphite", (0.018, 0.024, 0.036), 0.37)
    muscle = mat("Flex", (1, 0.042, 0.005))
    lip = mat("Lip", (0.26, 0.033, 0.021))
    parent = None

    def finish(o, m):
        if segment:
            o["segment"] = segment
        o.data.materials.append(m)
        o.parent = parent
        for f in o.data.polygons:
            f.use_smooth = True
        return o

    def oval(pos, scale, m, tilt=0):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, location=pos)
        o = bpy.context.object
        o.scale = scale
        o.rotation_euler.y = tilt
        return finish(o, m)

    def tube(a, b, r, m):
        v = Vector(b) - Vector(a)
        o = oval((Vector(a) + Vector(b)) * 0.5, (r, r, v.length / 2 + r), m)
        o.rotation_euler = v.to_track_quat("Z", "Y").to_euler()
        return o

    def loft(name, rings, m):
        verts, faces = [], []
        n = 32
        for j, (z, x, y, rx, ry) in enumerate(rings):
            for i in range(n):
                t = i * 2 * pi / n
                verts.append((x + rx * cos(t), y + ry * sin(t), z))
                if j:
                    a = (j - 1) * n + i
                    b = (j - 1) * n + (i + 1) % n
                    faces.append((a, b, b + n, a + n))
        faces.extend([tuple(reversed(range(n))), tuple(range(len(verts) - n, len(verts)))])
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        o = bpy.data.objects.new(name, mesh)
        sc.collection.objects.link(o)
        o.modifiers.new("Smooth", "SUBSURF").render_levels = 2
        return finish(o, m)

    def disk(pos, r, w, m):
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=64, radius=r, depth=w, location=pos, rotation=(pi / 2, 0, 0)
        )
        o = finish(bpy.context.object, m)
        bevel = o.modifiers.new("Chamfer", "BEVEL")
        bevel.width = min(0.005, w * 0.24)
        bevel.segments = 4
        o.modifiers.new("Normals", "WEIGHTED_NORMAL")
        return o

    for side in [-1, 1]:
        y = side * 0.154
        suffix = ".R" if side < 0 else ".L"
        segment = "thigh" + suffix
        loft(
            "Leg",
            [
                (0.109, 0, y, 0.033, 0.035),
                (0.18, 0, y, 0.038, 0.039),
                (0.35, -0.004, 0.94 * y, 0.071, 0.061),
                (0.405, 0.009, 0.93 * y, 0.067, 0.062),
                (0.487, 0.039, 0.89 * y, 0.054, 0.056),
                (0.52, 0.037, 0.88 * y, 0.067, 0.062),
                (0.62, 0.028, 0.84 * y, 0.08, 0.075),
                (0.755, 0.001, 0.79 * y, 0.112, 0.095),
                (0.88, -0.033, 0.68 * y, 0.125, 0.11),
                (0.98, -0.027, 0.61 * y, 0.113, 0.099),
            ],
            ink,
        )
        segment = "foot" + suffix
        oval((0.044, y, 0.036), (0.147, 0.069, 0.045), cream)
        oval((0.039, y, 0.073), (0.139, 0.068, 0.058), coral, -0.17)
        oval((-0.016, y, 0.113), (0.068, 0.063, 0.056), coral)
        tube((-0.024, y * 1.41, 0.076), (0.071, y * 1.41, 0.091), 0.008, cream)
        for i in range(3):
            tube(
                (0.04 + i * 0.019, y - 0.037, 0.134 - i * 0.006),
                (0.04 + i * 0.019, y + 0.037, 0.134 - i * 0.006),
                0.005,
                cream,
            )
        segment = "shin" + suffix
        oval((0, y, 0.17), (0.041, 0.045, 0.055), cream)
        oval((0, y, 0.195), (0.042, 0.046, 0.009), teal)

    segment = "pelvis"
    loft(
        "Waist",
        [
            (0.82, -0.036, 0, 0.098, 0.159),
            (0.918, -0.028, 0, 0.15, 0.212),
            (1.01, -0.006, 0, 0.131, 0.19),
            (1.112, 0, 0, 0.116, 0.147),
        ],
        ink,
    )
    loft(
        "Belt",
        [
            (1.028, -0.004, 0, 0.139, 0.191),
            (1.044, -0.004, 0, 0.139, 0.19),
            (1.102, 0, 0, 0.128, 0.17),
            (1.111, 0, 0, 0.126, 0.168),
        ],
        ink,
    )
    segment = "spine"
    if male:
        loft(
            "Singlet",
            [
                (1.022, 0, 0, 0.154, 0.205),
                (1.081, 0, 0, 0.151, 0.199),
                (1.21, 0.002, 0, 0.143, 0.187),
                (1.39, 0.009, 0, 0.186, 0.234),
                (1.476, 0.009, 0, 0.166, 0.242),
                (1.532, 0, 0, 0.121, 0.211),
                (1.555, 0, 0, 0.1, 0.085),
            ],
            teal,
        )
        loft(
            "Hem",
            [(1.023, 0, 0, 0.156, 0.207), (1.044, 0, 0, 0.156, 0.206), (1.052, 0, 0, 0.154, 0.204)],
            lime,
        )
    else:
        loft(
            "Core",
            [
                (1.031, 0, 0, 0.123, 0.155),
                (1.15, 0, 0, 0.109, 0.137),
                (1.27, 0, 0, 0.137, 0.166),
                (1.39, 0, 0, 0.124, 0.16),
            ],
            skin,
        )
        loft(
            "Top",
            [
                (1.225, 0, 0, 0.14, 0.167),
                (1.255, 0.002, 0, 0.142, 0.17),
                (1.361, 0.038, 0, 0.179, 0.195),
                (1.42, 0.022, 0, 0.158, 0.2),
                (1.505, 0, 0, 0.113, 0.226),
                (1.544, 0, 0, 0.093, 0.149),
                (1.555, 0, 0, 0.08, 0.077),
            ],
            teal,
        )
        loft(
            "Trim",
            [
                (1.222, 0, 0, 0.141, 0.169),
                (1.231, 0, 0, 0.143, 0.17),
                (1.245, 0.003, 0, 0.144, 0.171),
            ],
            lime,
        )
    segment = "neck"
    tube((0, 0, 1.51), (0.015, 0, 1.665), 0.073, skin)
    segment = "head"
    # Face, hair and headband
    loft(
        "Face",
        [
            (1.598, 0.079, 0, 0.042, 0.043),
            (1.63, 0.045, 0, 0.099, 0.103),
            (1.718, 0.023, 0, 0.145, 0.14),
            (1.808, 0.019, 0, 0.145, 0.147),
            (1.914, 0.005, 0, 0.096, 0.097),
            (1.924, 0, 0, 0.04, 0.05),
        ],
        skin,
    )
    oval((-0.042, 0, 1.799), (0.173, 0.163, 0.17), hair, -0.28)
    if male:
        oval((0.044, 0, 1.902), (0.137, 0.155, 0.077), hair, 0.13)
        oval((0.12, 0, 1.917), (0.079, 0.133, 0.061), hair, -0.3)
        loft(
            "Beard",
            [
                (1.58, 0.075, 0, 0.049, 0.048),
                (1.613, 0.061, 0, 0.094, 0.108),
                (1.662, 0.046, 0, 0.116, 0.135),
                (1.693, 0.034, 0, 0.083, 0.122),
            ],
            hair,
        )
    else:
        oval((-0.115, 0, 1.923), (0.09, 0.092, 0.057), teal, -0.7)
        oval((-0.159, 0, 1.972), (0.104, 0.109, 0.103), hair)
    oval((0.161, 0, 1.715), (0.021, 0.017, 0.024), skin)
    for s in [-1, 1]:
        oval((0.019, s * 0.137, 1.717), (0.028, 0.021, 0.039), skin)
        if not male:
            oval((0.02, s * 0.15, 1.688), (0.012, 0.012, 0.012), lime)
        oval((0.149, s * 0.055, 1.745), (0.012, 0.017, 0.025), black)
        oval((0.159, s * 0.059, 1.756), (0.004, 0.005, 0.006), cream)
        tube((0.154, s * 0.034, 1.788), (0.137, s * 0.082, 1.786), 0.006, hair)
        tube((0.154, 0, 1.67), (0.151, s * 0.029, 1.678), 0.004, lip)
        if male:
            tube((0.055, s * 0.122, 1.667), (0.05, s * 0.14, 1.808), 0.019, hair)
        else:
            tube((0.024, s * 0.144, 1.755), (0.104, s * 0.091, 1.847), 0.017, hair)

    for s in [-1, 1]:
        segment = "upper_arm.R" if s < 0 else "upper_arm.L"
        loft(
            "Upper arm",
            [
                (1.088, 0.044, s * 0.281, 0.026, 0.03),
                (1.114, 0.044, s * 0.28, 0.05, 0.05),
                (1.177, 0.039, s * 0.27, 0.045, 0.045),
                (1.303, 0.008, s * 0.25, 0.069, 0.061),
                (1.383, 0.003, s * 0.24, 0.071 if male else 0.062, 0.063 if male else 0.059),
                (1.46, 0, s * 0.207, 0.106 if male else 0.093, 0.102 if male else 0.083),
                (1.538, 0, s * 0.195, 0.051, 0.056),
                (1.546, 0, s * 0.19, 0.017, 0.018),
            ],
            skin,
        )
    oval((0.05, 0.247, 1.307), (0.041, 0.05, 0.117), skin, -0.11)
    segment = "upper_arm.R"
    bulge = oval((0.054, -0.264, 1.299), (0.045, 0.054, 0.118), muscle, -0.14)
    segment = "forearm.L"
    tube((0.044, 0.28, 1.128), (0.09, 0.276, 0.835), 0.046, skin)
    segment = "hand.L"
    oval((0.096, 0.274, 0.772), (0.039, 0.042, 0.076), skin)
    tube((0.121, 0.255, 0.806), (0.135, 0.249, 0.757), 0.016, skin)
    for i in range(4):
        tube(
            (0.07 + i * 0.016, 0.26, 0.756),
            (0.077 + i * 0.015, 0.263, 0.697 + 0.004 * abs(i - 2)),
            0.011,
            skin,
        )
    bpy.ops.object.empty_add(location=(0.044, -0.28, 1.128))
    pivot = parent = bpy.context.object
    pivot.name = "Elbow"
    segment = "forearm.R"
    loft(
        "Forearm",
        [
            (-0.354, 0, 0, 0.03, 0.032),
            (-0.272, 0, 0, 0.034, 0.036),
            (-0.17, 0.003, 0, 0.047, 0.048),
            (-0.094, 0.008, 0, 0.059, 0.054),
            (-0.023, 0, 0, 0.046, 0.048),
            (0.026, 0, 0, 0.042, 0.038),
            (0.04, 0, 0, 0.018, 0.02),
        ],
        skin,
    )
    for z, m in [(-0.264, teal), (-0.28, lime), (-0.294, teal)]:
        oval((0, 0, z), (0.042, 0.043, 0.015), m)
    segment = "hand.R"
    oval((-0.021, 0, -0.364), (0.026, 0.05, 0.055), skin)
    segment = "grip.R"
    disk((0, 0, -0.38), 0.017, 0.302, steel)
    segment = "hand.R"
    for i in range(4):
        y = (i - 1.5) * 0.024
        tube((-0.028, y, -0.378), (-0.015, y, -0.412), 0.012, skin)
        tube((-0.015, y, -0.412), (0.019, y, -0.411), 0.012, skin)
        tube((0.019, y, -0.411), (0.03, y, -0.37), 0.012, skin)
    tube((0.0, -0.034, -0.337), (0.033, -0.039, -0.36), 0.019, skin)
    tube((0.033, -0.039, -0.36), (0.046, -0.009, -0.389), 0.014, skin)
    segment = "grip.R"
    for s in [-1, 1]:
        for y, r, w, m in [
            (0.082, 0.036, 0.014, steel),
            (0.112, 0.084, 0.049, rubber),
            (0.112, 0.085, 0.007, teal),
            (0.137, 0.068, 0.008, ink),
            (0.142, 0.047, 0.006, coral),
            (0.147, 0.022, 0.008, steel),
        ]:
            disk((0, s * y, -0.38), r, w, m)
    parent = segment = None

    return pivot, bulge, muscle
