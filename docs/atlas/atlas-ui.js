// Progressive enhancement for the static Atlas. Its generator embeds the graph projection.
(() => {
  "use strict";

  const root = document.getElementById("atlas-graph");
  const data = document.getElementById("atlas-graph-data");
  if (!root || !data) return;

  const { nodes, edges } = JSON.parse(data.textContent);
  if (!nodes.length) return;
  const byId = new Map(nodes.map(node => [node.id, node]));
  const initial = byId.get(root.dataset.defaultNode) || nodes[0];
  const svgNamespace = "http://www.w3.org/2000/svg";
  const maxDrawn = 4;

  function el(tag, className, text) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text) element.textContent = text;
    return element;
  }

  function link(text, href, className) {
    const anchor = el("a", className, text);
    anchor.href = href;
    return anchor;
  }

  function human(value) {
    return value.replace(/[_-]+/g, " ");
  }

  function normalize(value) {
    return value.normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
      .replace(/[-_/]/g, " ").replace(/\s+/g, " ").trim();
  }

  function graphHref(id) {
    return "#graph-" + encodeURIComponent(id);
  }

  function hashNode() {
    if (!location.hash.startsWith("#graph-")) return null;
    try {
      return byId.get(decodeURIComponent(location.hash.slice(7)));
    } catch {
      return null;
    }
  }

  const searchText = new Map(nodes.map(node => [node.id, normalize([
    node.title, node.id, node.type, node.group, node.summary,
    ...(node.aliases || []), ...(node.terms || [])
  ].join(" "))]));

  // Only this constant shell is HTML. Registry strings are inserted as text nodes.
  root.innerHTML = `
    <header class="atlas-graph-head">
      <h2>Knowledge graph</h2>
      <p>Find an entry, follow its relationships and inspect the evidence for each connection.</p>
    </header>
    <div class="atlas-filters">
      <label>Search entries<input type="search" id="atlas-search" placeholder="Name, alias or keyword" autocomplete="off"></label>
      <label>Type<select id="atlas-type"><option value="">All types</option></select></label>
      <label>Group<select id="atlas-group"><option value="">All groups</option></select></label>
      <button type="button" id="atlas-reset">Clear filters</button>
    </div>
    <div class="atlas-picker">
      <label for="atlas-picker">Entry</label>
      <select id="atlas-picker"></select>
      <span id="atlas-status" role="status" aria-live="polite" aria-atomic="true"></span>
    </div>
    <div id="atlas-panel">
      <div class="atlas-detail-head">
        <p id="atlas-classification"></p>
        <h3 id="atlas-current-title" tabindex="-1"></h3>
        <p id="atlas-summary"></p>
        <p id="atlas-aliases"></p>
        <div class="atlas-detail-links"></div>
      </div>
      <figure class="atlas-figure">
        <div class="atlas-map">
          <svg class="atlas-wires" aria-hidden="true" focusable="false">
            <defs><marker id="atlas-arrow" viewBox="0 0 7 8" refX="6" refY="4" markerWidth="7" markerHeight="8" orient="auto"><path d="M1 1 L6 4 L1 7" fill="none"></path></marker></defs>
            <g></g>
          </svg>
        </div>
        <figcaption class="atlas-legend"></figcaption>
      </figure>
      <div class="atlas-connections">
        <h4>Relationship evidence</h4>
        <ul class="atlas-edge-list"></ul>
      </div>
    </div>`;
  const search = root.querySelector("#atlas-search");
  const type = root.querySelector("#atlas-type");
  const group = root.querySelector("#atlas-group");
  const picker = root.querySelector("#atlas-picker");
  const resetButton = root.querySelector("#atlas-reset");
  const status = root.querySelector("#atlas-status");
  const title = root.querySelector("#atlas-current-title");
  const panel = root.querySelector("#atlas-panel");
  const map = root.querySelector(".atlas-map");
  const wires = root.querySelector(".atlas-wires g");
  const edgeList = root.querySelector(".atlas-edge-list");
  let selected = hashNode() || initial;
  let mapLinks = [];

  function addOptions(select, property) {
    const values = [...new Set(nodes.map(node => node[property]))].sort();
    for (const value of values) select.add(new Option(human(value), value));
  }
  addOptions(type, "type");
  addOptions(group, "group");

  function clearInputs() {
    search.value = "";
    type.value = "";
    group.value = "";
  }

  function matchingNodes() {
    const words = normalize(search.value).split(" ");
    return nodes.filter(node => (!type.value || node.type === type.value) &&
      (!group.value || node.group === group.value) &&
      words.every(word => searchText.get(node.id).includes(word)));
  }

  function drawWires() {
    wires.replaceChildren();
    if (!mapLinks.length || panel.hidden) return;
    const bounds = map.getBoundingClientRect();
    const focal = map.querySelector(".atlas-focal").getBoundingClientRect();
    mapLinks.forEach(({ peer, outgoing }, index) => {
      const other = peer.getBoundingClientRect();
      let start, control1, control2, end;
      if (other.left > focal.right) {
        const spread = ((index + 1) / (mapLinks.length + 1) - 0.5) * focal.height * 0.65;
        start = [focal.right - bounds.left + 2, focal.top - bounds.top + focal.height / 2 + spread];
        end = [other.left - bounds.left - 2, other.top - bounds.top + other.height / 2];
        const middle = (start[0] + end[0]) / 2;
        control1 = [middle, start[1]];
        control2 = [middle, end[1]];
      } else {
        start = [focal.left - bounds.left + 12 + index * 5, focal.bottom - bounds.top + 2];
        end = [other.left - bounds.left - 2, other.top - bounds.top + other.height / 2];
        control1 = [start[0], start[1] + (end[1] - start[1]) * 0.75];
        control2 = [start[0], end[1]];
      }
      const path = document.createElementNS(svgNamespace, "path");
      const points = outgoing ? [start, control1, control2, end] : [end, control2, control1, start];
      path.setAttribute("d", "M" + points[0] + " C" + points.slice(1).join(" "));
      path.setAttribute("marker-end", "url(#atlas-arrow)");
      wires.append(path);
    });
  }

  function renderMap(related) {
    for (const item of map.querySelectorAll(".atlas-node")) item.remove();
    mapLinks = [];
    const shown = related.slice(0, maxDrawn);
    map.style.setProperty("--atlas-rows", Math.max(shown.length, 1));
    const focal = el("div", "atlas-node atlas-focal");
    focal.append(el("small", "", "Selected entry"), el("strong", "", selected.title));
    map.append(focal);
    for (const [index, edge] of shown.entries()) {
      const outgoing = edge.from === selected.id;
      const neighbor = byId.get(outgoing ? edge.to : edge.from);
      const peer = link("", graphHref(neighbor.id), "atlas-node atlas-peer");
      peer.style.setProperty("--atlas-row", index + 1);
      peer.append(el("small", "", (outgoing ? "Outgoing · " : "Incoming · ") + human(edge.type)),
        el("strong", "", neighbor.title));
      map.append(peer);
      mapLinks.push({ peer, outgoing });
    }
    root.querySelector(".atlas-legend").textContent = related.length
      ? "Arrows point from the subject to the object of a relationship. Showing " +
        shown.length + " of " + related.length + ". Each claim and its sources appear below."
      : "This entry has no recorded relationships.";
    drawWires();
  }

  function endpoint(id) {
    return id === selected.id ? el("strong", "", selected.title)
      : link(byId.get(id).title, graphHref(id));
  }

  function renderEdges(related) {
    edgeList.replaceChildren();
    for (const edge of related) {
      const row = el("li");
      const relation = el("p", "atlas-relation");
      relation.append(endpoint(edge.from), " ", el("span", "", human(edge.type)), " ", endpoint(edge.to));
      const sources = el("ul", "atlas-edge-sources");
      sources.setAttribute("aria-label", "Relationship sources");
      for (const citation of edge.sources) {
        const item = el("li");
        item.append(link(citation.label, citation.url));
        sources.append(item);
      }
      row.append(relation, el("p", "atlas-edge-claim", edge.claim), sources);
      edgeList.append(row);
    }
    root.querySelector(".atlas-connections").hidden = !related.length;
  }

  function renderDetail() {
    const related = edges.filter(edge => edge.from === selected.id || edge.to === selected.id);
    title.id = "graph-" + selected.id;
    title.textContent = selected.title;
    const categories = new Set([human(selected.group), human(selected.type)]);
    root.querySelector("#atlas-classification").textContent = [...categories].join(" · ");
    root.querySelector("#atlas-summary").textContent = selected.summary;
    const aliases = root.querySelector("#atlas-aliases");
    aliases.textContent = (selected.aliases || []).join(", ");
    aliases.hidden = !aliases.textContent;
    if (!aliases.hidden) aliases.prepend("Also indexed as ");
    root.querySelector(".atlas-detail-links").replaceChildren(
      link("Read Atlas entry", "#entry-" + encodeURIComponent(selected.id)),
      link("Graph permalink", graphHref(selected.id))
    );
    renderMap(related);
    renderEdges(related);
  }

  function applyFilters() {
    const matches = matchingNodes();
    picker.replaceChildren(...matches.map(node => new Option(node.title, node.id)));
    panel.hidden = !matches.length;
    picker.disabled = !matches.length;
    resetButton.disabled = !(search.value || type.value || group.value);
    if (!matches.length) {
      status.textContent = "No entries match. Change your search or clear the filters.";
      return;
    }
    if (!matches.includes(selected)) selected = matches[0];
    picker.value = selected.id;
    status.textContent = matches.length + " of " + nodes.length + " entries";
    renderDetail();
  }

  function updateFilter() {
    applyFilters();
    if (hashNode() && !panel.hidden) history.replaceState(null, "", graphHref(selected.id));
  }

  search.addEventListener("input", updateFilter);
  type.addEventListener("change", updateFilter);
  group.addEventListener("change", updateFilter);
  resetButton.addEventListener("click", () => {
    clearInputs();
    updateFilter();
    search.focus();
  });
  picker.addEventListener("change", () => {
    selected = byId.get(picker.value);
    history.pushState(null, "", graphHref(selected.id));
    renderDetail();
  });
  function followFragment(moveFocus) {
    const target = hashNode();
    if (!target) return;
    selected = target;
    if (!matchingNodes().includes(selected)) clearInputs();
    applyFilters();
    if (moveFocus) title.focus({ preventScroll: true });
    title.scrollIntoView({ block: "start" });
  }
  window.addEventListener("hashchange", () => {
    if (hashNode()) followFragment(true);
    else if (!location.hash || location.hash === "#atlas-graph") {
      selected = initial;
      clearInputs();
      applyFilters();
    }
  });
  root.hidden = false;
  applyFilters();
  if (hashNode()) followFragment(false);
  if ("ResizeObserver" in window) new ResizeObserver(drawWires).observe(map);
  else window.addEventListener("resize", drawWires);
})();
