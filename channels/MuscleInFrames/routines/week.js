// Borrador editorial. Cada pareja ofrece una opción con mancuernas y otra sin ellas.
const week = [
  ["Lunes · Pecho y tríceps", ["Press en suelo", "Flexión de pared"], "Empuje de palmas", ["Press cerrado en suelo", "Flexión de pared con manos juntas"], "Empuje de pared estático"],
  ["Martes · Cuádriceps", ["Sentadilla goblet", "Sentadilla sin peso"], "Sentarse y levantarse", ["Media sentadilla con mancuernas", "Media sentadilla"], "Extensión de rodilla sentado"],
  ["Miércoles · Espalda y bíceps", ["Remo bilateral", "Retracción escapular de pie"], "Apertura en W", ["Curl con mancuernas", "Curl con resistencia de la otra mano"], "Deslizamiento en pared"],
  ["Jueves · Abdomen", "Marcha de pie", "Toques de talón tumbado", "Extensión alterna en cuadrupedia", "Plancha de pared"],
  ["Viernes · Hombros", ["Press de hombros con mancuernas", "Press sin carga"], "Deslizamiento en pared", ["Elevaciones laterales con mancuernas", "Elevaciones laterales sin carga"], "Apertura en W"],
  ["Sábado · Glúteos", ["Bisagra con mancuernas", "Bisagra sin carga"], "Puente de glúteos", "Abducción de pie", "Extensión de cadera de pie"],
  ["Domingo · Gemelos y movilidad suave", "Marcha suave", "Movilidad de tobillos", "Elevación de talones con apoyo", "Pasos laterales suaves"]
];

function timeline(day, weighted) {
  const [title, ...pairs] = week[day];
  const moves = pairs.map(pair => Array.isArray(pair) ? pair[weighted ? 0 : 1] : pair);
  const blocks = [];
  let start = 0;
  function add(label, seconds, name, kind) {
    blocks.push({start, seconds, label, name, kind});
    start += seconds;
  }
  add("Introducción", 30, title, "intro");
  add("Calentamiento", 300, "Movilidad y marcha suave", "warmup");
  for (let round = 1; round <= 2; round++) {
    for (const move of moves) {
      add("Vuelta " + round + " de 2", 40, move, "work");
      add("Descanso", 20, "Recupera el aliento", "rest");
    }
  }
  add("Vuelta a la calma", 70, "Reduce el ritmo", "cooldown");
  add("Cierre", 20, "Fin de la sesión", "end");
  return {title, moves, blocks, duration: start};
}

if (typeof module !== "undefined") module.exports = {week, timeline};
