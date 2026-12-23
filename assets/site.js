// Enhancements only: every fact is already in the HTML, and this script reads it from there.
// The words of the descriptions, which only the search needs, come from search.json.
const $ = id => document.getElementById(id);
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const say = text => { $("say").textContent = text; };
const make = (tag, props, ...children) => {
  const element = Object.assign(document.createElement(tag), props);
  element.append(...children);
  return element;
};
// An active filter: pressing it removes the filter.
const chip = (text, undo) => {
  const button = make("button", { type: "button", ariaLabel: `Remove filter: ${text}` }, text, make("span", {}, "×"));
  button.addEventListener("click", undo);
  return button;
};
const chips = (list, clear) => {
  if (list.length > 1) {
    list.push(make("button", { type: "button", className: "all" }, "Clear all"));
    list.at(-1).addEventListener("click", clear);
  }
  $("chips").replaceChildren(...list);
};
// The text of a column head becomes a button that sorts.
const sortable = (head, sort) => {
  const button = make("button", { type: "button" }, ...head.childNodes);
  button.addEventListener("click", sort);
  head.append(button);
};

const theme = $("theme"), root = document.documentElement;
const label = () => { theme.title = theme.ariaLabel = root.dataset.theme === "light" ? "Dark theme" : "Light theme"; };
theme.addEventListener("click", () => {
  root.dataset.theme = root.dataset.theme === "light" ? "dark" : "light";
  document.querySelector("[name=theme-color]").content = getComputedStyle(root).getPropertyValue("--page").trim();
  try { localStorage.rebuildCommonsTheme = root.dataset.theme; } catch {}
  label();
});
label();
$("menu").addEventListener("click", ({ currentTarget }) => currentTarget.hidePopover?.());

// Apply a change, then slide each row from where it was. A new change starts from wherever the rows are.
function glide(rows, change) {
  const tops = () => rows.map(row => row.hidden ? null : row.getBoundingClientRect().top);
  const before = tops();
  for (const row of rows) for (const motion of row.getAnimations()) if (!(motion instanceof CSSTransition)) motion.cancel();
  change();
  if (calm.matches) return;
  const after = tops();
  rows.forEach((row, i) => {
    if (after[i] === null || after[i] === before[i]) return;
    const from = before[i] === null ? { opacity: 0 } : { transform: `translateY(${before[i] - after[i]}px)` };
    row.animate([from, {}], { duration: 280, easing: "cubic-bezier(.2,.8,.2,1)" });
  });
}

// Accents do not matter in a search.
const plain = text => text.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "");

// Home: the search and the bars of the charts choose the rows, the column heads order them, and the address holds it all.
const index = $("index");
if (index) {
  const STEP = 25, FIRST = 3, OTHER = "Other languages";
  const q = $("q"), charts = $("charts"), heads = [...index.tHead.rows[0].cells];
  const COLUMNS = heads.map(head => head.dataset.key);
  const all = [...index.tBodies[0].rows].map(row => {
    const name = row.querySelector(".name").textContent, { category, language, updated, keywords } = row.dataset;
    return {
      row, category: [category], language: language.split("|").filter(Boolean), updated: [updated],
      name: plain(name), names: plain(row.cells[0].textContent), words: plain(`${row.cells[0].textContent} ${category} ${keywords}`),
      keys: [...row.cells].map((cell, i) => !i ? name : COLUMNS[i] === "updated" ? cell.dataset.sort : cell.dataset.sort && +cell.dataset.sort),
    };
  });
  const tally = (items, chart) => {
    const counts = {};
    for (const item of items) for (const value of item[chart]) counts[value] = (counts[value] || 0) + 1;
    return counts;
  };
  const ranked = chart => Object.entries(tally(all, chart)).sort((a, b) => b[1] - a[1]).map(([value]) => value);
  const common = ranked("language").slice(0, 8);
  for (const item of all) if (item.language.some(value => !common.includes(value))) item.language.push(OTHER);
  const options = { category: ranked("category"), language: [...common, OTHER], updated: ["Last 7 days", "8 to 30 days", "1 to 12 months", "Over a year"] };
  const chosen = {};
  let sorted, down, limit;

  const bars = Object.entries(options).map(([chart, values]) => {
    const buttons = values.map(value => {
      const bar = make("button", { type: "button" }, make("span", {}, value), make("i"), make("b"));
      bar.addEventListener("click", () => { chosen[chart] = chosen[chart] === value ? "" : value; change(); });
      return bar;
    });
    $(chart).append(...buttons);
    return [chart, values, buttons];
  });
  if (options.category.length > 8) {
    const every = make("button", { type: "button", ariaExpanded: "false" }, `Show all ${options.category.length}`);
    every.addEventListener("click", () => {
      const short = $("category").classList.toggle("short");
      every.ariaExpanded = !short;
      every.textContent = short ? `Show all ${options.category.length}` : "Show fewer";
    });
    $("category").classList.add("short");
    $("category").after(every);
  }

  function draw() {
    const words = plain(q.value).split(/\s+/).filter(Boolean);
    // A chart ignores its own filter, so that its other bars show what they would give.
    const says = (item, field) => words.every(word => item[field].includes(word));
    const fits = (item, except) => says(item, "words")
      && bars.every(([chart]) => chart === except || !chosen[chart] || item[chart].includes(chosen[chart]));
    for (const [chart, values, buttons] of bars) {
      const counts = tally(all.filter(item => fits(item, chart)), chart);
      const most = Math.max(1, ...values.map(value => counts[value] || 0));
      buttons.forEach((bar, i) => {
        const n = counts[values[i]] || 0;
        bar.ariaPressed = chosen[chart] === values[i];
        bar.disabled = !n && chosen[chart] !== values[i];
        bar.ariaLabel = `${values[i]}: ${n} software`;
        bar.children[1].style.width = `${n / most * 100}%`;
        bar.children[2].textContent = n;
      });
    }
    // Unknown values come last in both directions.
    const missing = item => item.keys[sorted] === undefined;
    const found = all.filter(item => fits(item));
    // In a search, a match in the name of the software comes first, then in the names of its projects, then elsewhere.
    for (const item of found) item.rank = ["name", "names", "words"].findIndex(field => says(item, field));
    found.sort((a, b) => {
      const [x, y] = [a.keys[sorted], b.keys[sorted]];
      return a.rank - b.rank || missing(a) - missing(b) || (down ? -1 : 1) * (sorted ? (x > y) - (x < y) : x.localeCompare(y, "en", { sensitivity: "base" }));
    });
    index.tBodies[0].replaceChildren(...found.slice(0, limit).map(item => item.row));
    index.hidden = !found.length;
    $("none").hidden = found.length > 0;
    $("more").hidden = found.length <= limit;
    heads.forEach((head, i) => { head.ariaSort = i === sorted ? (down ? "descending" : "ascending") : null; });
    const projects = new Set(found.flatMap(item => item.row.dataset.projects.split(" "))).size; // one can be under several software
    $("total").textContent = !found.length ? "Nothing found" : `${found.length.toLocaleString("en")} software, ${projects.toLocaleString("en")} project${projects === 1 ? "" : "s"}`;
    const active = bars.filter(([chart]) => chosen[chart]);
    chips(active.map(([chart]) => chip(chosen[chart], () => { chosen[chart] = ""; change(); $("total").focus(); })),
      () => { for (const [chart] of bars) chosen[chart] = ""; change(); $("total").focus(); });
  }

  const address = () => {
    const query = new URLSearchParams();
    if (q.value.trim()) query.set("q", q.value.trim());
    for (const [chart] of bars) if (chosen[chart]) query.set(chart, chosen[chart]);
    if (sorted !== FIRST || !down) { query.set("sort", COLUMNS[sorted]); query.set("order", down ? "desc" : "asc"); }
    return query.size ? `?${query}` : location.pathname;
  };
  function change(method = "pushState") {
    limit = STEP;
    draw();
    say($("total").textContent);
    history[method](null, "", address());
  }
  // Loaded when a search starts, so that the page stays light. Until then, names and keywords are searched.
  let described;
  const describe = () => {
    described ||= fetch("search.json").then(reply => reply.json()).then(words => {
      for (const item of all) item.words += ` ${plain(words[item.row.querySelector(".name").getAttribute("href").split("/")[1]] || "")}`;
      if (q.value.trim()) { draw(); say($("total").textContent); }
    }).catch(() => { described = null; });
  };
  // A search shows its results right under the field; the charts stay one press away.
  const browse = open => { charts.hidden = !open; $("filter").hidden = !q.value; $("filter").ariaExpanded = open; };
  function read() {
    const query = new URLSearchParams(location.search);
    q.value = query.get("q") || "";
    for (const [chart] of bars) chosen[chart] = query.get(chart) || "";
    sorted = COLUMNS.includes(query.get("sort")) ? COLUMNS.indexOf(query.get("sort")) : FIRST;
    down = query.has("order") ? query.get("order") === "desc" : sorted > 0;
    limit = history.state?.limit || STEP;
    browse(!q.value);
    draw();
    if (q.value) describe();
  }

  heads.forEach((head, i) => sortable(head, () => { down = sorted === i ? !down : i > 0; sorted = i; change(); }));
  q.addEventListener("focus", describe);
  q.addEventListener("input", () => { describe(); if (!q.value !== $("filter").hidden) browse(!q.value); change("replaceState"); });
  q.addEventListener("keydown", event => { if (event.key === "Enter" && q.value) $("total").focus(); });
  $("filter").addEventListener("click", () => browse(charts.hidden));
  $("more").addEventListener("click", () => {
    const next = limit;
    limit *= 2;
    draw();
    history.replaceState({ limit }, "");
    index.tBodies[0].rows[next].querySelector("a").focus({ preventScroll: true });
  });
  addEventListener("keydown", event => {
    if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey || event.target.matches("input, select")) return;
    event.preventDefault();
    q.focus();
  });
  addEventListener("popstate", read);
  read();
}

// What the projects say about features: the rows most of them state, then all by group; a column for each project shown above.
const grid = $("grid"), rest = $("rest");
if (rest) {
  const every = rest.textContent;
  const fold = short => {
    grid.classList.toggle("short", short);
    rest.ariaExpanded = !short;
    rest.textContent = short ? every : "Show fewer features";
  };
  rest.addEventListener("click", () => fold(!grid.classList.contains("short")));
  fold(true);
}
// On a phone the rows are laid out as grids: the roles keep it a table for screen readers.
if (grid) {
  grid.role = "table";
  for (const part of [grid.tHead, ...grid.tBodies]) part.role = "rowgroup";
  for (const row of grid.rows) {
    row.role = "row";
    for (const cell of row.cells) cell.role = cell.tagName === "TD" ? "cell" : cell.scope === "col" ? "columnheader" : "rowheader";
  }
}
function follow(repos) {
  if (!grid) return;
  const heads = [...grid.tHead.rows[0].cells].slice(1), out = heads.map(head => !repos.includes(head.dataset.repo));
  const shown = out.filter(gone => !gone).length, total = `${heads.length} project${heads.length === 1 ? "" : "s"} read`;
  for (const row of grid.rows) {
    if (row.matches(".group")) row.cells[0].colSpan = shown + 1;
    else out.forEach((gone, i) => { row.cells[i + 1].hidden = gone; });
  }
  $("features").hidden = !repos.length;
  grid.parentElement.hidden = !shown;
  if (rest) rest.hidden = !shown;
  $("columns").textContent = shown === heads.length ? total : `Showing ${shown} of ${total}`;
  const unread = $("unread");
  if (!unread) return; // every project was read
  const names = [...unread.querySelectorAll("li")];
  for (const item of names) item.hidden = !repos.includes(item.dataset.repo);
  const n = names.filter(item => !item.hidden).length;
  if (n) $("columns").textContent += `, ${n} not read`;
  unread.hidden = !n;
  unread.open = n < 5;
  unread.firstElementChild.textContent = `${n} project${n === 1 ? "" : "s"} not read: features unknown`;
}
// Browsers leave a focused answer where it is even when the sticky names cover it.
grid?.addEventListener("focusin", ({ target }) => { if (target.matches(".open")) target.scrollIntoView({ block: "nearest", inline: "nearest" }); });

// Page of one software: one table, shown as a list, in full, or turned on its side for the projects chosen.
const list = $("list");
if (list) {
  const MAX = 4;
  const title = document.title;
  const heads = [...list.tHead.rows[0].cells];
  const families = [...list.tBodies]; // by name, a derived project stays under the one it is based on
  const rows = [...list.querySelectorAll("tbody tr")];
  const members = families.map(family => [...family.rows]);
  const alone = rows.map(() => make("tbody", { role: "rowgroup" })); // by any other value, each project has its own place
  const name = row => row.querySelector(".name").textContent;
  const kindOf = row => row.querySelector(".kind") ? "Alternative" : "Rebuild";
  const box = row => row.querySelector(".pick input");
  const fact = (row, label) => row.querySelector(`[data-label="${CSS.escape(label)}"]`);
  const filters = $("filters"), versus = $("versus");
  const kinds = [...document.querySelectorAll("#kind button")]; // only on a page with both kinds
  let picked = rows.filter(row => box(row).checked); // the browser may restore ticks and filters
  // The feature table shows the projects picked, else those that the filters leave.
  const features = () => follow((picked.length ? picked : rows.filter(row => !row.hidden)).map(row => box(row).value));

  // The table shows the short answer; it opens the full one, with its source.
  for (const { parentElement: cell } of list.querySelectorAll("td > .source")) {
    const short = cell.firstElementChild.cloneNode(true);
    const full = make("div", { popover: "auto", className: "full" }, ...cell.childNodes);
    cell.append(make("button", { type: "button", className: "open", popoverTargetElement: full }, short), full);
  }

  // Browsers leave a focused cell where it is even when the sticky names cover it.
  list.addEventListener("focusin", ({ target }) => {
    if (target.closest("td:not(.pick)")) target.scrollIntoView({ block: "nearest", inline: "nearest" });
  });

  // Sort from the column headers. A project that does not state the value comes last in both directions.
  let sorted = heads[1], down = false;
  const key = row => {
    const cell = row.cells[heads.indexOf(sorted)];
    return sorted === heads[1] ? name(row) : cell.querySelector(".none") ? "" : cell.dataset.sort ?? cell.textContent;
  };
  const order = (a, b) => {
    const [x, y] = [a, b].map(group => key([...group.rows].find(row => !row.hidden) || group.rows[0]));
    return !x - !y || (down ? -1 : 1) * x.localeCompare(y, "en", { numeric: true });
  };
  const keyed = heads.map((_, i) => rows.some(row => row.cells[i].dataset.sort)); // dates, counts and answers: the most comes first
  heads.forEach((head, i) => {
    if (!i || ("plain" in head.dataset && !keyed[i])) return;
    filters.sort.append(new Option(head.textContent, i));
    sortable(head, () => {
      down = sorted === head ? !down : keyed[i];
      sorted = head;
      update();
    });
  });

  function arrange() {
    // A test answers "Yes", "Partial", "No" or "Not stated"; a row stays only when every answer is yes.
    const active = [...filters.querySelectorAll(":checked[name]")];
    const tests = active.map(({ name, value }) => row => name === "yes" ? fact(row, value).querySelector("span").textContent
      : name === "downloads" ? ("files" in row.dataset ? "Yes" : "No")
      : row.matches(".child") ? "No" : "Yes");
    const system = filters.system.value;
    const license = filters.license.value;
    const kind = kinds.find(button => button.ariaPressed === "true")?.value;
    if (kind) tests.push(row => kindOf(row) === kind ? "Yes" : "No");
    if (system) tests.push(row => fact(row, "Systems").textContent.split(", ").includes(system) ? "Yes" : "Not stated");
    if (license) tests.push(row => fact(row, "License").textContent.split(" or ").includes(license) ? "Yes" : "No");

    let shown = 0, unsure = 0;
    glide(rows, () => {
      for (const row of rows) {
        const answers = tests.map(test => test(row));
        row.hidden = answers.some(answer => answer !== "Yes");
        if (!row.hidden) shown++;
        else if (!answers.includes("No")) unsure++;
      }
      // The longest bar is the largest count still shown.
      for (const label of ["Stars", "Downloads"]) {
        const cells = rows.filter(row => !row.hidden).map(row => fact(row, label)).filter(cell => +cell.dataset.sort);
        const most = Math.max(...cells.map(cell => +cell.dataset.sort));
        for (const cell of cells) cell.style.setProperty("--share", `${100 * cell.dataset.sort / most}%`);
      }
      const [groups, others] = sorted === heads[1] ? [families, alone] : [alone, families];
      groups.forEach((group, i) => group.append(...(groups === families ? members[i] : [rows[i]])));
      for (const group of others) group.remove();
      list.append(...[...groups].sort(order));
    });
    list.hidden = !shown;
    for (const head of heads) head.ariaSort = head === sorted ? (down ? "descending" : "ascending") : null;
    filters.sort.value = heads.indexOf(sorted);
    $("rebuilds").textContent = !tests.length ? `${rows.length} project${rows.length === 1 ? "" : "s"}`
      : `${shown} of ${rows.length} match` + (unsure ? `, ${unsure} partial or not stated` : "");

    // The active filters stay visible while the panel is closed.
    const after = undo => () => { undo(); update(); $("filter").focus(); };
    chips([...[filters.system, filters.license].filter(choice => choice.value).map(choice => chip(choice.selectedOptions[0].textContent, after(() => { choice.value = ""; }))),
      ...active.map(input => chip(input.value, after(() => { input.checked = false; })))], after(() => filters.reset()));
    features();
  }
  const update = () => { arrange(); say($("rebuilds").textContent); };
  filters.addEventListener("change", ({ target }) => {
    if (target === filters.sort) { sorted = heads[target.value]; down = keyed[target.value]; }
    update();
  });
  for (const button of kinds) button.addEventListener("click", () => {
    for (const other of kinds) other.ariaPressed = other === button;
    update();
  });
  filters.addEventListener("submit", event => event.preventDefault());

  // The choice of projects. The address holds the view and the comparison, so both can be shared.
  const inTable = () => root.dataset.view === "table";
  const address = (comparing, table = inTable()) => {
    const query = [table && "view=table", comparing && "compare=" + picked.map(row => box(row).value).join(",")].filter(Boolean);
    return query.length ? "?" + query.join("&") : location.pathname;
  };
  function choose() {
    for (const row of rows) {
      const place = picked.indexOf(row);
      box(row).checked = place >= 0;
      row.querySelector(".name").style.viewTransitionName = place < 0 ? "" : `pick-${place}`;
    }
    $("tray").hidden = !picked.length || !$("comparison").hidden;
    $("chosen").textContent = picked.map(name).join(", ") + (picked.length < 2 ? ". Choose one more to compare." : "");
    $("compare").hidden = picked.length < 2;
    $("compare").textContent = `Compare ${picked.length}`;
    $("compare").href = address(true);
    features();
  }
  list.addEventListener("change", ({ target }) => {
    const row = target.closest("tr");
    if (target.checked && picked.length === MAX) {
      target.checked = false;
      $("chosen").textContent = `You can compare up to ${MAX} projects. Remove one to add ${name(row)}.`;
      return say($("chosen").textContent);
    }
    picked = target.checked ? [...picked, row] : picked.filter(other => other !== row);
    choose();
    say(`${name(row)} ${target.checked ? "added" : "removed"}. ${picked.length} of ${MAX} chosen.`);
  });
  $("clear").addEventListener("click", () => { picked = []; choose(); say("No project chosen."); $("rebuilds").focus(); });

  // The comparison copies the cells of the table, in full: one line per column, one column per project.
  function compare() {
    const projects = picked.map((row, i) => {
      const heading = row.querySelector(".name").cloneNode(true);
      heading.style.viewTransitionName = `pick-${i}`;
      const remove = make("button", { type: "button", ariaLabel: `Remove ${name(row)}` }, "Remove");
      remove.addEventListener("click", () => {
        picked = picked.filter(other => other !== row);
        go("replaceState", address(picked.length > 1));
        say(`${name(row)} removed. ${picked.length} of ${MAX} chosen.`);
      });
      return make("th", { role: "columnheader", scope: "col" }, heading, " ", remove);
    });
    const lines = heads.slice(2).map(head => [head.textContent, "plain" in head.dataset]);
    lines.splice(1, 0, ["Kind", false], ["Note", true], ["Based on", false]);
    const body = make("tbody", { role: "rowgroup" }, ...lines.map(([label, plain]) => {
      const cells = picked.map(row => {
        const source = fact(row, label);
        const nodes = source ? [...(source.querySelector("[popover]") || source).childNodes].map(node => node.cloneNode(true)) : [];
        const cell = make("td", { role: "cell", className: label === "Based on" && source ? "derived" : "" }, ...nodes);
        if (label === "Based on" && !source) cell.append("Independent");
        if (label === "Kind" && !source) cell.append("Rebuild");
        cell.dataset.label = name(row);
        return cell;
      });
      const same = new Set(cells.map(cell => (cell.querySelector(".yes, .partial, .no") || cell).textContent)).size === 1;
      return make("tr", { role: "row", className: plain ? "" : same ? "same" : "differs", hidden: !cells.some(cell => cell.textContent) },
        make("th", { role: "rowheader", scope: "row" }, label), ...cells);
    }));
    versus.replaceChildren(make("thead", { role: "rowgroup" }, make("tr", { role: "row" }, make("td", { role: "cell" }), ...projects)), body);
    $("compared").textContent = `Comparing ${picked.length} projects`;
  }
  $("only").addEventListener("change", ({ target }) => versus.classList.toggle("only", target.checked));
  versus.classList.toggle("only", $("only").checked);

  // Show what the address asks for: the list, the table or a comparison.
  function show() {
    const query = new URLSearchParams(location.search);
    const ids = [...new Set((query.get("compare") || "").toLowerCase().split(",").filter(Boolean))];
    const found = ids.map(id => rows.find(row => box(row).value.toLowerCase() === id)).filter(Boolean).slice(0, MAX);
    if (ids.length) picked = found;
    const comparing = found.length > 1;
    root.dataset.view = query.get("view") === "table" ? "table" : "list";
    $("as-table").ariaCurrent = inTable() ? "true" : null;
    $("as-list").ariaCurrent = inTable() ? null : "true";
    $("notice").hidden = found.length === ids.length;
    $("all").hidden = comparing;
    $("comparison").hidden = !comparing;
    if (comparing) compare();
    choose();
    document.title = comparing ? `${picked.map(name).join(", ")} compared: Rebuild Commons` : title;
  }
  function go(method, url, jump = true) {
    history[method](null, "", url);
    const change = () => {
      show();
      if (!jump) return;
      const heading = $($("all").hidden ? "compared" : "rebuilds");
      heading.focus({ preventScroll: true });
      heading.closest("section").scrollIntoView();
    };
    calm.matches || !document.startViewTransition ? change() : document.startViewTransition(change);
  }
  const lead = (link, url, jump) => $(link).addEventListener("click", event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    go("pushState", url(), jump);
  });
  lead("compare", () => address(true));
  lead("back", () => address(false));
  lead("as-list", () => address(false, false), false);
  lead("as-table", () => address(false, true), false);
  addEventListener("popstate", show); // no animation here: the browser restores the scroll position itself

  arrange();
  show();
}
