const $ = (selector) => document.querySelector(selector);
const escapeText = (value) =>
  String(value).replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const token = $("meta[name=desk]").content;
const local = !token.startsWith("__");
let toastTimer;
function notice(text) {
  clearTimeout(toastTimer);
  $("#notice").textContent = text;
  toastTimer = setTimeout(() => ($("#notice").textContent = ""), 5100);
}
async function request(input) {
  const r = await fetch("/api", {
    method: "POST",
    headers: { "X-Desk-Token": token, "Content-Type": "application/json" },
    body: JSON.stringify(input),
  });
  const reply = await r.json();
  if (!r.ok) throw new Error(reply.error || "Could not save. Try again.");
  return reply;
}
// Draw the dial once. Only the hand, progress ring and digits update during a session.
const repeat = (n, fn) => Array.from({ length: n }, (_, i) => fn(i)).join("");
$(".dial").innerHTML = `<svg viewBox="0 0 600 600" fill="none">
<defs>
<radialGradient id="case"><stop stop-color="#0b211b"/><stop offset=".68" stop-color="#102d25"/><stop offset=".99" stop-color="#05130e" stop-opacity=".1"/></radialGradient>
<linearGradient id="gold" x2="1" y2="1"><stop stop-color="#8a6b37"/><stop offset=".5" stop-color="#edd4a5"/><stop offset="1" stop-color="#9e7c4f"/></linearGradient>
</defs>
<circle cx="300" cy="300" r="294" fill="url(#case)"/>
<g stroke="url(#gold)" opacity=".67">${[285, 267, 260, 219, 213, 191, 177].map((r) => `<circle cx="300" cy="300" r="${r}" stroke-width=".85"/>`).join("")}</g>
<g class="orbit" stroke="#94c7ac" opacity=".55">${repeat(80, (i) => `<ellipse cx="300" cy="300" rx="278" ry="220" transform="rotate(${i * 2.25} 300 300)" stroke-width=".42"/>`)}</g>
<g stroke="#e8c78e">${repeat(120, (i) => `<path transform="rotate(${i * 3} 300 300)" d="M300 92v${i % 10 === 0 ? 15 : i % 2 ? 4 : 9}" opacity="${i % 2 ? 0.44 : 0.9}" stroke-width="${i % 10 === 0 ? 1.8 : 1}"/>`)}</g>
<g font-family="Plex,monospace" font-size="13" fill="#c0d6c7" text-anchor="middle">${repeat(12, (i) => `<text x="${300 + 160 * Math.sin((Math.PI * i) / 6)}" y="${305 - 160 * Math.cos((Math.PI * i) / 6)}">${String(5 * i).padStart(2, "0")}</text>`)}</g>
<circle cx="300" cy="300" r="183" stroke="#294e40" stroke-width="3"/>
<circle id="ring" cx="300" cy="300" r="183" stroke="#a7e0c3" stroke-width="3" pathLength="100" stroke-dasharray="100" transform="rotate(-90 300 300)"/>
<g id="hand"><path d="M300 64l7 14-7 10-7-10Z" fill="#f5d298"/><path d="M300 85V117" stroke="#f5d298"/><circle cx="300" cy="117" r="5" fill="#ffe0a0"/></g>
${repeat(4, (i) => `<path fill="#e0c08f" transform="rotate(${90 * i} 300 300)" d="M300 5l5 10-5 10-5-10Z"/>`)}
</svg>`;
$("#mode").textContent = local ? "Local desk" : "Browser edition";
$("#server").hidden = !local;
$("#offline").hidden = local;
$("#commit").hidden = !local;
$("#explain").textContent = local
  ? "Only visible files in this folder are reviewed. Nested folders stay untouched. Existing destinations and changed files are skipped."
  : "Preview suggestions by filename and download a filing plan. Your files stay on this device. Run the Python edition to scan contents and move files.";
const key = "studysync.journal.2";
const dateKey = (d) =>
  [d.getFullYear(), d.getMonth() + 1, d.getDate()].join("-");
let journal = [],
  persist = true;
try {
  const saved = JSON.parse(localStorage.getItem(key) || "[]");
  if (Array.isArray(saved))
    journal = saved.filter(
      (r) =>
        r && Number.isFinite(r.when) && [15, 25, 50, 90].includes(r.minutes),
    );
} catch {
  persist = false;
}
function daily(offset) {
  const d = new Date();
  d.setDate(d.getDate() + offset);
  const entries = journal.filter(
    (r) => dateKey(new Date(r.when)) === dateKey(d),
  );
  return {
    name: d.toLocaleDateString("en", { weekday: "short" }),
    count: entries.length,
    minutes: entries.reduce((s, r) => s + r.minutes, 0),
  };
}
function stats() {
  const days = Array.from({ length: 7 }, (_, i) => daily(i - 6));
  const max = Math.max(1, ...days.map((d) => d.minutes));
  $("#count").textContent = days[6].count;
  $("#minutes").textContent = days[6].minutes + " min";
  $("#today").textContent =
    new Date().toLocaleDateString("en-GB", {
      weekday: "long",
      day: "numeric",
      month: "long",
    }) + "   /   Focus";
  $("#storage").textContent =
    "Up to 100 completed sessions " +
    (persist ? "are kept in this browser." : "are kept for this visit only.");
  $("#sessions").innerHTML = journal.length
    ? journal
        .map(
          (r) =>
            `<div class="row"><div><small>${new Date(r.when).toLocaleDateString()}</small><h3>${escapeText(r.task || "Focus session")}</h3></div><span>${r.minutes} min</span></div>`,
        )
        .join("")
    : "<h2>A fresh page.</h2><p>Your first finished session will appear here.</p>";
  $("#week").innerHTML = days
    .map(
      (d) =>
        `<div>${d.minutes}<i style="height:${Math.max(1, (d.minutes / max) * 116)}px"></i>${d.name}</div>`,
    )
    .join("");
}
let minutes = 25,
  left = minutes * 60000,
  end = 0,
  timer = 0;
function showClock() {
  const t = Math.ceil(left / 1000);
  $("#time").textContent =
    String(Math.floor(t / 60)).padStart(2, "0") +
    ":" +
    String(t % 60).padStart(2, "0");
  $("#length").textContent = minutes + " minutes";
  $("#status").textContent = end
    ? "Focusing"
    : left === 0
      ? "Complete"
      : left === minutes * 60000
        ? "Ready"
        : "Paused";
  $("#play").textContent = end
    ? "Pause"
    : left > 0 && left < minutes * 60000
      ? "Resume"
      : "Start focus";
  document.body.classList.toggle("running", Boolean(end));
  $("#ring").style.strokeDashoffset = 100 * (1 - left / (minutes * 60000));
  $("#hand").setAttribute(
    "transform",
    `rotate(${360 * (1 - left / (minutes * 60000))} 300 300)`,
  );
  document.title = end
    ? $("#time").textContent + " · StudySync"
    : "StudySync Engine · Focus room";
  document.querySelectorAll("[data-min]").forEach((b) => {
    b.disabled = Boolean(end);
    b.setAttribute("aria-pressed", Number(b.dataset.min) === minutes);
  });
}
function tick() {
  if (!end) return;
  left = Math.max(0, end - Date.now());
  if (left === 0) {
    clearInterval(timer);
    journal.unshift({ minutes, when: end, task: $("#goal").value.trim() });
    end = 0;
    journal = journal.slice(0, 100);
    try {
      localStorage.setItem(key, JSON.stringify(journal));
    } catch {
      persist = false;
    }
    stats();
    notice("Session complete. Take a moment to stretch.");
  }
  showClock();
}
function reset() {
  clearInterval(timer);
  end = 0;
  left = minutes * 60000;
  showClock();
}
$("#play").onclick = () => {
  if (end) {
    tick();
    end = 0;
    clearInterval(timer);
  } else {
    if (!left) left = minutes * 60000;
    end = Date.now() + left;
    timer = setInterval(tick, 1000);
  }
  showClock();
};
$("#reset").onclick = reset;
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) {
    tick();
    stats();
  }
});
document.querySelectorAll("[data-min]").forEach(
  (b) =>
    (b.onclick = () => {
      minutes = Number(b.dataset.min);
      reset();
    }),
);
document.querySelectorAll("[data-tab]").forEach(
  (b) =>
    (b.onclick = () => {
      const tab = b.dataset.tab;
      document
        .querySelectorAll("main>section")
        .forEach((el) => (el.hidden = el.id !== tab));
      document
        .querySelectorAll("nav button")
        .forEach((el) =>
          el.setAttribute("aria-pressed", el.dataset.tab === tab),
        );
      window.scrollTo(0, 0);
    }),
);
stats();
showClock();

// The portable edition can only suggest a plan. Disk actions are available on loopback.
let ticket = "",
  rows = [],
  folders = [
    "Academics/Physics",
    "Academics/Math",
    "Language/Japanese",
    "Python & Projects",
  ];
function preview(names) {
  const patterns = [
    /physics|thermodynamics|kinematics|velocity|quantum|optics|magnetic|force|acceleration/i,
    /math|calculus|algebra|integration|theorem|matrix|probability|derivative|function/i,
    /kanji|hiragana|katakana|jlpt|vocabulary|grammar|particles|nihongo|日本語/i,
    /\.(py|ipynb)$/i,
  ];
  rows = names.map((name) => {
    const category = folders[patterns.findIndex((p) => p.test(name))] || "";
    return { name, category, method: category ? "Filename" : "Choose folder" };
  });
  render();
}
$("#pick").onchange = (ev) => preview([...ev.target.files].map((f) => f.name));
$("#example").onclick = () =>
  preview([
    "Kinematics notes.pdf",
    "JLPT N5 · Kanji.png",
    "Matrix algebra.docx",
    "assignment.pdf",
    "plot.py",
  ]);
function selected() {
  return rows
    .filter((r) => r.selected && r.category)
    .map(({ name, category }) => ({ name, category }));
}
function summary() {
  const n = selected().length;
  $("#summary").textContent = rows.length
    ? `${n} of ${rows.length} files selected. Check the proposed folders below.`
    : "No files to review.";
  $("#commit").textContent = "File selected (" + n + ")";
  $("#commit").disabled = $("#export").disabled = n === 0;
}
function render() {
  $("#rows").innerHTML = rows
    .map((r, i) => {
      r.selected = Boolean(r.category);
      return `<div class="file"><input aria-label="Include ${escapeText(r.name)}" data-check="${i}" type="checkbox" ${r.selected ? "checked" : "disabled"}><span>${escapeText(r.name)}</span><small>${escapeText(r.method)}</small><select data-dest="${i}" aria-label="Folder for ${escapeText(r.name)}"><option value="">Leave here</option>${folders.map((f) => `<option ${f === r.category ? "selected" : ""}>${escapeText(f)}</option>`).join("")}</select></div>`;
    })
    .join("");
  summary();
}
$("#rows").onchange = ({ target: t }) => {
  if (t.dataset.dest !== undefined) {
    const i = t.dataset.dest,
      r = rows[i],
      box = $(`[data-check="${i}"]`);
    r.category = t.value;
    r.selected = box.checked = Boolean(t.value);
    box.disabled = !r.selected;
    t.parentNode.querySelector("small").textContent = "Your choice";
  } else if (t.dataset.check !== undefined)
    rows[t.dataset.check].selected = t.checked;
  summary();
};
$("#export").onclick = () => {
  const cell = (v) =>
    '"' +
    String(v)
      .replace(/^[=+@\-\t\r]/, "'$&")
      .replaceAll('"', '""') +
    '"';
  const body = [
    "Filename,Folder",
    ...selected().map((r) => [cell(r.name), cell(r.category)].join(",")),
  ].join("\r\n");
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob(["\uFEFF", body], { type: "text/csv;charset=utf-8" }),
  );
  a.download = "study-plan.csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1500);
};
function undoLabel(n) {
  $("#undo").hidden = !n;
  $("#undo").textContent = "Undo last filing (" + n + ")";
}
function clearPreview() {
  ticket = "";
  rows = [];
  render();
}
$("#path").oninput = clearPreview;
$("#deep").onchange = clearPreview;
async function action(kind) {
  const area = $("#files");
  if (!local || area.inert) return;
  area.inert = true;
  const summary = $("#summary");
  summary.textContent =
    kind === "preview" ? "Reviewing files…" : "Updating your desk…";
  const button = $("#scan button");
  button.textContent = kind === "preview" ? "Scanning…" : "Preview folder";
  try {
    const result = await request({
      action: kind,
      folder: $("#path").value,
      deep: $("#deep").checked,
      ticket,
      moves: selected(),
    });
    if (kind === "preview") {
      ({ ticket, rows, folders } = result);
      render();
    } else {
      clearPreview();
      undoLabel(result.undo);
      summary.textContent =
        `${result.count} files ${kind === "undo" ? "restored" : "filed"}.` +
        (result.skipped.length
          ? ` Skipped ${result.skipped.join(", ")}. Check changed files, occupied destinations or filesystem support.`
          : "");
    }
  } catch (err) {
    clearPreview();
    summary.textContent = err.message;
  } finally {
    area.inert = false;
    button.textContent = "Preview folder";
  }
}
$("#scan").onsubmit = (ev) => {
  ev.preventDefault();
  action("preview");
};
$("#commit").onclick = () => action("apply");
$("#undo").onclick = () => action("undo");
if (local)
  request({ action: "state" })
    .then((r) => undoLabel(r.undo))
    .catch((err) => notice(err.message));
