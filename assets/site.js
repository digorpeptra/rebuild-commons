// Enhancements only: every fact is already in the HTML, and this script reads it from there.
const $ = id => document.getElementById(id);
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const say = text => { $("say").textContent = text; };

const theme = $("theme"), root = document.documentElement;
const label = () => { theme.textContent = root.dataset.theme === "light" ? "Dark" : "Light"; theme.ariaLabel = `${theme.textContent} theme`; };
theme.addEventListener("click", () => {
  root.dataset.theme = root.dataset.theme === "light" ? "dark" : "light";
  document.querySelector("[name=theme-color]").content = getComputedStyle(root).getPropertyValue("--paper").trim();
  try { localStorage.rebuildCommonsTheme = root.dataset.theme; } catch {}
  label();
});
label();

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

// Home: search, and the name of a software becoming the title of its page (and back).
const q = $("q");
if (q) {
  const rows = [...document.querySelectorAll(".targets li")];
  const search = () => {
    const words = q.value.toLowerCase().split(/\s+/).filter(Boolean);
    glide(rows, () => { for (const row of rows) row.hidden = !words.every(w => row.dataset.words.includes(w)); });
    const shown = rows.filter(row => !row.hidden).length;
    $("none").hidden = shown > 0;
    say(words.length ? `${shown} found` : "");
  };
  q.addEventListener("input", search);
  addEventListener("keydown", event => {
    if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey || event.target.matches("input, select")) return;
    event.preventDefault();
    q.focus();
  });
  if (q.value) search(); // restored by the browser

  const morph = (event, url) => {
    const link = event.viewTransition && rows.map(row => row.querySelector("a")).find(a => a.pathname === new URL(url).pathname);
    if (link) link.style.viewTransitionName = "title";
  };
  addEventListener("pageswap", event => event.activation && morph(event, event.activation.entry.url));
  addEventListener("pagereveal", event => window.navigation?.activation?.from?.url && morph(event, navigation.activation.from.url));
}

// Target page: one table, shown as a short list, in full, or turned on its side for the projects chosen.
const list = $("list");
if (list) {
  const MAX = 4;
  const title = document.title;
  const heads = [...list.tHead.rows[0].cells];
  const families = [...list.tBodies]; // a derived project always moves with the one it is based on
  const rows = [...list.querySelectorAll("tbody tr")];
  const name = row => row.querySelector(".name").textContent;
  const box = row => row.querySelector(".pick input");
  const fact = (row, label) => row.querySelector(`[data-label="${CSS.escape(label)}"]`);
  const filters = $("filters"), versus = $("versus");
  let picked = rows.filter(row => box(row).checked); // the browser may restore ticks and filters
  const make = (tag, props, ...children) => {
    const element = Object.assign(document.createElement(tag), props);
    element.append(...children);
    return element;
  };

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
    const [x, y] = [a, b].map(family => key([...family.rows].find(row => !row.hidden) || family.rows[0]));
    return !x - !y || (down ? -1 : 1) * x.localeCompare(y, "en", { numeric: true }) || families.indexOf(a) - families.indexOf(b);
  };
  heads.forEach((head, i) => {
    const keyed = rows.some(row => row.cells[i].dataset.sort); // dates, counts and answers: the most comes first
    if (!i || ("plain" in head.dataset && !keyed)) return;
    const button = make("button", { type: "button" }, ...head.childNodes);
    button.addEventListener("click", () => {
      down = sorted === head ? !down : keyed;
      sorted = head;
      update();
    });
    head.append(button);
  });

  function arrange() {
    // A test answers "Yes", "Partial", "No" or "Not stated"; a row stays only when every answer is yes.
    const active = [...filters.querySelectorAll(":checked[name]")];
    const tests = active.map(({ name, value }) => row => name === "yes" ? fact(row, value).querySelector("span").textContent
      : name === "downloads" ? (fact(row, "Latest release").matches(":has(a)") && !fact(row, "Latest release").textContent.includes("no files") ? "Yes" : "No")
      : row.matches(".child") ? "No" : "Yes");
    const system = filters.system.value;
    const license = filters.license.value;
    if (system) tests.push(row => (fact(row, system) ? fact(row, system).textContent === "Yes"
      : fact(row, "Other systems").textContent.split(", ").includes(system)) ? "Yes" : "Not stated");
    if (license) tests.push(row => fact(row, "License").textContent.split(" OR ").includes(license) ? "Yes" : "No");

    let shown = 0, unsure = 0;
    glide(rows, () => {
      for (const row of rows) {
        const answers = tests.map(test => test(row));
        row.hidden = answers.some(answer => answer !== "Yes");
        if (!row.hidden) shown++;
        else if (!answers.includes("No")) unsure++;
      }
      list.append(...[...families].sort(order));
    });
    list.hidden = !shown;
    for (const head of heads) head.ariaSort = head === sorted ? (down ? "descending" : "ascending") : null;
    $("count").textContent = !tests.length ? `${rows.length} project${rows.length === 1 ? "" : "s"}`
      : `${shown} of ${rows.length} match` + (unsure ? `, ${unsure} partial or not stated` : "");

    // The active filters stay visible while the panel is closed; each one is a button that removes it.
    const drop = (text, name, undo) => {
      const button = make("button", { type: "button", ariaLabel: name }, text);
      button.addEventListener("click", () => { undo(); update(); $("filter").focus(); });
      return button;
    };
    const buttons = [filters.system, filters.license].filter(choice => choice.value)
      .map(choice => drop(`${choice.value} ×`, `Remove filter: ${choice.value}`, () => { choice.value = ""; }));
    buttons.push(...active.map(input => drop(`${input.value} ×`, `Remove filter: ${input.value}`, () => { input.checked = false; })));
    if (buttons.length > 1) buttons.push(drop("Reset", "Reset filters", () => filters.reset()));
    $("active").replaceChildren(...buttons);
  }
  const update = () => { arrange(); say($("count").textContent); };
  filters.addEventListener("change", update);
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
    lines.splice(1, 0, ["Note", true], ["Based on", false]);
    const body = make("tbody", { role: "rowgroup" }, ...lines.map(([label, plain]) => {
      const cells = picked.map(row => {
        const source = fact(row, label);
        const nodes = source ? [...(source.querySelector("[popover]") || source).childNodes].map(node => node.cloneNode(true)) : [];
        const cell = make("td", { role: "cell", className: label === "Based on" && source ? "derived" : "" }, ...nodes);
        if (label === "Based on" && !source) cell.append("Independent");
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
  const follow = (link, url, jump) => $(link).addEventListener("click", event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey) return;
    event.preventDefault();
    go("pushState", url(), jump);
  });
  follow("compare", () => address(true));
  follow("back", () => address(false));
  follow("as-list", () => address(false, false), false);
  follow("as-table", () => address(false, true), false);
  addEventListener("popstate", show); // no animation here: the browser restores the scroll position itself

  arrange();
  show();
}
