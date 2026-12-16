"""Una vuelta de cuatro minutos. Los intervalos se expresan en segundos."""
import json, os
from pathlib import Path

names = {
    "sit_stand": ("Silla", "Pies firmes"),
    "incline_pushup": ("Flexión inclinada", "Apoyo fijo"),
    "standing_cross": ("Rodilla cruzada", "Alterna los lados"),
    "calf_raise": ("Talones arriba", "Sin rebote"),
    "step_touch": ("Paso lateral", "A tu ritmo"),
    "breathing": ("Respiración", "Suelta el aire"),
}
moves=list(names)[:4]
titles={
 "full":"Full Body de pie en casa | 15 min desde cero, sin saltos ni esterilla",
 "bajada":"La prueba de la silla | ¿Puedes bajar en silencio? #Shorts",
 "apoyo":"Flexiones inclinadas | ¿A qué altura apoyas las manos? #Shorts",
 "cruce":"Rodilla cruzada de pie | Cómo coordinar los dos lados #Shorts",
 "pausa":"Gemelos de pie | Prueba la pausa arriba #Shorts"}
shorts={
 "bajada":("sit_stand",["¿Suena tu silla?","Pies en el suelo","Frena al bajar","Prueba otra vez"],
 ["¿Suena tu silla?","Usa una silla firme contra la pared. Apoya los pies y levántate.",
  "Ahora baja despacio. Intenta tocar el asiento sin dejarte caer.",
  "Puedes ayudarte con las manos en los muslos. Si duele, para.","¿Has bajado más suave esta vez?"]),
 "apoyo":("incline_pushup",["¿Qué altura elijo?","Usa un apoyo fijo","Baja en bloque","Más alto, más fácil"],
 ["¿Qué altura elijo?","Para tus primeras flexiones, elige una encimera fija y despejada.",
 "Acerca el pecho al borde. Deja que la cadera acompañe al tronco.",
 "Si te cuesta regresar, busca un apoyo más alto, como la pared.","Prueba sin prisa. Si duele, para."]),
 "cruce":("standing_cross",["¿Te cuesta coordinar?","Primero los pies","Añade el giro","Cambia de lado"],
 ["¿Te cuesta coordinar?","Primero eleva una rodilla. Apoya el pie y cambia de lado.",
 "Añade un giro pequeño. Acerca el hombro contrario a la rodilla.",
 "No hace falta tocarla. Si pierdes equilibrio, reduce la altura.","Hazlo a tu ritmo. Si duele, para."]),
 "pausa":("calf_raise",["¿Subes con impulso?","Talones arriba","Pausa un instante","Aterriza suave"],
 ["¿Subes con impulso?","Con una pared cerca para apoyarte, eleva los dos talones.",
 "Haz una pausa arriba. Mantén el peso repartido entre ambos pies.",
 "Baja con suavidad, sin rebotar. Si cuesta, sube un poco menos.","Para si duele. ¿Notas la diferencia?"])}
coaching=[
 [
 ["Siéntate cerca del borde. Coloca los pies debajo de las rodillas.","Inclina el pecho hacia delante y empuja el suelo con los pies.","Desde este ángulo, observa cómo la cadera vuelve atrás.","Suelta el aire al levantarte. Toma aire al bajar.","Si lo necesitas, ayúdate con las manos en los muslos."],
 ["Vuelve a la silla. Esta vez nos fijamos en el descenso.","Mira al frente y mantén los talones apoyados.","Busca el asiento con la cadera sin desplomarte.","Prueba a bajar en dos tiempos. Uno, dos. Y vuelve a subir.","Si necesitas una pausa, quédate sentado y respira."],
 ["Última vuelta. Empieza con una subida tranquila.","Alinea las rodillas con las puntas de los pies.","Mira el recorrido del tronco. Se inclina antes de subir.","Exhala mientras empujas el suelo. Relaja los hombros.","Termina con una bajada suave y apoya bien los pies."]],
 [
 ["Apoya las manos en una encimera fija, algo más abiertas que los hombros.","Lleva los pies atrás hasta encontrar una inclinación cómoda.","Mira cómo se mueven juntos el pecho y la cadera.","Dobla los codos y suelta el aire al empujar.","Si te cuesta, usa una pared y acorta el recorrido."],
 ["Volvemos a las flexiones. Comprueba que el apoyo no se mueve.","Separa los hombros de las orejas y mantén el cuello largo.","Deja que los codos vayan un poco hacia atrás al bajar.","Toma aire al acercarte y suéltalo al alejarte.","Puedes acercar los pies para que el empuje sea más fácil."],
 ["Última serie de empujes. Elige una inclinación que controles.","Mantén las manos quietas y el abdomen activo.","Observa la línea desde la cabeza hasta los talones.","Acerca el pecho solo hasta donde estés cómodo.","Empuja con calma y recupera la posición inicial."]],
 [
 ["De pie, eleva una rodilla y gira un poco el hombro contrario.","Vuelve al centro, apoya el pie y cambia de lado.","Desde el lateral, fíjate en que el pecho se mantiene alto.","Suelta el aire en el cruce. No tires del cuello.","Si pierdes estabilidad, deja la punta del pie en el suelo."],
 ["Volvemos al cruce. Piensa en un paso antes de cada giro.","Primero apoya bien un pie. Después levanta el otro.","El hombro se acerca a la rodilla sin necesidad de tocarla.","Respira con cada cambio. Mantén una altura cómoda.","Si te lías, marcha en el sitio y añade el giro después."],
 ["Última serie de cruces. Puedes hacer el movimiento más pequeño.","Eleva una rodilla, vuelve al centro y cambia de lado.","Fíjate en el pie de apoyo. Dale tiempo antes de girar.","Relaja la mandíbula. Deja que el aire salga en cada giro.","Acaba con un cruce a cada lado y vuelve al centro."]],
 [
 ["Separa un poco los pies. Ten la pared cerca por si necesitas apoyo.","Eleva los dos talones y mantén las puntas en el suelo.","Desde el lado, observa la pausa antes de bajar.","Suelta el aire al subir. Baja sin dar un golpe.","Si cuesta, sube menos o apoya una mano en la pared."],
 ["Turno de gemelos. Busca una postura estable antes de subir.","Reparte el peso entre los dos pies y eleva los talones.","Prueba a detenerte un instante arriba, sin rebotes.","Baja despacio. Evita que los tobillos se vayan hacia fuera.","Respira con calma y termina a tu ritmo."],
 ["Último ejercicio. Apoya una mano si te ayuda a controlar el gesto.","Sube los talones sin encoger los hombros.","Mira el descenso. Frena antes de llegar al suelo.","Suelta el aire al subir y evita coger impulso.","Haz una última repetición cómoda y apoya los talones."]]]
def plan(key):
    if key in shorts:
        m,labels,words=shorts[key]
        return [(t,d,m,"SHORT",label) for t,d,label in zip([0,4,12,20],[4,8,8,8],labels)],list(zip([0,3,10,17,24],words))
    blocks=[(i*8,8,m,"HOY",names[m][0]) for i,m in enumerate(moves)]
    blocks.extend([(32,48,"step_touch","CALENTAMIENTO","Paso lateral"),(80,40,"breathing","CALENTAMIENTO","Respiración")])
    voice=list(zip(range(0,120,8),[
     "¿Quieres empezar a entrenar en casa? Hoy lo haremos todo de pie y con silla.",
     "Prepara una silla sin ruedas contra la pared y una encimera fija para las flexiones.",
     "Verás dos ángulos del mismo gesto. Sigue el movimiento a tu ritmo.",
     "Si notas dolor o mareo, detente. Deja espacio libre a ambos lados.",
     "Empezamos con pasos laterales. Abre un pie y acerca el otro.",
     "Cambia de dirección. Deja que los brazos se muevan con naturalidad.",
     "Mantén las rodillas suaves. Puedes hacer el paso más corto.",
     "Hoy hay tres vueltas. Cada vuelta dura cuatro minutos.",
     "Si acabas de empezar, prueba una sola y decide si quieres continuar.",
     "Puedes ampliar el calentamiento o descansar más, pausando el vídeo.",
     "Ahora, toma aire y eleva los brazos hasta donde estés cómodo.",
     "Suelta el aire mientras bajas los brazos. Relaja los hombros.",
     "Trabajaremos treinta y seis segundos y descansaremos veinticuatro.",
     "Los últimos ocho segundos de cada pausa te mostrarán el ejercicio que viene.",
     "Acércate a la silla. Siéntate con los pies bien apoyados."]))
    previews=["Vuelve a la silla y coloca los pies bajo las rodillas.","Prepárate en la encimera para las flexiones inclinadas.","Busca espacio libre para cruzar una rodilla y el hombro contrario.","Ponte cerca de una pared para elevar los talones."]
    rests=["Suelta las piernas y ponte de pie con calma.","Aléjate del apoyo y relaja los brazos.","Recupera el equilibrio con los dos pies en el suelo.","Apoya bien los talones y descansa."]
    for i in range(12):
        r,j=divmod(i,4)
        t=120+60*i
        m=moves[j]
        nxt=moves[(j+1)%4] if i<11 else "breathing"
        blocks.extend([(t,36,m,f"VUELTA {r+1} DE 3   /   {j+1} DE 4",names[m][0]),(t+36,16,None,"DESCANSO","Recupera el aliento"),(t+52,8,nxt,"A CONTINUACIÓN",names[nxt][0])])
        voice.extend(zip([t+v for v in (0,7,14,21,28)],coaching[j][r]))
        voice.append((t+36,rests[j]))
        voice.append((t+44,["Aprovecha la pausa para respirar. Puedes beber un poco de agua.","Si lo necesitas, amplía el descanso antes de seguir.","Respira despacio. Ya queda menos para terminar."][r] if j!=3 else ["Primera vuelta hecha. Si paras aquí, pasa a la vuelta a la calma del minuto catorce.","Dos vueltas completas. Decide si quieres hacer la última.","Has completado el circuito. Vamos a bajar el ritmo."][r]))
        voice.append((t+52,previews[(j+1)%4] if i<11 else "Prepárate para respirar con los brazos relajados."))
    blocks.append((840,60,"breathing","VUELTA A LA CALMA","Respiración"))
    voice.extend(zip(range(840,900,10),["Toma aire despacio y eleva los brazos sin forzar.","Suelta el aire al bajar las manos. Afloja los hombros.","Si prefieres, deja los brazos a los lados y respira a tu ritmo.","Recuerda qué ejercicio te resultó más cómodo hoy.","La próxima vez puedes repetir una vuelta antes de añadir otra.","Gracias por entrenar conmigo. Guarda la sesión para cuando quieras volver."]))
    return blocks,voice

if __name__=="__main__":
    from longform.audio import synth
    for key in [*shorts,"full"]:
        d=Path("/work")/key
        d.mkdir(exist_ok=True)
        os.chdir(d)
        if Path("timing.json").exists():continue
        blocks,voice=plan(key)
        caps=synth(dict(duration=sum(b[1] for b in blocks),blocks=[dict(seconds=b[1]) for b in blocks],speech=[dict(start=t,text=w) for t,w in voice]),Path("/library"))
        Path("timing.json").write_text(json.dumps([blocks,caps],ensure_ascii=False))
        print(key,len(caps),sum(e-t for t,e,_ in caps))
