#version 330
uniform float lift;
uniform bool detail;
uniform vec2 size;
out vec4 color;
const vec3 skin=vec3(.69,.255,.128), hair=vec3(.033,.016,.026),
 navy=vec3(.021,.055,.091), mint=vec3(.013,.41,.35),
 orange=vec3(1,.125,.032), white=vec3(1,.94,.8);
vec3 material;
float best;
void add(float d,vec3 c){
    if(d<best){best=d;material=c;}
}
float blend(float a,float b,float k){
    float h=max(k-abs(a-b),0.)/k;
    return min(a,b)-h*h*k*.25;
}
float ball(vec3 p,vec3 r){
    return (length(p/r)-1.)*min(r.x,min(r.y,r.z));
}
float bone(vec3 p,vec3 a,vec3 b,float ra,float rb){
    vec3 v=b-a;
    float t=clamp(dot(p-a,v)/dot(v,v),0.,1.);
    return length(p-a-v*t)-mix(ra,rb,t);
}
float disk(vec3 p,float r,float w){
    vec2 d=vec2(length(p.xy)-r,abs(p.z)-w);
    return min(max(d.x,d.y),0.)+length(max(d,0.))-.004;
}
float scene(vec3 p){
    best=10.;
    vec3 q=p;
    q.z=abs(q.z);
    // Sculpted leggings, calves, ankle cuffs and trainers.
    vec3 hip=vec3(-.028,.914,.099),knee=vec3(.036,.512,.129),foot=vec3(0,.122,.16);
    float leg=bone(q,hip,knee,.112,.062);
    leg=blend(leg,ball(q-vec3(.034,.738,.119),vec3(.085,.179,.093)),.034);
    leg=blend(leg,bone(q,knee,foot,.061,.036),.032);
    leg=blend(leg,ball(q-vec3(-.003,.379,.14),vec3(.058,.118,.063)),.032);
    leg=blend(leg,ball(p-vec3(-.025,.937,0),vec3(.145,.147,.207)),.047);
    leg=blend(leg,bone(p,vec3(0,.95,0),vec3(.0,1.095,0),.132,.115),.044);
    add(leg,p.y<.174?white:(p.y>1.038?vec3(.046,.108,.16):navy));
    add(bone(q,vec3(-.033,.894,.211),vec3(.019,.584,.197),.009,.004),mint);
    vec3 shoe=q-vec3(.047,.065,.16);
    float top=bone(shoe,vec3(-.058,.026,0),vec3(.09,-.006,0),.066,.054);
    add(max(top,.027-p.y),orange);
    add(max(ball(shoe-vec3(.012,-.033,0),vec3(.153,.032,.069)),.004-p.y),white);
    add(bone(shoe,vec3(-.033,.017,.062),vec3(.061,-.005,.059),.009,.006),white);
    // Torso, racer top and neckline.
    float torso=ball(p-vec3(0,1.15,0),vec3(.122,.219,.143));
    torso=blend(torso,ball(p-vec3(0,1.017,0),vec3(.13,.135,.17)),.033);
    add(max(torso,1.073-p.y),skin);
    add(max(torso-.003,abs(p.y-1.068)-.028),navy);
    float shirt=ball(p-vec3(0,1.394,0),vec3(.138,.205,.211));
    shirt=blend(shirt,ball(q-vec3(.084,1.372,.077),vec3(.117,.109,.106)),.05);
    shirt=blend(shirt,ball(p-vec3(0,1.285,0),vec3(.15,.128,.169)),.03);
    add(max(shirt,1.222-p.y),p.y<1.261?vec3(.009,.216,.202):mint);
    add(bone(p,vec3(0,1.50,0),vec3(.016,1.68,0),.078,.062),skin);
    // Face, bun, band, brows and earrings.
    vec3 h=q-vec3(.018,1.749,0);
    float head=ball(h,vec3(.144,.169,.145));
    head=blend(head,ball(h-vec3(.052,-.081,0),vec3(.092,.098,.104)),.026);
    head=blend(head,ball(h-vec3(.144,-.038,0),vec3(.023,.026,.021)),.011);
    add(head,skin);
    add(ball(h-vec3(-.011,-.038,.137),vec3(.029,.039,.023)),skin);
    add(length(h-vec3(-.003,-.069,.15))-.012,vec3(1,.55,.09));
    add(ball(h-vec3(-.054,.043,0),vec3(.149,.164,.162)),hair);
    add(ball(h-vec3(-.15,.168,0),vec3(.099,.094,.1)),hair);
    add(ball(h-vec3(-.126,.133,0),vec3(.085,.069,.085)),orange);
    add(bone(h,vec3(.133,-.008,.056),vec3(.13,-.031,.057),.011,.011),hair);
    add(length(h-vec3(.142,-.009,.059))-.004,white);
    add(bone(h,vec3(.137,.024,.039),vec3(.117,.021,.081),.007,.005),hair);
    add(bone(h,vec3(.143,-.095,0),vec3(.137,-.088,.032),.004,.003),vec3(.25,.04,.027));
    // Local hand frame rotates rigidly with the forearm.
    float s=sign(p.z);
    float angle=radians(s>0.?17.+117.*lift:5.);
    vec3 axis=vec3(sin(angle),-cos(angle),0);
    vec3 elbow=vec3(s>0.?.044:-.002,1.127,s>0.?.29:.253), shoulder=vec3(.0,1.467,.201);
    vec3 grip=elbow+.379*axis;
    // Local muscle volumes follow the shoulder-elbow line.
    float flex=s>0.?lift:0.;
    vec3 down=normalize(elbow-shoulder);
    vec3 front=normalize(cross(vec3(0,0,1),down));
    vec3 side=cross(down,front);
    vec3 u=(q-shoulder)*mat3(front,down,side);
    float arm=bone(q,shoulder,elbow,.062,.044);
    arm=blend(arm,ball(u-vec3(0,.026,.004),vec3(.081,.096,.079)),.024);
    arm=blend(arm,ball(u-vec3(-.032,.172,0),vec3(.041,.125,.054)),.021);
    vec3 muscle=u-vec3(.035+.009*flex,.192-.017*flex,.011);
    vec3 radii=vec3(.042+.012*flex,.129-.026*flex,.052+.009*flex);
    arm=blend(arm,ball(muscle,radii),.016);
    float upper=arm;
    arm=blend(arm,bone(q,elbow,elbow+.099*axis,.046,.054),.019);
    arm=blend(arm,bone(q,elbow+.099*axis,grip,.054,.026),.019);
    vec3 rel=q-grip;
    vec3 hand=vec3(dot(rel,axis),dot(rel,vec3(-axis.y,axis.x,0)),rel.z);
    // Illustrative highlight keyed to pose, not physiological data.
    float mask=1.-smoothstep(.88,1.12,length((muscle-vec3(.012,0,.026))/radii));
    mask*=smoothstep(-.012,.025,muscle.x+.018)*(1.-smoothstep(.001,.008,upper-arm));
    float fibers=.5+.5*cos(510.*muscle.z+3.*sin(21.*muscle.y));
    vec3 accent=vec3(1.43,.042,.015)+vec3(.4,.14,.018)*fibers;
    if(detail){
        // Isolate the moving arm so the torso cannot hide the fingers.
        best=10.;

    }
    add(arm,mix(skin,accent,s>0. && !detail?mask*(.22+.78*flex):0.));
    add(bone(q,grip-.123*axis,grip-.094*axis,.043,.039),mint);
    add(bone(q,grip-.108*axis,grip-.105*axis,.043,.043),white);
    add(ball(hand-vec3(-.025,-.018,0),vec3(.055,.027,.049)),skin);
    if(s>0.){
        add(disk(rel,.014,.155),vec3(.55,.65,.68));
        for(int i=0;i<4;i++){
            float z=float(i)*.024-.036;
            float r=.0105+.001*sin(float(i));
            vec3 knuckle=vec3(.029,-.021,z),bend=vec3(.032,.016,z);
            vec3 tip=vec3(.006,.032,z);
            float finger=bone(hand,vec3(.003,-.028,z),knuckle,.013,r);
            finger=blend(finger,bone(hand,knuckle,bend,r,r),.005);
            finger=blend(finger,bone(hand,bend,tip,r,r),.006);
            add(min(finger,bone(hand,tip,vec3(-.012,.024,z),r,.009)),skin);
        }
        add(bone(hand,vec3(-.041,-.015,.034),vec3(-.03,.026,.046),.022,.016),skin);
        add(bone(hand,vec3(-.03,.026,.046),vec3(.004,.047,.009),.016,.013),skin);
        rel.z=abs(rel.z);
        add(disk(rel-vec3(0,0,.118),.079,.024),navy);
        add(disk(rel-vec3(0,0,.122),.08,.002),mint);
        add(disk(rel-vec3(0,0,.145),.064,.003),vec3(.068,.124,.172));
        add(disk(rel-vec3(0,0,.151),.038,.003),orange);
        add(disk(rel-vec3(0,0,.159),.017,.005),white);
    }else{
        add(ball(hand,vec3(.058,.038,.045)),skin);
    }
    return best;
}
void main(){
    vec2 uv=(gl_FragCoord.xy-.5*size)/size.y*2.35;
    vec3 eye=normalize(vec3(.43,.105,.91));
    vec3 target=vec3(.058,1.,0);
    if(detail){
        float a=radians(17.+117.*lift);
        target=vec3(.044,1.127,.29)+.379*vec3(sin(a),-cos(a),0);
        eye=normalize(vec3(1.,.23,.12));
        uv*=.175;
    }
    vec3 right=normalize(cross(vec3(0,1,0),eye));
    vec3 p=target+uv.x*right+uv.y*cross(eye,right)+eye*1.;
    vec3 c=mix(vec3(1.,.924,.774),vec3(1,.73,.45),1.-smoothstep(.92,.93,length(uv)));
    if(uv.y<-.78 && !detail){
        c=vec3(.88,.7,.53);
        vec3 floorP=p-eye*p.y/eye.y;
        c*=1.-.4*exp(-5.*dot(floorP,floorP));
        floorP.z=abs(floorP.z)-.16;
        floorP.x=(floorP.x-.05)*.55;
        c*=1.-.64*exp(-120.*dot(floorP,floorP));
    }
    for(int i=0;i<105;i++){
        float dist=scene(p);
        if(dist<.00045){
            vec3 base=material;
            vec2 e=vec2(.0006,0);
            vec3 n=normalize(vec3(scene(p+e.xyy)-scene(p-e.xyy),
                                  scene(p+e.yxy)-scene(p-e.yxy),
                                  scene(p+e.yyx)-scene(p-e.yyx)));
            vec3 light=normalize(vec3(.88,.96,.29));
            float ao=clamp(.36+.38*scene(p+n*.05)/.05+.26*scene(p+n*.12)/.12,.28,1.);
            vec3 fill=vec3(.14,.21,.32)*max(0.,dot(n,normalize(vec3(-.5,.1,1))));
            c=base*(vec3(.23,.20,.21)+fill+vec3(1.13,1.03,.93)*max(0.,dot(n,light)))*ao;
            c+=vec3(1.,.61,.3)*pow(max(0.,dot(n,normalize(vec3(-.85,.54,-.27)))),4.)*.83*ao;
            c+=.095*pow(max(0.,dot(n,normalize(eye+light))),35.)*ao;
            break;
        }
        p-=eye*dist*.88;
        if(dot(p,eye)<-.58)break;
    }
    color=vec4(pow(c,vec3(1./2.2)),1.);
}
