"""Additional V3 review actions. Model-space angles, metres, and two-link reach."""
from math import asin, cos, degrees, sin, pi, sqrt, radians
from mathutils import Vector as V, Quaternion
from .batch10 import pitch as Y, legs, solve
from .phase6 import rot


def X(a):
    return rot("X", a)


def Z(a):
    return rot("Z", a)


GROUPS = {
    "chest": "incline_pushup knee_pushup squeeze_press palm_press",
    "back": "supported_row reverse_fly prone_w prone_pull wall_slide",
    "shoulder": "scaption external_rotation shoulder_tap",
    "biceps": "concentration self_curl iso_curl",
    "triceps": "overhead_extension lying_extension wall_extension close_press",
    "legs": "sit_stand lateral_lunge wall_sit knee_extension leg_curl",
    "glute": "clamshell hip_abduction donkey_kick fire_hydrant standing_extension",
    "core": "dead_bug knee_plank side_plank heel_slide pelvic_tilt suitcase_march standing_cross",
    "calf": "seated_calf single_calf",
    "mobility": "shoulder_circles step_touch hip_circles ankle_rocks thoracic_turn breathing",
}
GROUP = {m: g for g, items in GROUPS.items() for m in items.split()}
WEIGHTS = set("squeeze_press supported_row reverse_fly external_rotation concentration iso_curl overhead_extension lying_extension close_press suitcase_march".split())
SINGLE = set("supported_row external_rotation concentration overhead_extension suitcase_march".split())
SIDE = set("clamshell hip_abduction external_rotation".split())
SUPINE = set("squeeze_press lying_extension close_press dead_bug heel_slide pelvic_tilt".split())
KNEEL = set("donkey_kick fire_hydrant shoulder_tap".split())
SEAT = set("concentration seated_calf knee_extension sit_stand".split())
PRONE = {"prone_w", "prone_pull"}
CIRCLES = {"shoulder_circles", "hip_circles"}
ALTERNATE_LIB = {"lateral_lunge", "dead_bug", "heel_slide", "suitcase_march", "standing_cross", "single_calf", "shoulder_tap", "hip_abduction", "donkey_kick", "fire_hydrant", "side_plank"}


def links(end, bias, a=.343, b=.321):
    d = end.length
    if not .03 < d < a+b+.001:
        raise ValueError(f"reach {d:.3f} {end}")
    axis = end.normalized()
    pole = (bias - bias.dot(axis)*axis).normalized()
    x = (a*a-b*b+d*d)/(2*d)
    first = x*axis + sqrt(max(0,a*a-x*x))*pole
    return first, end-first


def pose(rig, m, frame, t, phase, lead=-1):
    rots = {"root": Quaternion()}

    def joint(name, q):
        bone = rig.pose.bones[name]
        ref = bone.bone.matrix_local.to_quaternion()
        local = ref.inverted() @ rots[bone.parent.name].inverted() @ q @ ref
        if bone.rotation_quaternion.dot(local) < 0:
            local.negate()
        bone.rotation_quaternion = local
        bone.keyframe_insert("rotation_quaternion", frame=frame, group=name)
        rots[name] = q

    a = b = trunk = head = roll = yaw = foot = 0
    hip = None
    shift = V((0,0,0))
    if m in SEAT:
        a, b = -77, 3
        if m == "sit_stand":
            a, b, trunk = -77*(1-t), 3+14*sin(pi*t)-3*t, 29*sin(pi*t)
        if m == "concentration":
            trunk = 33
    elif m in SUPINE:
        trunk = head = -90
        hip = V((0,0,.205))
        a, b = solve(.59,-.07)
    elif m in PRONE:
        trunk = 90
        head, a, b, foot = 88, 85, 95, 55
        hip = V((0,0,.165))
    elif m in SIDE:
        roll = 90 * (-lead if m == "hip_abduction" else 1)
        hip = V((0,0,.21))
        if m == "clamshell":
            a,b = -45,75
    elif m in KNEEL:
        trunk, head, a, b, foot = 63,71,9,100,86
        hip = V((0,0,.465))
    elif m in ("reverse_fly","supported_row"):
        trunk, a, b = 54,-28,9
    elif m == "wall_slide":
        a, b = -14, -8
    elif m == "wall_sit":
        a = -38-31*min(1,t*1.6)
        b = degrees(asin((legs(a,0).x-.41)/.4))
    elif m == "lateral_lunge":
        hip = V((-.03-.16*t,-.26*t*(-lead),.83-.20*t))
        trunk = 22*t
    elif m == "knee_pushup" or m == "knee_plank":
        ang = 55+20*t if m == "knee_pushup" else 67
        trunk = ang
        a, b, foot = ang+9, 111, 58
        hip = V((0,0,.09))-Y(a)@V((.067,0,-.4))
    elif m == "side_plank":
        roll = -90 * lead
        a,b = 0,68
        hip = V((0,0,.485))
    elif m in ("incline_pushup","wall_extension"):
        trunk = 33+16*t if m=="incline_pushup" else 12+12*t
        a = b = trunk
    elif m in ("single_calf","ankle_rocks"):
        if m=="single_calf":
            foot=27*t
            r=radians(foot)
            shift.z=.074*cos(r)+.044*sin(r)+sqrt((.147*sin(r))**2+(.045*cos(r))**2)-.119
            shift.x=.044*(1-cos(r))+.074*sin(r)
        else:
            a,b=-11*t,22*t
            trunk=14
    elif m == "hip_circles":
        shift=V((.072*sin(phase),.083*cos(phase),-.032))
    elif m=="thoracic_turn":
        yaw = -36+72*t
    elif m=="standing_cross":
        trunk,yaw=22*t,26*t*lead
    elif m=="step_touch":
        shift=V((0,-.25*t,-.04-.04*sin(pi*t)))
    elif m=="standing_extension":
        trunk=10
    if hip is None:
        hip = V((0,0,.11))-legs(a,b)+shift
    if not head:
        head=trunk*.85 if trunk>0 else trunk
    base = X(roll)
    spine = base @ Z(yaw) @ Y(trunk)
    if m=="side_plank":
        spine=X(-74*lead)
    if m=="pelvic_tilt":
        # Counter-rotate the spine to keep the shoulders on the mat.
        tilt = min(1.0, t / .78)
        tilt = tilt * tilt * (3 - 2 * tilt)
        spine=Y(-101+12*tilt)
    pelvis = base @ Y(trunk + (19-34*tilt if m=="pelvic_tilt" else 0))
    root = rig.pose.bones["root"]
    root.location = root.bone.matrix_local.to_quaternion().inverted() @ (
        hip-V((0,0,.91))-pelvis@V((-.03,0,0)))
    root.keyframe_insert("location",frame=frame,group="root")
    joint("pelvis",pelvis)
    joint("spine",spine)
    joint("neck",spine if m=="side_plank" else base@Z(yaw)@Y(head))
    joint("head",spine if m=="side_plank" else base@Z(yaw)@Y(head))

    for s, suffix in [(-1,".R"),(1,".L")]:
        right = s < 0
        thigh, shin, shoe = base@Y(a),base@Y(b),base@Y(foot)
        if m in ("lateral_lunge","hip_circles","step_touch"):
            y = s*(.4 if m=="lateral_lunge" else .154)
            if m=="step_touch":
                y-=.25*min(1,2*t) if right else .25*max(0,2*t-1)
            lift = .062*max(0,sin(2*pi*t)*(-s)) if m=="step_touch" else 0
            end = V((0,y,.11+lift))-hip-V((0,.105*s,0))
            u,v = links(end,V((1,.26*s,0)),.407,.402)
            thigh = V((.067,.032*s,-.4)).rotation_difference(u)
            shin = V((-.037,.017*s,-.4)).rotation_difference(v)
        if s == lead:
            if m=="heel_slide":
                v,w=solve(.52+.28*t,-.07)
                thigh,shin,shoe=Y(v),Y(w),Y(-36*t)
            if m in ("standing_cross","suitcase_march"):
                thigh,shin,shoe=Y(-63*t),Y(8*t),Y(5*t)
            if m=="donkey_kick":
                thigh,shin,shoe=Y(a+70*t),Y(b+70*t),Y(86+65*t)
            if m=="fire_hydrant":
                lift = X(57*t*s)
                thigh,shin,shoe=lift@thigh,lift@shin,lift@shoe
        else:
            if m=="single_calf":
                thigh,shin,shoe=Y(-13),Y(33),Y(27)
        if right:
            if m=="knee_extension":
                shin=shoe=Y(b-84*t)
            if m=="leg_curl":
                shin=shoe=Y(69*t)
            if m=="standing_extension":
                thigh=shin=shoe=Y(24*t)
        else:
            if m=="clamshell":
                direction=legs(a,b)
                q=X(-18)@Quaternion(direction.normalized(),radians(-45*t))
                thigh,shin,shoe=base@q@Y(a),base@q@Y(b),base@q
        if m=="hip_abduction" and s != lead:
            thigh=shin=shoe=base@X(38*t*(-lead))
        if m=="dead_bug":
            active = s == lead
            thigh,shin,shoe=Y(-161+85*t*active),Y(-85+7*t*active),Y(-67)
        if m=="seated_calf":
            shin=Y(b+5*t)
            shoe=Y(25*t)
            thigh=Y(a-9*t)
        if m=="side_plank":
            thigh=base@X(48*lead-8*s)
            shin=base@X(-6*s)@Y(b)
        if m=="concentration":
            thigh=Z(26*s)@thigh
            shin=Z(20*s)@shin
            shoe=Z(20*s)
        joint("thigh"+suffix,thigh)
        joint("shin"+suffix,shin)
        joint("foot"+suffix,shoe)

        clav=spine
        if m=="shoulder_circles":
            clav=X(s*19*sin(phase))@Z(-s*23*cos(phase))
        joint("clavicle"+suffix,clav)
        arm0=V((.044,.073*s,-.332))
        down=V((0,0,-1))
        def upper(target):
            return arm0.rotation_difference(V(target))
        def lower(target):
            return down.rotation_difference(V(target))
        arm,fore=Y(0),Y(-11)
        wrist=None
        if m in ("incline_pushup","knee_pushup","wall_extension"):
            shoulder=hip+pelvis@V((.03,0,.145))+spine@V((0,0,.405))+clav@V((0,.207*s,-.02))
            anchor={"incline_pushup":(1.235,.29*s,.91),"knee_pushup":(.91,.28*s,.042),
                    "wall_extension":(.864,.24*s,1.53)}[m]
            pole=V((-.7,.45*s,.54)) if m!="wall_extension" else V((0,0,-1))
            p,q=links(V(anchor)-shoulder,pole)
            arm,fore=upper(p),lower(q)
            wrist=Y(-175 if m=="wall_extension" else -90)
        elif m=="palm_press":
            p,q=links(V((.38-.16*t,-.169*s,-.1)),V((0,.9*s,-1)))
            arm,fore=upper(p),lower(q)
            wrist=Y(-176)
        elif m in ("squeeze_press","close_press","lying_extension"):
            if m=="lying_extension":
                arm=Y(-180)
                fore=Y(-265+85*t)
            elif m=="close_press":
                # Align to a fixed up-facing frame. Rotating down directly to
                # its antipode makes the handles snap at full extension.
                u = 1 - (1-t)**1.55
                up = V((0,0,1))
                direction = V((.99*(1-u),s*(.19-.48*u),-.22+1.22*u))
                arm = up.rotation_difference(direction) @ Y(-90) @ upper((1,0,0))
                fore = up.rotation_difference(V((-.05*(1-u),-.26*s*(1-u),1))) @ X(180) @ Z(90*s)
            else:
                arm=upper((.95*(1-t),.22*s-.53*s*t,.12+.88*t))
                fore=lower((0,-s*(.55*(1-t)+.09),1))@Z(90*s)
        elif m=="supported_row":
            if right:
                arm=Y(61*t)
                fore=Y(-3+4*t)@Z(90*s)
            else:
                arm,fore=Y(-9),Y(-18)
                wrist=Y(-85)
        elif m=="reverse_fly":
            arm=upper((-.12*t,s*(.18+.8*t),-1+.98*t))
            fore=lower((-.18,s*(.15+.65*t),-1+.55*t))@Z(-90*s)
        elif m=="prone_pull":
            arm=upper((1-1.6*t,s*(.39+.38*t),-.14))
            fore=lower((1,.12*s,.05))
        elif m=="prone_w":
            arm=upper((-.5,.82*s,-.35+.64*t))
            fore=lower((.9,.46*s,-.15+.62*t))
        elif m=="wall_slide":
            arm=upper((0,.95*s,-.4+1.39*t))
            fore=Y(-178)
        elif m=="scaption" or m=="breathing":
            angle=radians(12+(80 if m=="scaption" else 141)*t)
            v=(.48*sin(angle),.88*s*sin(angle),-cos(angle))
            arm,fore=upper(v),lower(v)
        elif m=="external_rotation" and not right:
            arm=base@Y(-5)
            fore=base@X(0)@Z(65*t)@Y(-90)
        elif m in SIDE:
            if s == (lead if m == "hip_abduction" else -1):
                arm=base@Y(-155)
                fore=base@Y(-208)
            else:
                arm=base@Y(-12)
                fore=base@Y(-61)
        elif m in KNEEL:
            arm=fore=Y(-3)
            wrist=Y(-88)
            if m=="shoulder_tap" and s==lead:
                arm=upper((.14,s*(.06-.48*t),-1+.42*t))
                fore=lower((.14,-s*(.84*sin(2.25*t)),-1+1.45*t))
                wrist=lower((.7*t+.8*(1-t),-s*.72*t,.08*t))
        elif m=="concentration":
            if right:
                arm=upper((-.12,.15,-1))
                fore=Y(-14-106*t)
            else:
                arm,fore=Y(-15),Y(-62)
        elif m=="self_curl":
            inward=V((.085,.095,-.33)).normalized()*arm0.length
            flex=Y(-46-66*t)
            if right:
                arm,fore=upper(inward),flex
            else:
                # The palm follows the inside of the forearm, clear of the fingers.
                end=V((0,-.414,0))+inward+flex@V((.071,0,-.279))+V((0,.083,0))
                p,q=links(end,V((0,1,-1)),arm0.length,.321)
                arm,fore=upper(p),lower(q)
                wrist=X(-90)
        elif m=="iso_curl":
            fore=Y(-20-75*t)
        elif m=="overhead_extension":
            if right:
                arm=Y(-172)
                fore=Y(-285+95*t)
        elif m=="sit_stand":
            arm,fore=Y(-72*(1-t)),Y(-86*(1-t))
        elif m in ("knee_extension","seated_calf"):
            arm,fore=Y(-11),Y(-53)
        elif m in ("lateral_lunge","wall_sit","step_touch"):
            arm,fore=Y(-24-23*t),Y(-111)
        elif m in ("leg_curl","standing_extension","single_calf"):
            arm,fore=Y(-40),Y(-74)
        elif m=="ankle_rocks":
            shoulder=hip+pelvis@V((.03,0,.145))+spine@V((0,0,.405))+clav@V((0,.207*s,-.02))
            p,q=links(V((.63,.20*s,1.155))-shoulder,V((0,0,-1)))
            arm,fore=upper(p),lower(q)
            wrist=Y(-90)
        elif m=="dead_bug":
            arm=fore=Y(-179-79*t*(s!=lead))
        elif m=="pelvic_tilt":
            arm,fore=upper((1,.08*s,-.33)),Y(-90)
        elif m=="heel_slide":
            arm,fore=Y(-80),Y(-93)
        elif m=="knee_plank":
            arm,fore=Y(-3),Y(-90)
        elif m=="side_plank":
            if s==lead:
                arm=upper((0,.09*s,-1))
                fore=Y(-90)
            else:
                arm=base@X(12*s)
                fore=base@Y(-28)
        elif m=="standing_cross":
            arm=spine@upper((.4,.74*s,.4-.7*t*(s!=lead)))
            fore=spine@lower((-.34,-.6*s,.87))
        elif m=="suitcase_march":
            fore=Y(-5)@Z(90*s)
        elif m in ("thoracic_turn","hip_circles"):
            arm=spine@upper((.2,.35*s,-1))
            fore=spine@lower((.45,-.75*s,.61))
        joint("upper_arm"+suffix,arm)
        joint("forearm"+suffix,fore)
        if wrist is not None:
            joint("hand"+suffix,wrist)


def animate(scene, rig, move, half):
    end = half * (4 if move in ALTERNATE_LIB else 2)
    scene.frame_start,scene.frame_end,scene.render.fps=0,end,24
    for i in range(end+1):
        phase=pi*i/half
        pose(rig,move,i,(1-cos(phase))/2,phase,-1 if i<2*half or i==end else 1)
    rig.animation_data.action.name="V3 "+move
    scene.frame_set(0)
