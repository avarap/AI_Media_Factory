const test = require("node:test");
const assert = require("node:assert/strict");
const {timeline, week} = require("./week.js");

test("Siete días, con y sin carga, 900 segundos sin huecos", () => {
  assert.equal(week.length, 7);
  for (const day of week.keys()) {
    for (const weighted of [true, false]) {
      const plan = timeline(day, weighted);
      assert.equal(plan.moves.length, 4);
      assert.equal(plan.duration, 900);
      const work = plan.blocks.filter(b => b.kind === "work");
      assert.deepEqual(work.map(b => b.name), [...plan.moves, ...plan.moves]);
      assert.equal(plan.blocks.filter(b => b.kind === "rest").length, 8);
      let cursor = 0;
      for (const block of plan.blocks) {
        assert.equal(block.start, cursor);
        assert.ok(block.seconds > 0);
        cursor += block.seconds;
      }
      assert.equal(cursor, 900);
    }
  }
});
