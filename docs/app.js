"use strict";
const el = id => document.getElementById(id);
const pageSize = 15;
let acts = [], missing = [], actLimit = pageSize, findingLimit = pageSize;
const actLabel = ([year, number]) => number + "/" + year;

async function read(name) {
  const response = await fetch("data/" + name + ".json");
  if (!response.ok) throw new Error(response.statusText);
  return response.json();
}
function actLink(path, label = actLabel(path)) {
  const a = document.createElement("a");
  a.href = "https://www.finlex.fi/fi/lainsaadanto/" + path.map(encodeURIComponent).join("/");
  a.textContent = label;
  return a;
}
function row(values) {
  const tr = document.createElement("tr");
  for (const value of values) {
    const td = tr.insertCell();
    td.append(value);
  }
  return tr;
}
function show(list, limit, tbody, count, button, render) {
  el(tbody).replaceChildren(...list.slice(0, limit).map(render));
  el(count).textContent = "Showing " + Math.min(limit, list.length) + " of " + list.length + " matches";
  el(button).hidden = list.length <= limit;
}
function drawActs() {
  const year = el("year").value, term = el("search").value.trim().toLocaleLowerCase("fi");
  const filtered = acts.filter(([n,t]) => (n + "/" + year + " " + t).toLocaleLowerCase("fi").includes(term));
  show(filtered, actLimit, "acts", "actCount", "moreActs", ([n,t,,absent,refs]) =>
    row([actLink([year,n]), t, absent ? "Unavailable" : "Supplied", String(refs)]));
}
async function loadYear() {
  const year = el("year").value;
  acts = []; actLimit = pageSize;
  el("acts").replaceChildren(); el("moreActs").hidden = true; el("actCount").textContent = "Loading catalogue…";
  try {
    const data = await read(year);
    if (el("year").value === year) { acts = data; drawActs(); }
  } catch { if (el("year").value === year) el("actCount").textContent = "The catalogue could not load. Reload the page to retry."; }
}
function targetInfo(src, href) {
  const [base, fragment] = href.split("#");
  const path = base ? base.split("/").slice(-2) : src;
  return [path, actLabel(path) + " #" + fragment];
}
function drawMissing() {
  const term = el("find").value.trim().toLowerCase(), force = el("force").value;
  const filtered = missing.filter(([src,id,href,status]) =>
    (!force || force === status) && (actLabel(src) + " " + id + " " + targetInfo(src,href)[1]).toLowerCase().includes(term));
  show(filtered, findingLimit, "missing", "findingCount", "moreMissing", ([src,id,href]) => {
    const [path, label] = targetInfo(src,href);
    return row([actLink(src), id || "(body)", actLink(path,label)]);
  });
}
el("year").onchange = loadYear;
el("search").oninput = () => { actLimit = pageSize; drawActs(); };
el("moreActs").onclick = () => { actLimit += pageSize; drawActs(); };
el("find").oninput = el("force").onchange = () => { findingLimit = pageSize; drawMissing(); };
el("moreMissing").onclick = () => { findingLimit += pageSize; drawMissing(); };
read("years").then(years => {
  for (const year of years) el("year").add(new Option(year, year));
  return loadYear();
}).catch(() => { el("actCount").textContent = "The catalogue could not load. Reload to retry."; });
read("missing").then(data => { missing = data; drawMissing(); })
  .catch(() => { el("findingCount").textContent = "The findings could not load. Reload to retry."; });
