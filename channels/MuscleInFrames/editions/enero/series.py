"""Enero. Los tiempos se expresan en segundos desde el inicio de cada pieza."""
from pathlib import Path
import json

titles = {
 "piernas": "Piernas en casa para principiantes | 15 min con silla y sin saltos • Empieza en enero",
 "brazos": "Brazos en casa para principiantes | 15 min con mancuernas ligeras • Empieza en enero",
 "silla": "¿Te cuesta la sentadilla? Empieza con una silla #Shorts",
 "talones": "Gemelos en casa | De la silla a ponerte de puntillas #Shorts",
 "agarre": "Curl de bíceps o martillo | Fíjate en las manos #Shorts",
 "pared": "Tríceps en la pared | Ajusta la dificultad con un paso #Shorts",
}
# Nombre, recordatorio visual, explicación en cada vuelta y alternativa.
moves = {
 "sit_stand": ("Levántate de la silla","Pies bien apoyados",
 "Siéntate cerca del borde. Inclina un poco el pecho y empuja el suelo para levantarte.",
 "Suelta el aire mientras subes. Al volver, busca la silla con la cadera y baja despacio.",
 "Prueba a tocar el asiento con suavidad. Evita dejarte caer al terminar la bajada.",
 "Si te cuesta, ayúdate con las manos en los muslos."),
 "calf_raise": ("Talones de pie","Sube sin rebote",
 "De pie, eleva los dos talones poco a poco. Mantén los dedos en el suelo.",
 "Suelta el aire al subir y espera un instante arriba. Baja con control.",
 "Reparte el peso entre los dos pies. Evita que los tobillos se vayan hacia fuera.",
 "Puedes apoyar una mano en la pared o hacerlo sentado."),
 "squat": ("Sentadilla","Cadera hacia atrás",
 "Separa un poco los pies. Lleva la cadera atrás, como si buscaras el asiento.",
 "Deja que las rodillas sigan la dirección de los pies. Suelta el aire al levantarte.",
 "Elige la profundidad que puedas controlar. Nota los talones apoyados durante la bajada.",
 "Si prefieres, vuelve a sentarte y levantarte con la silla."),
 "seated_calf": ("Talones en silla","Puntas en el suelo",
 "Siéntate con los pies planos bajo las rodillas. Sube los dos talones a la vez.",
 "Suelta el aire al subir. Devuelve los talones al suelo sin dar un golpe.",
 "Prueba a subir en dos tiempos y bajar en otros dos. Relaja los hombros.",
 "Puedes elevar los talones un poco menos y descansar entre repeticiones."),
 "hammer": ("Curl martillo","Palmas enfrentadas",
 "De pie, deja las palmas frente a los muslos. Dobla los codos sin girar las muñecas.",
 "Suelta el aire al subir. Mantén los brazos cerca de los costados mientras bajas.",
 "Puedes mirar tus pulgares. Al subir las pesas, apuntan hacia arriba. Evita el balanceo.",
 "Si el cuerpo se balancea, deja las pesas y practica el gesto."),
 "wall_extension": ("Tríceps en pared","Cuerpo alineado",
 "Apoya las manos en la pared. Dobla los codos para acercar la frente sin tocarla.",
 "Extiende los codos mientras sueltas el aire. Mantén la cadera en línea con el tronco.",
 "Deja que los antebrazos se acerquen a la pared. Evita encoger los hombros.",
 "Acerca los pies a la pared y reduce el recorrido si lo necesitas."),
 "curl": ("Curl de bíceps","Muñecas rectas",
 "Gira las palmas hacia delante. Acerca las pesas a los hombros doblando los codos.",
 "Mantén las muñecas alineadas con los antebrazos. Suelta el aire al levantar.",
 "Frena las pesas al bajar. Comprueba que los codos se quedan junto al cuerpo.",
 "Prueba sin peso si necesitas impulso para subir."),
 "kickback": ("Extensión de tríceps","Codos estables",
 "Flexiona un poco las rodillas e inclínate desde la cadera. Lleva los codos hacia atrás.",
 "Con los brazos junto al tronco, estira los codos al soltar el aire y vuelve despacio.",
 "Mantén el cuello alineado con la espalda. Evita lanzar las pesas al extender los brazos.",
 "Hazlo sin peso y con menos inclinación si te resulta más cómodo."),
}
groups={"piernas":list(moves)[:4],"brazos":list(moves)[4:]}
shorts={
 "silla":("¿Sentadilla difícil?",["sit_stand","sit_stand","squat","sit_stand"],
 ["Prueba con silla","Todo el pie","Misma trayectoria","Baja despacio"],
 ["¿Te cuesta la sentadilla? Prueba con una silla firme, sin ruedas.",
 "Apoya los pies, inclina un poco el pecho y empuja el suelo para subir.",
 "Al bajar, busca el asiento con la cadera. Ese gesto también sirve de pie.",
 "Vuelve a la silla y prueba una bajada más lenta. Para si te duele."]),
 "talones":("¿Sentado o de pie?",["seated_calf","seated_calf","calf_raise","calf_raise"],
 ["Empieza sentado","Sin rebote","Busca un apoyo","Controla la bajada"],
 ["Para trabajar los gemelos en casa, puedes empezar sentado.",
 "Apoya las puntas y sube los talones. Haz una pausa y vuelve sin rebote.",
 "¿Te resulta cómodo? Prueba de pie, con una pared cerca para apoyarte.",
 "Sube al soltar el aire y baja despacio. Si duele, detente."]),
 "agarre":("¿Qué cambia?",["curl","hammer","curl","hammer"],
 ["Palmas hacia ti al subir","Pulgares arriba","Codos quietos","Menos impulso"],
 ["Mira las manos. En el ejercicio de bíceps, las palmas miran hacia ti al subir.",
 "En la variante de martillo, las palmas se miran entre sí. Pulgares arriba.",
 "En los dos movimientos, mantén los codos cerca del cuerpo y baja despacio.",
 "Si necesitas impulso, prueba con menos peso. Para si sientes dolor."]),
 "pared":("Tríceps sin pesas",["wall_extension"]*4,
 ["Apoya las manos","Dobla los codos","Un paso más cerca","Empuja al soltar el aire"],
 ["Para trabajar los tríceps en casa solo necesitas una pared.",
 "Con las manos apoyadas, dobla los codos y acerca la frente sin tocar la pared.",
 "¿Cuesta demasiado? Da un paso hacia la pared y acorta el recorrido.",
 "Suelta el aire al extender los codos. Mantén el cuerpo alineado. Si duele, para."])
}

def plan(key):
    if key in shorts:
        hook,seq,labels,words=shorts[key]
        return [(i*8,8,m,hook,labels[i]) for i,m in enumerate(seq)], [(i*8+.35,w) for i,w in enumerate(words)]
    legs=key=="piernas"
    seq=groups[key]
    blocks=[(i*8,8,m,"HOY  /  "+str(i+1)+" DE 4",moves[m][0]) for i,m in enumerate(seq)]
    blocks.extend([(32,48,"step_touch","CALENTAMIENTO","Paso lateral"),
                   (80,40,"breathing" if legs else "shoulder_circles","CALENTAMIENTO","Respira y eleva los brazos" if legs else "Círculos de hombros")])
    voice=[(0.45, "¿Empiezas este enero? Vamos a entrenar las piernas en casa, sin saltos." if legs else "Hoy vamos a trabajar bíceps y tríceps con dos mancuernas ligeras y una pared."),
           (8,"Prepara una silla estable, sin ruedas, contra la pared. Despeja el suelo." if legs else "Deja las pesas a un lado para calentar. También puedes practicar sin carga."),
           (16,"Tu primera meta son cuatro minutos. Completa una vuelta y decide si quieres seguir."),
           (24,"Respeta tu ritmo. Si notas dolor o mareo, detente."),
           (32,"Empezamos con pasos laterales. Abre un pie, acerca el otro y cambia de lado."),
           (46,"Mantén las rodillas suaves. Haz el paso más corto si te resulta más cómodo."),
           (61,"Tenemos treinta y seis segundos de ejercicio y veinticuatro de descanso."),
           (72,"Si necesitas más tiempo para calentar, pausa el vídeo y continúa a tu ritmo."),
           (80,"Eleva los brazos al tomar aire. Bájalos despacio al soltarlo." if legs else "Haz círculos pequeños con los hombros. Deja los brazos sueltos."),
           (97,"En la pausa verás el siguiente ejercicio. Las señales marcan el cambio."),
           (110,"Prepárate en la silla con los pies separados y bien apoyados." if legs else "Recoge las pesas con calma. Empezamos con las palmas enfrentadas.")]
    for i,m in enumerate(seq*3):
        t=120+60*i
        r=i//4
        name,tip,*words=moves[m]
        blocks.append((t,36,m,f"VUELTA {r+1} DE 3   /   {i%4+1} DE 4",name))
        nxt=seq[(i+1)%4] if i<11 else "breathing"
        blocks.append((t+36,24,nxt,"DESCANSO",moves[nxt][0] if i<11 else "Vuelta a la calma"))
        voice.extend([(t+.4,name+". "+words[r]),(t+15,words[-1] if r==0 else words[(r+1)%3]),
                      (t+37,["Descansa. Respira con calma.","Pausa. Suelta la tensión de los hombros.","Descansa y recupera el aliento.","Termina la vuelta. Puedes beber un poco de agua."][i%4] if i<11 else "Has terminado las tres vueltas. Descansa un momento.")])
        cue={"sit_stand":"Vuelve a la silla. Empezamos otra vuelta con los pies firmes en el suelo.",
             "calf_raise":"Ponte de pie. Ahora vamos a subir y bajar los talones.",
             "squat":"Deja espacio detrás de ti. Toca hacer sentadillas.",
             "seated_calf":"Busca el asiento y siéntate con calma. Vamos a mover los talones.",
             "hammer":"Prepárate para otra vuelta. Volvemos al agarre de martillo.",
             "wall_extension":"Deja las pesas en un lugar seguro y acércate a la pared.",
             "curl":"Vuelve a por las mancuernas. Esta vez, palmas hacia delante.",
             "kickback":"Conserva las pesas si puedes controlarlas. Sigue la extensión de tríceps.",
             "breathing":"Cuando estés listo, ponte de pie para terminar respirando con calma." if legs else "Deja las pesas con cuidado y ponte de pie para respirar con calma."}
        voice.append((t+48,cue[nxt]))
    blocks.append((840,60,"breathing","VUELTA A LA CALMA","Respira a tu ritmo"))
    voice.extend([(840,"Inspira mientras elevas los brazos. Suelta el aire y baja las manos lentamente."),
                  (858,"Reduce el recorrido si lo prefieres y relaja los hombros."),
                  (875,"Piensa en el ejercicio que te resultó más cómodo y en el que necesitaste una pausa."),
                  (889,"Guarda esta sesión para otro día. Gracias por entrenar conmigo.")])
    return blocks,voice

if __name__=="__main__":
    from longform import audio,library
    import os
    root=Path("/library")
    for f,h in library.FILES.items():
        if not f.endswith(".mp3"):
            assert library.digest(root/f)==h
    for key in titles:
        folder=Path("/work")/key
        folder.mkdir(exist_ok=True)
        os.chdir(folder)
        if Path("timing.json").exists():continue
        blocks,speech=plan(key)
        duration=sum(x[1] for x in blocks)
        assert duration==(32 if key in shorts else 900)
        recipe={"duration":duration,"blocks":[{"seconds":b[1]} for b in blocks],
                "speech":[{"start":int(t),"text":w} for t,w in speech]}
        captions=audio.synth(recipe,root)
        Path("timing.json").write_text(json.dumps([blocks,captions],ensure_ascii=False))
        print(key,duration,len(captions),flush=True)
