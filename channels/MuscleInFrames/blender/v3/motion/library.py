"""Additional V3 review actions. Model-space angles, metres, and two-link reach."""
from math import acos, asin, atan2, cos, degrees, hypot, sin, pi, sqrt, radians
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
GROUP.update(forward_step="legs", chest_open="chest", heel_touch="core",
             floor_crunch="core", bridge_march="glute", goblet_squat="legs",
             shrug="back", cross_hammer="biceps", lateral_front="shoulder",
             seated_lateral="shoulder")
WEIGHTS = set("squeeze_press supported_row reverse_fly external_rotation concentration iso_curl overhead_extension lying_extension close_press suitcase_march".split())
SINGLE = set("supported_row external_rotation concentration overhead_extension suitcase_march".split())
SIDE = set("clamshell hip_abduction external_rotation".split())
SUPINE = set("squeeze_press lying_extension close_press dead_bug heel_slide pelvic_tilt".split())
KNEEL = set("donkey_kick fire_hydrant shoulder_tap".split())
SEAT = set("concentration seated_calf knee_extension sit_stand".split())
PRONE = {"prone_w", "prone_pull"}
CIRCLES = {"shoulder_circles", "hip_circles"}
ALTERNATE_LIB = {"lateral_lunge", "dead_bug", "heel_slide", "suitcase_march", "standing_cross", "shoulder_tap", "donkey_kick", "fire_hydrant"}
SPLIT_SIDES = {"hip_abduction", "side_plank", "suitcase_march", "single_calf"}
WEIGHTS.update(("goblet_squat","shrug","cross_hammer","lateral_front","seated_lateral"))
SINGLE.add("goblet_squat")
SUPINE.update(("heel_touch","floor_crunch","bridge_march"))
SEAT.add("seated_lateral")
ALTERNATE_LIB.update(("forward_step","heel_touch","bridge_march","cross_hammer"))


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
        lift = 0
        if m == "pelvic_tilt":
            tilt = min(1.0, t / .86)
            tilt = tilt * tilt * (3 - 2 * tilt)
            lift = .087 * tilt
        hip = V((0,0,.205 + lift))
        a, b = solve(.59,-.07 - lift)
        if m=="heel_touch":
            trunk,head=-75,-68
            a,b=solve(.36,-.07)
        elif m=="floor_crunch":
            trunk,head=-90+34*t,-90+43*t
            a,b=solve(.48,-.07)
        elif m=="bridge_march":
            hip.z=.345
            trunk,head=-108,-80
            a,b=solve(.47,.145-hip.z)
    elif m=="goblet_squat":
        a,b,trunk,head=-58*t,21*t,24*t,9*t
    elif m=="forward_step":
        hip=V((-.03+.107*t,0,.91-.054*t))
        trunk=5*t
    elif m in PRONE:
        trunk = 90
        head, a, b, foot = 88, 85, 95, 55
        hip = V((0,0,.165))
    elif m in SIDE:
        roll = 90 * (-lead if m == "hip_abduction" else 1)
        hip = V((0,0,.21 if m=="clamshell" else .237))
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
        a = -69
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
        # Keep the lower ankle fixed as the hips move down and back up.
        height = .485 - .125*t
        alpha = atan2(.154,.8) + acos((height-.115) / hypot(.154,.8))
        roll = -lead * degrees(alpha)
        hip = V((0,-lead*(.79-.80*sin(alpha)+.154*cos(alpha)),height))
        beta = acos((.426-height-.145*cos(alpha))/hypot(.385,.207)) - atan2(.207,.385)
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
    if m=="heel_touch":
        spine=Z(-lead*19*t)@spine
    if m=="side_plank":
        spine=X(-lead*degrees(beta))
    if m=="hip_abduction":
        spine=X(-lead*64)
    if m=="external_rotation":
        spine=X(77)
    if m=="pelvic_tilt":
        # Counter-rotate the spine to keep the shoulders on the mat.
        spine=Y(-98-6*tilt)
    pelvis = base @ Y(trunk + (10-19*tilt if m=="pelvic_tilt" else 0))
    root = rig.pose.bones["root"]
    root.location = root.bone.matrix_local.to_quaternion().inverted() @ (
        hip-V((0,0,.91))-pelvis@V((-.03,0,0)))
    root.keyframe_insert("location",frame=frame,group="root")
    joint("pelvis",pelvis)
    joint("spine",spine)
    neck = spine if m in {"side_plank","hip_abduction","heel_touch"} else base@Z(yaw)@Y(head)
    joint("neck",neck)
    joint("head",neck)

    for s, suffix in [(-1,".R"),(1,".L")]:
        right = s < 0
        thigh, shin, shoe = base@Y(a),base@Y(b),base@Y(foot)
        if m=="forward_step":
            # The stationary ankle stays fixed as the other foot steps out and back.
            travel=.37*t if s==lead else 0
            lift=.085*sin(pi*t) if s==lead else 0
            u,v=solve(travel-hip.x,.11+lift-hip.z)
            thigh,shin=Y(u),Y(v)
        if m=="bridge_march" and s==lead:
            thigh,shin,shoe=Y(a-56*t),Y(b-18*t),Y(-15*t)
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
            thigh=shin=shoe=base@X((41*t-10)*(-lead))
        if m=="external_rotation":
            if right:
                # Bend the supporting leg in the plane of the mat.
                thigh,shin,shoe=base@Y(-27),base@Y(52),base@Y(32)
            else:
                thigh=shin=shoe=base@X(-10)
        if m=="dead_bug":
            active = s == lead
            thigh,shin,shoe=Y(-161+85*t*active),Y(-85+7*t*active),Y(-67)
        if m=="seated_calf":
            shin=Y(b+5*t)
            shoe=Y(25*t)
            thigh=Y(a-9*t)
        if m=="side_plank" and s != lead:
            thigh=shin=shoe=base@X(lead*10)
        if m=="concentration":
            thigh=Z(26*s)@thigh
            shin=Z(20*s)@shin
            shoe=Z(20*s)
        joint("thigh"+suffix,thigh)
        joint("shin"+suffix,shin)
        joint("foot"+suffix,shoe)

        clav=spine
        if m=="shrug":
            clav=X(s*26*t)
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
        if m=="forward_step":
            arm,fore=Y(s*lead*23*t),Y(-62+s*lead*31*t)
        elif m=="chest_open":
            angle=radians(7+90*t)
            arm=upper((cos(angle),s*sin(angle),-.12))
            fore=lower((cos(angle-.23),s*sin(angle-.23),-.12))
        elif m=="heel_touch":
            # Sweep the near hand to the outside of the heel. Keep the
            # opposite arm outside the thigh as the ribcage moves away.
            reach=t*(1 if s==lead else -1)
            arm=upper((1,s*(.29-.34*reach),-.25))
            fore=lower((1,-s*(.07+.15*reach),-.16))
        elif m=="floor_crunch":
            arm=upper((.87,.13*s,.45))
            fore=lower((.82,-.18*s,.55-.35*t))
        elif m=="bridge_march":
            arm=upper((1,.17*s,-.21))
            fore=Y(-90)
        elif m=="goblet_squat":
            # Hands cradle the upper disc on opposite sides of its centre.
            wrist=Y(-139)@Z(90*s)
            end=V((.32,-.13*s,-.09))-wrist@V((0,0,-.059))
            p,q=links(end,V((0,.24*s,-1)),arm0.length)
            arm,fore=upper(p),lower(q)
        elif m=="shrug":
            arm=upper((.04,.26*s,-1))
            fore=Y(-5)@Z(90*s)
        elif m=="cross_hammer":
            u=t if s==lead else 0
            arm=upper((.14+.52*u,s*(.26-.5*u),-1))
            fore=Z(-s*71*u)@Y(-10-115*u)@Z(90*s)
        elif m in ("lateral_front","seated_lateral"):
            lift=t if m=="seated_lateral" else min(1,2*t)
            sweep=0 if m=="seated_lateral" else max(0,2*t-1)
            angle=radians(11+73*lift)
            plane=Z(-s*(8+76*sweep))
            arm=plane@upper((0,s*sin(angle),-cos(angle)))
            fore=plane@lower((.18,s*sin(angle),-cos(angle)))@Z(90*s)
        elif m in ("incline_pushup","knee_pushup","wall_extension"):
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
                arm=upper((-sin(radians(86*t)), -.16, -cos(radians(86*t))))
                fore=Y(-4-21*t)@Z(90*s)
            else:
                shoulder=hip+spine@V((.03,.207,.53))
                p,q=links(V((.435,.225,.683))-shoulder,V((-.7,.45,-.4)),arm0.length)
                arm,fore,wrist=upper(p),lower(q),Y(-90)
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
        elif m=="external_rotation":
            if right:
                # The lower arm lies along the mat, under the head.
                arm=upper((.22,-1,-.06))
                fore=lower((.42,-1,0))
            else:
                arm=upper((.04,1,-.30))
                fore=base@Z(65*t)@Y(-90)
        elif m=="hip_abduction":
            shoulder=hip+pelvis@V((.03,0,.145))+spine@V((0,.207*s,.385))
            if s==lead:
                # Rest the elbow on the mat, with the palm under the temple.
                arm=upper((.22,s,-.36))
                fore=lower((.04,-.36*s,1))
                wrist=lower((0,-s,.4))
            else:
                p,q=links(V((.34,-.40*s,.085))-shoulder,V((.5,.8*s,.1)),arm0.length)
                arm,fore,wrist=upper(p),lower(q),Y(-90)
        elif m in SIDE:
            if right:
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
            fore=Y(-12-82*t)
        elif m=="overhead_extension":
            if right:
                arm=Y(-172)
                fore=Y(-285+95*t)
        elif m=="sit_stand":
            arm,fore=Y(-72*(1-t)),Y(-86*(1-t))
        elif m in ("knee_extension","seated_calf"):
            arm,fore=Y(-11),Y(-53)
        elif m=="wall_sit":
            arm,fore=Y(-32),Y(-111)
        elif m in ("lateral_lunge","step_touch"):
            arm,fore=Y(-24-23*t),Y(-111)
        elif m in ("leg_curl","standing_extension"):
            arm,fore=Y(-40),Y(-74)
        elif m in ("ankle_rocks","single_calf"):
            shoulder=hip+pelvis@V((.03,0,.145))+spine@V((0,0,.405))+clav@V((0,.207*s,-.02))
            anchor=V((.46,.20*s,1.19)) if m=="single_calf" else V((.63,.20*s,1.155))
            p,q=links(anchor-shoulder,V((0,0,-1)),arm0.length)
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
                shoulder=hip+pelvis@V((.03,0,.145))+spine@V((0,.207*s,.385))
                p,q=links(V((.345,.57*s,.094))-shoulder,V((-1,0,-1)),arm0.length)
                arm,fore,wrist=upper(p),lower(q),Y(-90)
            else:
                arm=spine@X(4*s)
                fore=base@Y(-12)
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
        if m=="goblet_squat" and right:
            joint("grip.R",X(90))
            grip=rig.pose.bones["grip.R"]
            ref=grip.bone.matrix_local.to_quaternion()
            grip.location=ref.inverted()@wrist.inverted()@V((0,.077,-.112))
            grip.keyframe_insert("location",frame=frame,group="grip.R")


def animate(scene, rig, move, half, side="R"):
    end = half * (4 if move in ALTERNATE_LIB or move=="iso_curl" else 2)
    scene["isometric_hold"] = move=="iso_curl"
    scene.frame_start,scene.frame_end,scene.render.fps=0,end,24
    for i in range(end+1):
        phase=pi*i/half
        if move=="iso_curl":
            phase=pi*min(i,half,end-i)/half
        lead = -1 if i<2*half or i==end else 1
        if move in SPLIT_SIDES and move != "suitcase_march":
            lead = -1 if side == "R" else 1
            if move == "hip_abduction":
                lead = -lead  # name by moving leg, not supporting leg
        pose(rig,move,i,(1-cos(phase))/2,phase,lead)
    rig.animation_data.action.name="V3 "+move
    scene.frame_set(0)
