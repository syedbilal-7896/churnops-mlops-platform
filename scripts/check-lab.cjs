"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
global.window = {};
for (const name of ["model.js","score.js"]) require(path.join(process.argv[2], name));
const [rows, answers] = JSON.parse(fs.readFileSync(0,"utf8"));
let max = 0;
const risks = new Set();
rows.forEach((row,i) => {
  const {probability,...fields} = window.score(row);
  const {probability:expected,...other} = answers[i];
  assert.deepEqual(fields, other);
  risks.add(fields.risk);
  const error = Math.abs(probability - expected);
  assert.ok(error <= 1e-12);
  max = Math.max(max, error);
});
assert.equal(risks.size,2);
for(const invalid of [{},{...rows[0],extra:1},{...rows[0],complains:true},
  {...rows[0],tariff_plan:0},{...rows[0],charge_amount:1.5}])
  assert.throws(() => window.score(invalid));
console.log(rows.length, "synthetic rows passed, maximum probability difference", max);
