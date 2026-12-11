"use strict";
window.Premium = (() => {
  let returnFocus, closingTimer;
  const dialog = document.createElement("dialog");
  dialog.id = "metric-dialog";
  dialog.setAttribute("aria-labelledby", "metric-dialog-title");
  document.body.append(dialog);
  const safe = (value) => esc(String(value ?? ""));
  function close() {
    if (!dialog.open) return;
    dialog.classList.add("closing");
    clearTimeout(closingTimer);
    closingTimer = setTimeout(
      () => {
        dialog.close();
        dialog.classList.remove("closing");
        if (returnFocus?.isConnected)
          returnFocus.focus({ preventScroll: true });
      },
      matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 130,
    );
  }
  function open(card) {
    returnFocus = card.matches("a")
      ? card
      : card.querySelector(".metric-detail-trigger");
    const record = window.Support?.packet?.scholarships?.find(
      (r) => r.id === card.id,
    );
    const title =
      record?.title ??
      card.querySelector(".tile-title")?.textContent ??
      [...card.children].find(
        (n) => n.tagName === "SPAN" && !n.classList.contains("level"),
      )?.textContent ??
      card.querySelector("h3")?.textContent ??
      "Reported figure";
    const value =
      card.querySelector("strong")?.textContent.trim() ?? "Not available";
    const explanation = record
      ? `${record.beneficiary_count_approximate ? "Approximately " : ""}${record.beneficiary_count} ${record.beneficiary_type}; ${record.support_status.replace(/^iSCORE: /, "").replace(/^Committed/, "committed").replace(/^Reported/, "reported")}`
      : (card.querySelector("small")?.textContent ??
        card.querySelector("p")?.textContent ??
        [...card.children].filter((n) => n.tagName === "SPAN")[1]
          ?.textContent ??
        "Read this figure with its reporting period and population.");
    const period =
      record?.reporting_period ??
      card.querySelector(".year-chip")?.textContent ??
      card.querySelector("p")?.textContent ??
      "See source reporting period";
    const communitySummary = card.closest(".portal-glance") && [...card.parentElement.children].indexOf(card) === 3;
    const source =
      record?.source ?? (communitySummary ? "OSCP reported community sponsorship summary" : null) ??
      (card.closest("#canvas-enrollment-updates")
        ? "School-submitted enrollment reports"
        : card.closest("#canvas-sponsorships")
          ? "OSCP reported program and community information"
          : "Missouri DESE; portal source notes");
    const methodology =
      record?.interpretation ?? (communitySummary ? "Approximate sponsorships and donations per fiscal year supporting approximately 15 organizations. Includes the added sponsorship; not confirmed payments. Separate from tuition commitments and iSCORE program support." : null) ??
      (card.closest("#canvas-enrollment-updates")
        ? "Rolling submissions cover reporting schools only. Preschool is separate from K–12. The 2025–26 baseline remains a separate reporting period."
        : card.closest("#canvas-sponsorships")
          ? "Participation instances can repeat. Requests, support estimates and commitments are separate from confirmed payments; funding periods are not combined."
          : "Published populations and reporting years differ. Missing values remain unavailable, never zero. Missouri is a separate comparison; pooled assessment figures cover published tests only.");
    const target =
      (card.closest(".portal-glance")
        ? ["#schools", "#schools/directory", "#baseline-overview", "#sponsorships?view=community"][
            [...card.parentElement.children].indexOf(card)
          ]
        : null) ??
      card.getAttribute("href") ??
      (record
        ? "#sponsorships?view=" +
          (record.id === "community-sponsorship-summary"
            ? "community"
            : "scholarships")
        : card.closest("[data-canvas]")
          ? "#" + card.closest("[data-canvas]").dataset.canvas
          : "#enrollment-schools");
    const percent = /^\d+(\.\d+)?%$/.test(value)
      ? Number.parseFloat(value)
      : null;
    const visualization =
      percent !== null
        ? `<div class="metric-meter"><label for="metric-percent">Reported percentage</label><meter id="metric-percent" min="0" max="100" value="${percent}">${safe(value)}</meter><span>0% <span>100%</span></span></div>`
        : "";
    const basis = explanation.match(/([\d,]+) of ([\d,]+)/);
    const numerator = basis
      ? `<dt>Numerator</dt><dd>${safe(basis[1])}</dd><dt>Denominator</dt><dd>${safe(basis[2])}</dd>`
      : "";
    const existing = [
      ...(card.closest("[data-canvas]")?.querySelectorAll("canvas") ?? []),
    ].find((n) => n.offsetWidth > 0);
    let preview = "";
    if (existing) {
      try {
        const heading =
          existing
            .closest("[data-panel],.support-panel,.enrollment-panel")
            ?.querySelector("h3")?.textContent ??
          "Related dashboard visualization";
        preview = `<figure class="metric-preview"><figcaption>${safe(heading)}</figcaption><img src="${existing.toDataURL()}" alt="${safe(heading)}; accessible data is available in the related dashboard"></figure>`;
      } catch {}
    }
    dialog.innerHTML = `<div class="metric-dialog-body"><button type="button" class="dialog-close" aria-label="Close metric details">×</button><p class="portal-eyebrow">Behind the figure</p><h2 id="metric-dialog-title">${safe(title)}</h2><strong class="metric-dialog-value">${safe(value)}</strong><p>${safe(explanation)}</p>${visualization}<dl><dt>Reporting period</dt><dd>${safe(period)}</dd><dt>Published basis</dt><dd>${safe(explanation)}</dd>${numerator}<dt>Source</dt><dd>${safe(source)}</dd></dl>${preview}<section><h3>How to interpret this figure</h3><p>${safe(methodology)}</p></section><a class="premium-primary" href="${safe(target)}" data-dialog-dashboard>Open related dashboard →</a><a class="dialog-methodology" href="#about" data-dialog-dashboard>Sources and methodology</a></div>`;
    dialog.showModal();
    dialog.querySelector(".dialog-close").focus();
  }
  function openBuilding(lea, building, trigger) {
    const directory = data.directory.find((r) => r.lea === lea && r.building === building);
    if (!directory) return;
    returnFocus = trigger ?? document.activeElement;
    const network = data.schools.find((r) => r["DESE LEA"] === lea);
    const record = data.buildings.find((r) => r["DESE LEA"] === lea && r["Building code"] === building);
    const field = (label, value) => `<dt>${safe(label)}</dt><dd>${safe(value)}</dd>`;
    const assessments = ["Eng. Language Arts", "Mathematics"].map((subject) => {
      const r = data.three_levels.map_rows.find((r) => r.lea === lea && r.building === building && r.subject === subject);
      return field(subject + " proficiency (2025)", valid(r?.PA_PCT) ? fmt(r.PA_PCT) + "%" : ReportingStatus.label(r?.status ?? record?.statuses?.[subject === "Mathematics" ? "MAP Math P+A %" : "MAP ELA P+A %"]));
    }).join("");
    dialog.innerHTML = `<div class="metric-dialog-body"><button type="button" class="dialog-close" aria-label="Close building details">×</button><p class="portal-eyebrow">School-building details</p><h2 id="metric-dialog-title">${safe(directory.name)}</h2><dl>${field("Charter network",network?.School)}${field("DESE building identifier",lea + " / " + building)}${field("Location",directory.display_address)}${field("Directory reporting date",directory.as_of)}${field("Grades",directory.grades)}${field("K–12 enrollment (2025–26 preliminary)",valid(record?.["K–12 prelim"]) ? fmt(record["K–12 prelim"]) : "Not available")}${assessments}</dl><p>Enrollment and assessment periods differ. Building records can share a street address. Missing results are not zero.</p><a class="premium-primary" href="#learning?level=school-buildings&school=${lea}" data-dialog-dashboard>Compare this network's building assessments</a><a class="dialog-methodology" href="#growth?level=school-buildings&school=${lea}" data-dialog-dashboard>View building growth results</a></div>`;
    dialog.showModal();
    dialog.querySelector(".dialog-close").focus();
  }
  document.addEventListener("click", (event) => {
    const anchor = event.target.closest('a[href^="#schools/school-building-"]');
    if (!anchor) return;
    event.preventDefault();
    event.stopImmediatePropagation();
    const match = anchor.getAttribute("href").match(/school-building-(\d+)-(\d+)/);
    if (match) openBuilding(match[1],match[2],anchor);
  }, true);
  dialog.addEventListener("cancel", (event) => {
    event.preventDefault();
    close();
  });
  dialog.addEventListener("click", (event) => {
    const r = dialog.getBoundingClientRect();
    if (
      event.target.closest(".dialog-close,[data-dialog-dashboard]") ||
      (event.target === dialog &&
        (event.clientX < r.left ||
          event.clientX > r.right ||
          event.clientY < r.top ||
          event.clientY > r.bottom))
    )
      close();
  });
  dialog.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      close();
      return;
    }
    if (event.key !== "Tab") return;
    const nodes = [
      ...dialog.querySelectorAll('button,a[href],input,select,[tabindex="0"]'),
    ];
    if (event.shiftKey && document.activeElement === nodes[0]) {
      event.preventDefault();
      nodes.at(-1).focus();
    } else if (!event.shiftKey && document.activeElement === nodes.at(-1)) {
      event.preventDefault();
      nodes[0].focus();
    }
  });
  function decorate() {
    document
      .querySelectorAll(
        ".mini-kpi,.home-kpi,.scholarship-card,.portal-glance article",
      )
      .forEach((card) => {
        if (card.dataset.metricReady) return;
        card.dataset.metricReady = "true";
        if (card.matches("a")) {
          card.dataset.metricDetail = "true";
          card.setAttribute("aria-haspopup", "dialog");
          card.title = "Open metric details";
        } else {
          const button = document.createElement("button");
          button.type = "button";
          button.className = "metric-detail-trigger";
          button.textContent = "Explore this figure";
          button.setAttribute("aria-haspopup", "dialog");
          card.append(button);
        }
      });
    document.querySelectorAll(".scroll table").forEach((table) => {
      if (table.dataset.explorerReady || table.closest("#metric-dialog"))
        return;
      table.dataset.explorerReady = "true";
      const body = table.tBodies[0];
      if (!body || body.rows.length < 5) return;
      const wrap = document.createElement("div");
      wrap.className = "table-tools";
      const input = document.createElement("input");
      input.type = "search";
      input.placeholder = "Search these rows";
      input.setAttribute(
        "aria-label",
        "Search " +
          (table.closest("[data-panel]")?.querySelector("h3")?.textContent ??
            "table rows"),
      );
      const status = document.createElement("span");
      status.setAttribute("aria-live", "polite");
      const apply = () => {
        let count = 0;
        [...body.rows].forEach((row) => {
          row.hidden = !row.textContent
            .toLocaleLowerCase()
            .includes(input.value.toLocaleLowerCase());
          if (!row.hidden) count++;
        });
        status.textContent =
          count +
          " of " +
          body.rows.length +
          " rows" +
          (count ? "" : " · No matching results");
      };
      input.addEventListener("input", apply);
      wrap.append(input, status);
      table.parentElement.before(wrap);
      apply();
      table.querySelectorAll("thead th").forEach((th, index) => {
        if (th.colSpan !== 1) return;
        const button = document.createElement("button");
        button.type = "button";
        button.className = "table-sort";
        button.textContent = th.textContent;
        th.replaceChildren(button);
        button.addEventListener("click", () => {
          const ascending = th.getAttribute("aria-sort") !== "ascending";
          table
            .querySelectorAll("[aria-sort]")
            .forEach((n) => n.removeAttribute("aria-sort"));
          th.setAttribute("aria-sort", ascending ? "ascending" : "descending");
          [...body.rows]
            .sort(
              (a, b) =>
                a.cells[index].textContent.localeCompare(
                  b.cells[index].textContent,
                  undefined,
                  { numeric: true },
                ) * (ascending ? 1 : -1),
            )
            .forEach((r) => body.append(r));
        });
      });
    });
    document.querySelectorAll(".advanced-analysis").forEach((details) => {
      if (details.dataset.resizeReady) return;
      details.dataset.resizeReady = "true";
      details.addEventListener("toggle", () => {
        if (details.open)
          requestAnimationFrame(() =>
            window.dispatchEvent(new Event("resize")),
          );
      });
    });
  }
  document.addEventListener("click", (event) => {
    const target = event.target.closest(
      "[data-metric-detail],.metric-detail-trigger",
    );
    if (!target) return;
    event.preventDefault();
    open(
      target.closest(
        ".mini-kpi,.home-kpi,.scholarship-card,.portal-glance article",
      ),
    );
  });
  const observer = new MutationObserver(() => {
    cancelAnimationFrame(observer.frame);
    observer.frame = requestAnimationFrame(decorate);
  });
  observer.observe(document.getElementById("dashboard"), {
    childList: true,
    subtree: true,
  });
  addEventListener("beforeprint", () =>
    document.querySelectorAll(".advanced-analysis").forEach((n) => {
      n.dataset.screenOpen = String(n.open);
      n.open = true;
    }),
  );
  addEventListener("afterprint", () =>
    document.querySelectorAll(".advanced-analysis").forEach((n) => {
      n.open = n.dataset.screenOpen === "true";
    }),
  );
  decorate();
  function navigationClose() { clearTimeout(closingTimer); if (dialog.open) dialog.close(); dialog.classList.remove("closing"); }
  return { open, openBuilding, navigationClose, close, decorate };
})();
