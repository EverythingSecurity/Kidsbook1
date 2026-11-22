"use strict";
const TIER_COLOR = {Low: "#2ea36b", Medium: "#d9a400", High: "#e8742a", Critical: "#d6334a"};
const state = {catalog: null, factors: {}, controls: {}, last: null};
const $ = (id) => document.getElementById(id);

function el(tag, props = {}, ...kids) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === "class") n.className = v; else if (k === "text") n.textContent = v;
    else if (k.startsWith("on")) n.addEventListener(k.slice(2), v); else n.setAttribute(k, v);
  }
  kids.forEach((c) => n.append(c));
  return n;
}

async function init() {
  state.catalog = await (await fetch("/api/catalog")).json();
  const root = $("factors");
  for (const f of state.catalog.factors) {
    state.factors[f.id] = 2;
    const lvls = el("div", {class: "levels", role: "radiogroup", "aria-label": f.name});
    for (const l of f.levels) {
      const tier = state.catalog.tiers[l.level - 1];
      const input = el("input", {type: "radio", name: "lv-" + f.id, value: l.level});
      input.checked = l.level === state.factors[f.id];
      input.addEventListener("change", () => { state.factors[f.id] = l.level; recompute(); });
      const lab = el("label", {class: "lv"}, input, el("b", {text: l.label}), el("span", {text: l.desc}));
      lab.style.setProperty("--c", TIER_COLOR[tier]);
      lvls.append(lab);
    }
    const card = el("div", {class: "card"},
      el("h2", {text: f.name}, el("span", {class: "eff", id: "eff-" + f.id})),
      el("p", {class: "q", text: f.question}), lvls,
      el("h2", {text: "Security controls in place"}));
    for (const c of f.controls) {
      state.controls[c.id] = "none";
      const sel = el("select", {"aria-label": c.name});
      [["none", "Not in place"], ["partial", "Partial"], ["full", "Fully implemented"]]
        .forEach(([v, t]) => sel.append(el("option", {value: v, text: t})));
      sel.addEventListener("change", () => { state.controls[c.id] = sel.value; recompute(); });
      sel.dataset.cid = c.id;
      card.append(el("div", {class: "ctl"},
        el("div", {}, el("div", {class: "n", text: c.name}), el("div", {class: "d", text: c.desc + " [" + c.ref + "]"})), sel));
    }
    root.append(card);
  }
  ["f-name", "f-owner", "f-desc"].forEach((i) => $(i).addEventListener("input", () => { clearTimeout(state.t); state.t = setTimeout(recompute, 250); }));
  $("btn-save").onclick = save;
  $("btn-export").onclick = exportJson;
  $("btn-print").onclick = () => window.print();
  renderRegister();
  recompute();
}

function body() {
  return {name: $("f-name").value || "Untitled initiative", owner: $("f-owner").value,
    description: $("f-desc").value, factors: state.factors, controls: state.controls};
}

async function recompute() {
  const r = await fetch("/api/assess", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body())});
  const data = await r.json();
  if (!r.ok) { $("note").textContent = data.error; return; }
  state.last = data;
  render(data);
}

function setBadge(id, tier) { const b = $(id); b.textContent = tier; b.className = "badge " + tier; }

function render(d) {
  setBadge("t-inh", d.inherent.tier); setBadge("t-res", d.residual.tier);
  $("s-inh").textContent = "score " + d.inherent.score + " / 4";
  $("s-res").textContent = "score " + d.residual.score + " / 4";
  let note = d.tier_reduced ? "Controls reduce this initiative from " + d.inherent.tier + " to " + d.residual.tier + "." :
    "Current controls do not change the tier.";
  if (d.residual.floor_applied) note += " Worst-factor rule applied: " + d.residual.extreme_factors.join(", ") + " remains extreme.";
  $("note").textContent = note;

  const bars = $("bars"); bars.replaceChildren();
  for (const f of d.factors) {
    $("eff-" + f.id).textContent = "control effectiveness " + Math.round(f.control_effectiveness * 100) + "%";
    const inh = el("i", {class: "inh"}); inh.style.width = (f.inherent_level / 4 * 100) + "%";
    const res = el("i", {class: "res"}); res.style.width = (f.residual_level / 4 * 100) + "%";
    res.style.setProperty("--c", TIER_COLOR[f.residual_tier]);
    const track = el("div", {class: "track"}, inh, res);
    track.firstChild.style.zIndex = 0;
    bars.append(el("div", {class: "bar"},
      el("div", {class: "h"}, el("span", {text: f.name}), el("span", {text: f.inherent_tier + " → " + f.residual_tier})), track));
  }
  bars.append(el("div", {class: "key", text: "Grey = inherent, colour = residual"}));

  $("g-appr").textContent = d.guidance.approval; $("g-rev").textContent = d.guidance.review;
  const act = $("g-act"); act.replaceChildren(); d.guidance.actions.forEach((a) => act.append(el("li", {text: a})));
  const recs = $("recs"); recs.replaceChildren();
  d.recommendations.forEach((r) => recs.append(el("li", {text: r.control},
    el("small", {text: r.factor + " · currently " + (r.current === "none" ? "not in place" : r.current) + " · −" + r.score_reduction + " residual score"}))));
}

/* Local register (browser only) */
const KEY = "ai-risk-register-v1";
const load = () => { try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch { return []; } };
function save() {
  if (!state.last) return;
  const items = load().filter((i) => i.input.name !== body().name);
  items.push({saved: new Date().toISOString(), input: body(), inherent: state.last.inherent.tier, residual: state.last.residual.tier});
  localStorage.setItem(KEY, JSON.stringify(items)); renderRegister();
}
function renderRegister() {
  const tb = document.querySelector("#register tbody"); tb.replaceChildren();
  for (const it of load()) {
    const open = el("button", {text: "Open"});
    open.onclick = () => restore(it.input);
    const del = el("button", {text: "Delete"});
    del.onclick = () => { localStorage.setItem(KEY, JSON.stringify(load().filter((x) => x.input.name !== it.input.name))); renderRegister(); };
    tb.append(el("tr", {}, el("td", {text: it.input.name}), el("td", {text: it.inherent}), el("td", {text: it.residual}), el("td", {}, open, del)));
  }
}
function restore(inp) {
  $("f-name").value = inp.name; $("f-owner").value = inp.owner || ""; $("f-desc").value = inp.description || "";
  Object.assign(state.factors, inp.factors); Object.assign(state.controls, inp.controls);
  document.querySelectorAll(".lv input").forEach((r) => { r.checked = state.factors[r.name.slice(3)] === Number(r.value); });
  document.querySelectorAll("select[data-cid]").forEach((s) => { s.value = state.controls[s.dataset.cid] || "none"; });
  recompute();
}
function exportJson() {
  if (!state.last) return;
  const url = URL.createObjectURL(new Blob([JSON.stringify(state.last, null, 2)], {type: "application/json"}));
  const a = el("a", {href: url, download: "ai-risk-assessment.json"}); a.click(); URL.revokeObjectURL(url);
}
init();
