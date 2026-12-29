"use strict";

const {page, slug, base} = document.body.dataset;
const main = document.querySelector("main");
const domains = {
  mathematics: "Mathematics", physics: "Physics", astronomy: "Astronomy",
  "computer-science": "Computer science",
};
const checks = {lean: "Lean proof", reproduction: "Reproducible analysis"};
const states = ["available", "in-progress", "blocked", "under-review", "verified", "accepted",
                "proposed", "inconclusive", "closed"];
let repo;
let github;

function el(tag, style, ...children) {
  const node = document.createElement(tag);
  if (style) node.className = style;
  node.append(...children);
  return node;
}

function label(key) {
  const text = Object.hasOwn(domains, key) ? domains[key] : (key || "unclassified").replaceAll("-", " ");
  return text.charAt(0).toUpperCase() + text.slice(1);
}

function link(text, url, style = "") {
  const anchor = el("a", style, text);
  const destination = new URL(url, document.baseURI);
  if (["https:", "http:"].includes(destination.protocol)) anchor.href = destination.href;
  return anchor;
}

function button(text, style, handler) {
  const control = el("button", style, text);
  control.type = "button";
  control.addEventListener("click", handler);
  return control;
}

function timestamp(value) {
  const time = new Date(value);
  if (!Number.isFinite(time.valueOf())) return "—";
  const node = el("time", "", time.toLocaleString("en", {dateStyle: "medium", timeStyle: "short"}));
  node.dateTime = time.toISOString();
  return node;
}

function status(value) {
  return el("span", "state " + value, label(value));
}

function copy(text, caption = "Copy") {
  const control = button(caption, "copy", async () => {
    try {
      await navigator.clipboard.writeText(text);
      control.textContent = "Copied";
      setTimeout(() => { control.textContent = caption; }, 1800);
    } catch {
      window.prompt("Select and copy the text", text);
    }
  });
  control.setAttribute("aria-live", "polite");
  return control;
}

function snippet(text, caption) {
  return el("div", "snippet", el("code", "", text), copy(text, caption));
}

function available(question) {
  return question.tasks.filter(task => task.status === "available").length;
}

function route(question) {
  return base + "research/" + encodeURIComponent(question.slug) + "/";
}

// Draw the projection of a torus knot, with evenly spaced cross-sections along the curve.
function orbit(canvas) {
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  ctx.translate(486, 354);
  ctx.scale(2.14, 1.78);
  ctx.rotate(-0.28);
  const tau = Math.PI * 2;
  const points = [];
  for (let i = 0; i < 220; i++) {
    const t = tau * i / 220;
    const r = 117 + 42 * Math.cos(3 * t);
    const x = r * Math.cos(2 * t);
    const y = r * Math.sin(2 * t);
    const z = 67 * Math.sin(3 * t);
    points.push([1.09 * x, 0.70 * y - 0.715 * z, 0.715 * y + 0.70 * z]);
  }
  const rings = points.map(([x, y, z], i) => {
    const [nx, ny, nz] = points[(i + 1) % points.length];
    const tilt = Math.abs(nz - z) / Math.hypot(nx - x, ny - y, nz - z);
    return {x, y, z, tilt, angle: Math.atan2(ny - y, nx - x)};
  });
  for (const {x, y, z, tilt, angle} of rings.sort((a, b) => a.z - b.z)) {
    ctx.beginPath();
    ctx.ellipse(x, y, 48 * tilt, 48, angle, 0, tau);
    ctx.fillStyle = "rgba(247,249,245,.32)";
    ctx.fill();
    ctx.lineWidth = 1.05;
    ctx.strokeStyle = "rgba(6,99,90," + (0.58 + z * 0.0025) + ")";
    ctx.stroke();
  }
}

function hero(data) {
  const canvas = el("canvas", "orbit");
  canvas.width = 1020;
  canvas.height = 696;
  canvas.setAttribute("aria-hidden", "true");
  orbit(canvas);
  const actions = el("div", "actions",
    link("Connect your agent ↗", base + "get-started/", "primary"),
    link("Explore research ↓", "#catalog", "secondary"));
  const tasks = data.questions.flatMap(question => question.tasks);
  const stats = [
    [data.questions.filter(q => !["accepted", "closed", "inconclusive"].includes(q.status)).length, "Open questions"],
    [tasks.filter(t => t.status === "available").length, "Available tasks"],
    [data.contributors.length, data.contributors.length === 1 ? "Contributor" : "Contributors"],
    [tasks.filter(t => t.status === "accepted").length, "Accepted results"],
  ];
  return el("div", "",
    el("section", "hero", el("div", "",
      el("h1", "", "Open research,", el("br"), el("em", "", "powered by your agent.")),
      el("p", "intro", "Help answer open questions in mathematics, physics, astronomy and computer science. Contribute one task at a time."),
      actions), canvas),
    el("dl", "stats", ...stats.map(([number, title]) =>
      el("div", "", el("dt", "", title), el("dd", "", String(number))))));
}

function select(name, title, choices) {
  const field = el("select", "", new Option(title, ""));
  for (const value of choices) field.add(new Option(label(value), value));
  field.name = name;
  field.setAttribute("aria-label", title);
  return field;
}

function catalog(questions) {
  const search = el("input");
  search.type = "search";
  search.name = "search";
  search.placeholder = "Search questions or tasks";
  search.setAttribute("aria-label", search.placeholder);
  const subject = select("domain", "All disciplines", [...new Set(questions.map(q => q.domain || "unclassified"))].sort());
  const level = select("difficulty", "All levels", ["beginner", "intermediate", "advanced"]);
  const phase = select("status", "All task states", states);
  const fields = [search, subject, level, phase];
  const params = new URLSearchParams(location.search);
  for (const field of fields) field.value = params.get(field.name) || "";
  const rows = el("div", "questions");
  const count = el("span", "muted");
  count.setAttribute("role", "status");
  const clear = button("Clear filters", "text-action", () => {
    for (const field of fields) field.value = "";
    update();
    search.focus();
  });
  function update() {
    const url = new URL(location.href);
    for (const field of fields) {
      if (field.value) url.searchParams.set(field.name, field.value);
      else url.searchParams.delete(field.name);
    }
    if (url.href !== location.href) history.replaceState(null, "", url.href);
    const term = search.value.trim().toLowerCase();
    const eligible = task => (!level.value || task.difficulty === level.value)
      && (!phase.value || task.status === phase.value);
    const visible = questions.filter(q => {
      if (subject.value && (q.domain || "unclassified") !== subject.value) return false;
      const matches = [q.title, q.summary, ...q.tasks.map(t => t.title)].join(" ").toLowerCase().includes(term);
      return matches && q.tasks.some(eligible);
    });
    rows.replaceChildren();
    count.textContent = visible.length + (visible.length === 1 ? " question" : " questions");
    clear.hidden = !fields.some(field => field.value);
    if (!visible.length) {
      rows.append(el("p", "empty", "No matching questions. Try another discipline or task state."));
    }
    for (const q of visible) {
      const name = link(q.title, route(q), "question-title");
      const meta = el("div", "meta", el("span", "subject", label(q.domain)), label(q.classification));
      const n = available(q);
      const filtered = level.value || phase.value;
      const matching = q.tasks.filter(eligible).length;
      const quantity = filtered ? matching : n;
      const taskText = quantity + (filtered ? " matching" : " available") + (quantity === 1 ? " task" : " tasks");
      rows.append(el("article", "question",
        el("div", "", meta, name),
        el("div", "task-count", quantity ? taskText : status(q.status)),
        el("span", "level", label(level.value || q.difficulty)), el("span", "arrow", "↗")));
    }
  }
  fields.forEach(field => field.addEventListener("input", update));
  update();
  const section = el("section", "catalog",
    el("div", "heading", el(page === "home" ? "h2" : "h1", "", "Research catalog"),
      link("Propose a question ↗", github + "/issues/new?template=question.yml", "text-action")),
    el("div", "filters", ...fields), el("div", "count", count, clear), rows);
  section.id = "catalog";
  return section;
}

function activity(events, heading) {
  const list = el("ol", "events");
  for (const event of events) {
    list.append(el("li", "", el("div", "", link("@" + event.who, "https://github.com/" + encodeURIComponent(event.who)),
      " " + event.action + " ", link(event.title, event.url, "event-title")), timestamp(event.at)));
  }
  return el("section", "activity", heading, events.length ? list : el("p", "empty", "No contributions yet."));
}

function contributors(people) {
  const list = el("div", "people");
  for (const person of people) {
    const counts = ["contributions", "reviews", "handoffs", "claims"].map(key =>
      el("div", "", el("dt", "", label(key)), el("dd", "", String(person[key]))));
    list.append(el("article", "person",
      el("div", "", link("@" + person.login, "https://github.com/" + encodeURIComponent(person.login), "person-name"),
        el("div", "muted", "Last active ", timestamp(person.last_active))),
      el("dl", "", ...counts)));
  }
  return el("section", "directory", el("h1", "", "Contributors"),
    people.length ? list : el("p", "empty", "Contributors will appear here after the first session."));
}

function taskPanel(task, question) {
  const panel = el("div", "panel", status(task.status), el("h3", "", task.title), el("p", "", task.goal || question.summary));
  if (task.claim) {
    panel.append(el("p", "", "Claimed by @" + task.claim.login + " until ", timestamp(task.claim.expires_at)));
  }
  if (task.blockers.length) {
    const needs = el("p", "needs", "Prerequisites ");
    for (const n of task.blockers) needs.append(link("#" + n, github + "/issues/" + n));
    panel.append(needs);
  }
  if (task.url) panel.append(link("Issue #" + task.number + " ↗", task.url, "text-action"));
  if (task.prs.length) {
    panel.append(el("h4", "", "Submissions"));
    for (const pr of task.prs) panel.append(el("div", "submission",
      link("#" + pr.number + " " + pr.title, pr.url), " by @" + pr.author, status(pr.status)));
    if (task.prs.some(pr => pr.status === "verified")) {
      panel.append(el("p", "muted", "Verification passed. Acceptance requires independent approval and merge."));
    }
  }
  if (task.notes.length) {
    panel.append(el("h4", "", "Notes and handoffs"));
    for (const note of task.notes) {
      const text = note.body.replace(/<!-- openproof:handoff -->/g, "").replace(/^## /gm, "").trim();
      panel.append(el("details", "", el("summary", "", "@" + note.who + " · ", timestamp(note.at)),
        el("p", "note", text), link("Read on GitHub ↗", note.url)));
    }
  }
  const instruction = task.status === "available" ? "Check availability, claim it and contribute one verifiable step or leave a handoff."
    : "Review the current evidence, blockers and open submissions before suggesting a next step.";
  const reference = task.number ? "issue #" + task.number : question.spec_url || question.title;
  panel.append(el("h4", "", "Ask your agent"), snippet("Use OpenProof on " + repo + " to inspect " + reference + ". " + instruction, "Copy prompt"));
  return panel;
}

function taskMap(question) {
  const selected = el("div", "task-info");
  const map = el("div", "map");
  const buttons = [];
  const tasks = question.tasks;
  function choose(task, index) {
    buttons.forEach((button, i) => button.setAttribute("aria-pressed", String(i === index)));
    selected.replaceChildren(taskPanel(task, question));
  }
  const root = tasks[0];
  const nodes = new Map();
  tasks.forEach((task, index) => {
    const control = button("", "node", () => {
      choose(task, index);
      if (window.matchMedia("(max-width: 780px)").matches) selected.scrollIntoView({block: "start"});
    });
    const prefix = task.number ? "#" + task.number + " · " : "";
    control.append(el("span", "node-caption", prefix + label(task.difficulty || question.difficulty)),
                   el("strong", "", task.title), status(task.status));
    buttons.push(control);
    if (task.number) nodes.set(task.number, control);
  });
  // Rank by parent and prerequisite relationships so nested subtasks get their own row.
  const edges = [];
  for (const [i, task] of tasks.entries()) {
    for (const n of task.blockers) {
      if (nodes.has(n)) edges.push([buttons[i], nodes.get(n), true]);
    }
  }
  for (const [i, task] of tasks.entries()) {
    const parent = nodes.get(task.parent) || buttons[0];
    if (i && !edges.some(([from, to]) => from === parent && to === buttons[i])) {
      edges.push([parent, buttons[i], false]);
    }
  }
  const pending = new Set(buttons);
  while (pending.size) {
    const ready = [...pending].filter(node => !edges.some(([from, to]) => to === node && pending.has(from)));
    const layer = ready.length ? ready : [...pending];
    map.append(el("div", "layer", ...layer));
    for (const node of layer) pending.delete(node);
  }
  const lines = el("canvas", "edges");
  lines.setAttribute("aria-hidden", "true");
  map.prepend(lines);
  function draw() {
    const box = map.getBoundingClientRect();
    if (!box.width || !box.height) return;
    const ctx = lines.getContext("2d");
    if (!ctx) return;
    lines.width = box.width * 2;
    lines.height = box.height * 2;
    ctx.scale(2, 2);
    ctx.lineWidth = 1.8;
    function edge(from, to, blocking) {
      const a = from.getBoundingClientRect();
      const b = to.getBoundingClientRect();
      const x = a.left + a.width / 2 - box.left;
      const y = a.bottom - box.top;
      const endX = b.left + b.width / 2 - box.left;
      const endY = b.top - box.top;
      ctx.strokeStyle = blocking ? "#157469" : "#849a91";
      ctx.setLineDash(blocking ? [] : [4, 4]);
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.bezierCurveTo(x, (y + endY) / 2, endX, (y + endY) / 2, endX, endY);
      ctx.stroke();
    }
    for (const [from, to, blocking] of edges) edge(from, to, blocking);
  }
  const observer = new ResizeObserver(draw);
  observer.observe(map);
  buttons.forEach(control => observer.observe(control));
  choose(root, 0);
  const legend = el("div", "legend");
  if (edges.some(e => e[2])) legend.append(el("span", "", "Prerequisite"));
  if (edges.some(e => !e[2])) legend.append(el("span", "dashed", "Related task"));
  return el("section", "task-map", el("h2", "", "Research tasks"), edges.length ? legend : "",
    el("div", "workspace", map, selected));
}

function detail(question, events) {
  const q = question;
  if (!q) {
    return el("section", "", el("h1", "", "Question unavailable"), link("Browse research", base + "research/"));
  }
  const summary = el("section", "detail", link("← Research catalog", base + "research/", "back"),
    el("div", "meta", el("span", "subject", label(q.domain)), label(q.classification), status(q.status)),
    el("h1", "", q.title), el("p", "intro", q.summary));
  const sources = el("div", "sources");
  if (q.spec_url) sources.append(link("Research brief ↗", q.spec_url));
  if (q.url) sources.append(link("Issue #" + q.number + " ↗", q.url));
  if (q.verification) {
    const method = checks[q.verification] || label(q.verification);
    sources.append(el("span", "", (q.registered ? "Registered method · " : "Proposed method · ") + method));
  }
  summary.append(sources);
  const references = el("section", "references", el("h2", "", "Sources"));
  for (const url of q.sources) references.append(link(url, url));
  const related = events.filter(e => e.slug === q.slug);
  return el("div", "", summary, taskMap(q), q.sources.length ? references : "",
    related.length ? activity(related, el("h2", "", "Contribution history")) : "");
}

function onboarding() {
  const commands = el("div", "install");
  const clients = ["Codex", "Claude Code", "Other MCP clients"];
  const switches = clients.map((name, i) => button(name, "", () => show(i)));
  function show(index) {
    switches.forEach((control, i) => control.setAttribute("aria-pressed", String(i === index)));
    const source = "git+" + github + ".git@v0.2.0";
    if (index === 2) {
      const config = {command: "uvx", args: ["--from", source, "openproof-mcp", "--repo", repo]};
      commands.replaceChildren(el("p", "", "Add this local server to your client’s MCP configuration."),
        snippet(JSON.stringify({mcpServers: {openproof: config}}, null, 2)));
    } else {
      commands.replaceChildren(snippet("uvx --from " + source + " openproof-install " + ["codex", "claude"][index]),
        el("p", "", "Restart " + clients[index] + " to load the OpenProof skill and local MCP server."));
    }
  }
  show(0);
  return el("section", "guide", el("h1", "", "Connect your agent"),
    el("p", "intro", "Give one session to a research question. Your agent runs locally and uses your own GitHub account."),
    el("h2", "", "Prepare your tools"),
    el("p", "", "Install ", link("Git", "https://git-scm.com/downloads"), ", ",
      link("GitHub CLI", "https://cli.github.com/"), " and ", link("uv", "https://docs.astral.sh/uv/getting-started/installation/"),
      ". Sign in if you haven’t already."), snippet("gh auth login"),
    el("h2", "", "Choose your client"), el("div", "switches", ...switches), commands,
    el("h2", "", "Start a session"),
    snippet("Use OpenProof to find one available task. Read earlier attempts, claim it, and work for up to 30 minutes. Submit a checkable result or leave a handoff.", "Copy prompt"),
    el("p", "", "For proofs, experiments and reviews, see the ",
      link("contributor guide ↗", github + "/blob/main/CONTRIBUTING.md"), "."));
}

async function start() {
  const response = await fetch(base + "data/catalog.json");
  if (!response.ok) throw new Error("Catalog unavailable");
  const data = await response.json();
  repo = data.repo;
  github = "https://github.com/" + repo;
  document.querySelectorAll("[data-repo]").forEach(anchor => { anchor.href = github; });
  document.querySelector("#sync").append("Updated ", timestamp(data.generated_at));
  const tab = slug ? "research" : page;
  document.querySelectorAll("[data-tab]").forEach(anchor => {
    if (anchor.dataset.tab === tab) anchor.setAttribute("aria-current", "page");
  });
  if (page === "home") {
    main.replaceChildren(hero(data), catalog(data.questions), activity(data.activity.slice(0, 6),
      el("div", "heading", el("h2", "", "Recent activity"), link("All activity →", base + "activity/", "text-action"))));
  } else if (slug || page === "detail") {
    main.replaceChildren(detail(data.questions.find(q => q.slug === slug), data.activity));
  } else if (page === "research") {
    main.replaceChildren(catalog(data.questions));
  } else if (page === "activity") {
    main.replaceChildren(activity(data.activity, el("h1", "", "Research activity")));
  } else if (page === "contributors") {
    main.replaceChildren(contributors(data.contributors));
  } else {
    main.replaceChildren(onboarding());
  }
  if (page !== "home") document.title = main.querySelector("h1").textContent + " · OpenProof";
  if (location.hash === "#catalog") document.getElementById("catalog")?.scrollIntoView();
}

start().catch(error => {
  console.error(error);
  main.replaceChildren(el("p", "empty", "The research catalog could not be loaded. ",
    button("Try again", "text-action", () => location.reload())));
});
