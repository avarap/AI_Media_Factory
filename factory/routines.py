"""Compile an allow-listed studio draft into a timed longform recipe."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

MOVES = {
    "squat": (
        "Sentadilla",
        "Lleva la cadera hacia atrás y mantén los talones apoyados.",
    ),
    "row": ("Remo", "Inclínate desde la cadera. Acerca los codos a las costillas."),
    "wall": ("Flexión de pared", "Acerca el pecho a la pared y empuja para volver."),
    "press": ("Press de hombros", "Sube las manos sin arquear la espalda."),
    "lateral": (
        "Elevación lateral",
        "Eleva los brazos sin superar la altura de los hombros.",
    ),
    "bridge": (
        "Puente de glúteos",
        "Eleva la cadera con control, sin apoyar el peso en la cabeza.",
    ),
}


class Routine(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=32, pattern=r"^[\p{L}\p{N} ._-]+$")
    moves: list[Literal["squat", "row", "wall", "press", "lateral", "bridge"]] = Field(
        min_length=1, max_length=12
    )
    work: Literal[20, 30, 40, 50, 60] = 40
    rest: Literal[10, 20, 30, 40] = 20
    music: bool = Field(default=True, strict=True)


def compile_routine(r):
    blocks = []
    speech = []
    t = 0

    def say(offset, text):
        speech.append({"start": t + offset, "text": text})

    def block(scene, seconds, title):
        nonlocal t
        blocks.append({"scene": scene, "seconds": seconds, "title": title})
        t += seconds

    count = len(r.moves)
    say(1, "Vamos a entrenar a tu ritmo. Primero, revisa los movimientos de hoy.")
    say(
        10,
        "Si aparecen dos opciones, puedes seguir sin peso o usar mancuernas ligeras.",
    )
    say(20, "Prepara tu espacio. Si notas dolor o mareo, detente.")
    unique = list(dict.fromkeys(r.moves))
    # Use even durations so each display ends on a frame boundary.
    for i, m in enumerate(unique):
        secs = 2 * ((i + 1) * 15 // len(unique) - i * 15 // len(unique))
        block(m, secs, "HOY   /   " + MOVES[m][0].upper())
    say(0, "Empezamos sin peso. Camina suavemente en el sitio.")
    say(45, "Deja que los brazos acompañen el paso.")
    say(98, "Mantén un ritmo que te permita hablar cómodamente.")
    block("walk", 120, "CALENTAMIENTO")
    say(0, "Detén la marcha. Dibuja círculos pequeños con los hombros.")
    say(30, "Cambia de sentido y relaja el cuello.")
    block("roll", 60, "MOVILIDAD")
    say(0, "Vuelve a caminar en el sitio, con los brazos sueltos.")
    say(45, "Adapta el paso a tu ritmo.")
    say(82, "Ve reduciendo el paso.")
    block("again", 100, "CALENTAMIENTO")
    for i, m in enumerate(r.moves):
        name, cue = MOVES[m]
        if i == 0:
            say(0, "Prepárate para el primer ejercicio. " + name + ".")
            block("ready", 20, "PREPARACIÓN")
        else:
            floor = (r.moves[i - 1] == "bridge") != (m == "bridge")
            say(0, "Descansa. A continuación, " + name.lower() + ".")
            if floor:
                say(
                    10,
                    "Túmbate boca arriba con los pies apoyados."
                    if m == "bridge"
                    else "Gira de lado e incorpórate con calma. Pausa si necesitas más tiempo.",
                )
            block(
                "rest",
                40 if floor else r.rest,
                "CAMBIO DE POSICIÓN" if floor else "DESCANSO",
            )
        say(0, name + ". " + cue)
        if r.work >= 40:
            say(
                r.work - 16,
                "Respira con calma y mantén el control."
                if i % 2
                else "Adapta el recorrido a tu ritmo. Puedes parar antes del aviso.",
            )
        block(m, r.work, f"{i + 1} / {count}   •   " + name.upper())
    say(0, "Hemos terminado las series. Relaja los hombros y respira con calma.")
    say(
        28,
        "Gira de lado e incorpórate sin prisa."
        if r.moves[-1] == "bridge"
        else "Reduce el ritmo poco a poco.",
    )
    block("cool", 70, "VUELTA A LA CALMA")
    say(0, "Sesión completada. Gracias por entrenar conmigo.")
    block("finish", 20, "FIN DE LA SESIÓN")
    return {
        "title": r.title,
        "blocks": blocks,
        "speech": speech,
        "duration": t,
        "music": r.music,
        "custom": True,
    }
