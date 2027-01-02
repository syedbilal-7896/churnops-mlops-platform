"use strict";

(() => {
  const byId = id => document.getElementById(id);
  const labels = {
    subscription_length: "Tenure (months)",
    tariff_plan: "Tariff plan",
    charge_amount: "Charge band",
    complains: "Complaint filed",
    frequency_of_use: "Calls",
    call_failure: "Failed calls",
    frequency_of_sms: "Text messages",
    distinct_called_numbers: "Distinct numbers",
    seconds_of_use: "Call time (seconds)",
  };
  const options = {
    complains: [[0, "No"], [1, "Yes"]],
    tariff_plan: [[1, "Prepaid"], [2, "Contract"]],
  };
  const sample = {
    call_failure: 2, complains: 0, subscription_length: 24, charge_amount: 2,
    seconds_of_use: 2400, frequency_of_use: 65, frequency_of_sms: 17,
    distinct_called_numbers: 14, tariff_plan: 1,
  };
  const fields = Object.keys(labels);
  const signed = n => (n > 0 ? "+" : "") + n.toFixed(4);
  const percent = n => (100 * n).toFixed(1) + "%";
  let baseline = sample;
  let current;
  function compare(row, probability) {
    const pinned = window.score(baseline).probability;
    const difference = (probability - pinned) * 100;
    byId("base").setAttribute("width", String(100 * pinned));
    byId("reference").textContent = "Pinned " + percent(pinned);
    byId("delta").textContent = (difference > 0 ? "+" : "") + difference.toFixed(2) + " pp";
    const changes = fields.filter(field => baseline[field] !== row[field]);
    byId("changes").textContent = changes.length
      ? "Current " + percent(probability) + " · Changed: " + changes.map(field => labels[field]).join(", ") + "."
      : "Current " + percent(probability) + " · Same profile. Differences are in percentage points (pp).";
  }
  function fail(message) {
    byId("result").hidden = true;
    byId("breakdown").hidden = true;
    byId("error").textContent = message;
    byId("error").hidden = false;
  }

  function explain(terms) {
    const scale = Math.max(...Object.values(terms).map(Math.abs), 1e-9);
    const items = Object.entries(terms).sort((a,b) => Math.abs(b[1]) - Math.abs(a[1]));
    const [top, term] = items[0];
    byId("why").textContent = labels[top] + " has the largest absolute term for this profile, pushing the score " +
      (term < 0 ? "down" : "up") + " relative to the zero reference.";
    byId("contributions").replaceChildren(...items.map(([field, value]) => {
      const item = document.createElement("li");
      const label = document.createElement("span");
      label.textContent = labels[field];
      const bar = document.createElement("meter");
      bar.min = 0;
      bar.max = scale;
      bar.value = Math.abs(value);
      bar.setAttribute("aria-hidden", "true");
      bar.className = value < 0 ? "negative" : "positive";
      const amount = document.createElement("span");
      amount.textContent = signed(value);
      item.append(label, bar, amount);
      return item;
    }));
  }

  function update() {
    const row = {};
    const errors = [];
    for (const field of fields) {
      const control = byId(field);
      const [min,max] = window.CHURNOPS.bounds[field];
      const value = Number(control.value);
      const valid = control.value !== "" && Number.isInteger(value) && value >= min && value <= max;
      control.setAttribute("aria-invalid", String(!valid));
      if (!valid) errors.push(labels[field] + " requires a whole number from " + min + " to " + max + ".");
      row[field] = value;
    }
    if (errors.length) return fail(errors.join(" "));
    try {
      const output = window.score(row);
      const {probability, risk, version, threshold, contributions, intercept} = output;
      if (!Number.isFinite(probability) || probability < 0 || probability > 1) throw Error();
      byId("probability").textContent = percent(probability);
      byId("probability").dataset.value = String(probability);
      byId("risk").textContent = risk === "high" ? "Review" : "Below threshold";
      byId("risk").dataset.risk = risk;
      byId("version").textContent = version;
      byId("fill").setAttribute("width", String(100 * probability));
      byId("arc").setAttribute("stroke-dasharray", (100 * probability) + " 100");
      byId("marker").setAttribute("transform", "rotate(" + (180 * threshold) + " 115 115)");
      current = row;
      compare(row, probability);
      byId("threshold").textContent = "Review at " + percent(threshold);
      explain(contributions);
      const sum = Object.values(contributions).reduce((a,b) => a + b, 0);
      byId("math").textContent = "The intercept (" + signed(intercept) + ") plus the contributions (" +
        signed(sum) + ") gives " + signed(intercept + sum) + " log odds. The logistic function converts this to " +
        percent(probability) + ". Values are rounded for display.";
      byId("error").hidden = true;
      byId("result").hidden = false;
      byId("breakdown").hidden = false;
    } catch {
      fail("Scoring unavailable. Reload the reviewed model files.");
    }
  }

  function load(values) {
    fields.forEach(field => { byId(field).value = String(values[field]); });
    update();
  }

  try {
    for (const field of fields) {
      const [min,max] = window.CHURNOPS.bounds[field];
      const wrapper = document.createElement("div");
      const label = document.createElement("label");
      label.htmlFor = field;
      label.textContent = labels[field];
      const control = document.createElement(options[field] ? "select" : "input");
      control.id = field;
      control.required = true;
      if (options[field]) {
        options[field].forEach(([value,name]) => control.add(new Option(name, value)));
      } else {
        Object.assign(control, {type:"number", min, max, step:1, inputMode:"numeric"});
      }
      control.addEventListener("input", update);
      wrapper.append(label, control);
      byId("fields").append(wrapper);
    }
    byId("reset").addEventListener("click", () => { baseline = sample; load(sample); });
    byId("pin").addEventListener("click", () => { baseline = current; update(); });
    byId("example").addEventListener("click", () => load({...sample, frequency_of_use:12,
      seconds_of_use:240, distinct_called_numbers:6, complains:1}));
    load(sample);
  } catch {
    fail("Model configuration unavailable. Restore the reviewed static bundle.");
  }
})();
