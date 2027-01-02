"use strict";
// Signed terms use the exact serving feature order. Sort by magnitude to
// reduce cancellation when positive and negative contributions nearly balance.
window.score = function score(row) {
  const {model, bounds} = window.CHURNOPS;
  if (!row || Array.isArray(row) || Object.keys(row).length !== model.features.length)
    throw new TypeError("Expected nine synthetic inputs");
  const contributions = {};
  model.features.forEach((key, i) => {
    const x = row[key], [min, max] = bounds[key];
    if (!Object.hasOwn(row,key) || !Number.isInteger(x) || x < min || x > max)
      throw new RangeError("Invalid input for " + key);
    contributions[key] = x * model.coef[i];
  });
  const z = model.intercept + Object.values(contributions)
    .sort((a,b) => Math.abs(a) - Math.abs(b)).reduce((sum,x) => sum + x, 0);
  const e = Math.exp(-Math.abs(z));
  const probability = (z >= 0 ? 1 : e) / (1 + e);
  return {probability, threshold:model.threshold, risk:probability >= model.threshold ? "high":"low",
    version:model.version, intercept:model.intercept, contributions};
};
