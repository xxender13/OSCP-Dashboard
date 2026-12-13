"use strict";
window.Support = (() => {
  let packet, loading, focusAfterRender;
  const charts = new Map(),
    observers = [];
  const types = {
    student_event: "Reported student events",
    estimated_event: "Estimated student range",
    general_attendees: "General attendees",
    program_enrollment: "Program enrollment",
    planned: "Planned students",
  };
  const defaults = {
    view: "scholarships",
    fiscal_year: "all",
    organization: "all",
    status: "all",
    engagement_status: "all",
    category: "all",
    participation_type: "all",
    size: "all",
    search: "",
  };
  const participationColors = Object.freeze({
    student_event: "#003da5",
    estimated_event: "#007875",
    general_attendees: "#52657d",
    program_enrollment: "#6f477f",
    planned: "#8a650e",
  });
  function wrapLabel(value, limit = 18) {
    const lines = [];
    let line = "";
    for (const word of String(value).split(/\s+/)) {
      if (line && (line + " " + word).length > limit) {
        lines.push(line);
        line = "";
      }
      line += (line ? " " : "") + word;
    }
    if (line) lines.push(line);
    return lines;
  }
  let selected = { ...defaults };
  const number = (v) =>
    v == null ? "Not available" : v.toLocaleString("en-US");
  const money = (v) =>
    v == null
      ? "Not available"
      : v.toLocaleString("en-US", {
          style: "currency",
          currency: "USD",
          maximumFractionDigits: 0,
        });
  const count = (r) =>
    r.participants_min == null
      ? "Not available"
      : r.participants_min === r.participants_max
        ? number(r.participants_min)
        : `${number(r.participants_min)}\u2013${number(r.participants_max)}`;
  const date = (r) =>
    r.start_date
      ? r.start_date + (r.end_date ? " to " + r.end_date : "")
      : "Date not provided";
  const meta = (year) =>
    `<span class="support-meta"><span class="level gold">&#9670; OSCP sponsorships and programs</span><span class="year-chip">${esc(year)}</span></span>`;
  const unique = (rows, key) =>
    [...new Set(rows.map((r) => r[key]).filter(Boolean))].sort();
  function filterOptions(id) {
    const s = packet.sponsorships.rows,
      e = packet.engagement.rows;
    return (
      {
        view: ["scholarships", "requests", "engagement", "community"],
        fiscal_year: unique(s, "fiscal_year"),
        organization: unique(s, "organization"),
        status: unique(s, "status"),
        engagement_status: unique(e, "status"),
        category: unique(e, "category"),
        participation_type: Object.keys(types),
        size: ["all", "small"],
      }[id] ?? []
    );
  }
  function filters() {
    return `<form class="support-filters canvas-filters" data-support-filters>${Dashboard.definition(
      "sponsorships",
    )
      .filters.map((f) => {
        const opts = filterOptions(f.id),
          disabled = f.id === "fiscal_year" && !opts.length;
        const control =
          f.id === "search"
            ? `<input name="search" type="search" value="${esc(selected.search)}" placeholder="Activity or organization">`
            : `<select name="${f.id}" ${disabled ? 'disabled title="No explicit fiscal year in the source"' : ""}>${f.id !== "size" ? `<option value="all">${disabled ? "Not available" : "All"}</option>` : ""}${opts.map((o) => `<option value="${esc(o)}" ${selected[f.id] === o ? "selected" : ""}>${esc(f.id === "size" ? (o === "small" ? "Up to 1,000" : "All activities") : (types[o] ?? o))}</option>`).join("")}</select>`;
        return `<label class="filter-field" data-config-filter="${f.id}" title="${esc(f.help)}"><span>${esc(f.label)}</span>${control}</label>`;
      })
      .join(
        "",
      )}<button type="reset">Reset filters</button></form><p class="support-filter-note">Fiscal year, organization and request status filter sponsorship entries. Activity status, category, count type and size filter engagement. Search applies to workbook entries and engagement. The leadership summary is separate and is not filtered.</p><div class="active-filters">${Object.entries(
      selected,
    )
      .filter(([k, v]) => k !== "view" && v !== defaults[k])
      .map(
        ([k, v]) =>
          `<button data-support-clear="${k}">${esc(Dashboard.definition("sponsorships").filters.find((f) => f.id === k).label)}: ${esc(types[v] ?? v)} &#215;</button>`,
      )
      .join("")}</div>`;
  }
  function filtered() {
    const q = normalize(selected.search).split(/\s+/).filter(Boolean),
      match = (r) =>
        q.every((w) =>
          normalize(
            [r.organization, r.activity, r.notes].filter(Boolean).join(" "),
          ).includes(w),
        );
    return {
      sponsorships: packet.sponsorships.rows.filter(
        (r) =>
          match(r) &&
          ["fiscal_year", "organization", "status"].every(
            (k) => selected[k] === "all" || r[k] === selected[k],
          ),
      ),
      engagement: packet.engagement.rows.filter(
        (r) =>
          match(r) &&
          (selected.engagement_status === "all" ||
            r.status === selected.engagement_status) &&
          ["category", "participation_type"].every(
            (k) => selected[k] === "all" || r[k] === selected[k],
          ) &&
          (selected.size !== "small" ||
            (r.participants_max != null && r.participants_max <= 1000)),
      ),
    };
  }
  const tile = (id, label, value, note, year) =>
    `<article class="mini-kpi" id="${id}"><span>${esc(label)}</span><strong>${value}</strong><small>${esc(note.replace(/\.$/, ""))}</small>${meta(year)}</article>`;
  function table(headers, rows) {
    if (!rows.length)
      return '<p class="support-empty">No entries match these filters.</p>';
    return `<div class="scroll" tabindex="0" aria-label="Scrollable data table"><table><thead><tr>${headers.map((h) => `<th scope="col">${esc(h)}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => `<tr>${r.map((c) => `<td>${esc(c ?? "Not available")}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
  }
  function panel(id, title, content, summary, year = "2026", extra = "") {
    return `<article class="support-panel ${extra}" id="${id}" tabindex="-1"><div class="panel-title"><h3>${esc(title)}</h3>${meta(year)}<details class="panel-menu"><summary aria-label="Panel actions">&#8943;</summary><div><button data-support-png="${id}">Download PNG</button><button data-support-csv="${id}">Download CSV</button><button data-support-table="${id}">View as table</button></div></details></div><p class="chart-summary">${esc(summary)}</p>${content}<p class="panel-caption">${esc(year)} · Source: ${year === "2026" ? "OSCP staff-reported activity notes; provisional counts" : "OSCP sponsorship records; requests are not payments"}.</p></article>`;
  }
  function graph(id, title, labels, values, summary, year, activities = null) {
    const rowHeight = Math.max(28, ...labels.map(label => wrapLabel(label).length * 15 + 12));
    const visibleTypes = activities ? Object.keys(types).filter(type => activities.some(row => row.participation_type === type)) : [];
    const legend = visibleTypes.length ? `<ul class="support-count-legend" data-count-legend aria-label="Participation count types currently shown">${visibleTypes.map(type => `<li data-count-type="${type}"><span aria-hidden="true" style="background:${participationColors[type]}"></span>${esc(types[type])}</li>`).join("")}</ul>` : "";
    const rows = labels.map((label, i) => [
      label,
      Array.isArray(values[i]) ? values[i].join("\u2013") : values[i],
    ]);
    const printTable = `<div class="support-print-chart">${table(["Activity / organization", "Count / requested dollars", ...(activities ? ["Count type"] : [])], rows.map((row,i) => [...row, ...(activities ? [types[activities[i].participation_type]] : [])]))}</div>`;
    return panel(
      id,
      title,
      values.length
        ? `${legend}<div class="support-plot analytic-plot" tabindex="0" aria-label="Scrollable chart; scroll vertically for all labels"><div class="support-chart-surface" style="height:${Math.max(150, labels.length * rowHeight + 60)}px"><canvas id="support-chart-${id}" role="img" aria-label="${esc(title)}"></canvas></div></div><details class="support-data-table"><summary>View as table</summary>${table(["Activity / organization", "Count / requested dollars"], rows)}</details>${printTable}`
        : '<p class="support-empty">No published results for this selection.</p>',
      summary,
      year,
    );
  }
  const sum = (rows) => rows.reduce((n, r) => n + (r.requested_amount ?? 0), 0);
  function scholarshipsSection(scope = "scholarships") {
    const community = scope === "community";
    const rows = packet.scholarships.filter(
      (r) => (r.id === "community-sponsorship-summary") === community,
    );
    const sectionId = community
      ? "community-funding-summary"
      : "scholarships-summary";
    const headingId = community
      ? "community-sponsorships-heading"
      : "scholarships-heading";
    const heading = community
      ? "Community Sponsorships"
      : "Scholarships &amp; Educational Support";
    const amount = (r) =>
      `${r.amount_approximate ? "~" : ""}${money(r.amount)}`;
    const beneficiaries = (r) =>
      `${r.beneficiary_count_approximate ? "Approximately " : ""}${number(r.beneficiary_count)} ${r.beneficiary_type}`;
    return `<section id="${sectionId}" class="support-section ${community ? "community-summary-section" : "scholarship-section"}" aria-labelledby="${headingId}"><h3 id="${headingId}" tabindex="-1">${heading}</h3><p>Reported figures describe commitments and support, not confirmed disbursements. The reporting periods differ; these amounts are not combined.</p><div class="scholarship-cards">${rows.map((r) => `<article class="scholarship-card" id="${esc(r.id)}"><h4>${esc(r.title)}</h4><strong aria-label="${esc((r.amount_approximate ? "Approximately " : "") + money(r.amount))}">${esc(amount(r))}</strong><p class="scholarship-beneficiaries">${esc(beneficiaries(r))}</p><p>${esc(r.support_status)}</p>${meta(r.reporting_period)}<details><summary>Source and reporting notes</summary><p>${esc(r.source)}; ${esc(r.interpretation.charAt(0).toLowerCase() + r.interpretation.slice(1))}</p></details></article>`).join("")}</div><article class="funding-overview" id="${community ? "community-funding-overview" : "funding-overview"}"><h4>Funding overview</h4><p>Reported amounts and estimates with their own reporting periods; no combined annual or paid total.</p>${table(
      [
        "Funding type",
        "Amount / estimate",
        "Beneficiaries",
        "Reporting period",
        "Basis",
      ],
      rows.map((r) => [
        r.funding_type,
        amount(r),
        beneficiaries(r),
        r.reporting_period,
        r.support_status,
      ]),
    )}<p class="scroll-hint">Scroll sideways on small screens to read periods and support types.</p><p>Source: ${esc(rows[0].source)}. Individual sponsorship requests are a separate source and have not been reconciled to the annual community sponsorship summary. Amounts and beneficiary counts are not added across sources.</p></article></section>`;
  }
  function render(params = new URLSearchParams()) {
    if (!packet) return;
    const previousFrame = document.getElementById("canvas-sponsorships");
    const wasSlide = previousFrame?.classList.contains("deck-active");
    for (const c of charts.values()) c.destroy();
    charts.clear();
    for (const o of observers) o.disconnect();
    observers.length = 0;
    selected = { ...defaults };
    for (const [k, v] of params)
      if (
        k in defaults &&
        (k === "view"
          ? filterOptions(k).includes(v)
          : k === "search" || v === "all" || filterOptions(k).includes(v))
      )
        selected[k] = v;
    const section = location.hash.split("?")[0].split("/")[1] ?? "";
    if (!params.has("view")) {
      if (section.startsWith("community-")) selected.view = "community";
      else if (section.startsWith("engagement")) selected.view = "engagement";
      else if (section.startsWith("support-")) selected.view = "requests";
    }
    const rows = filtered(),
      s = rows.sponsorships,
      e = rows.engagement;
    const eligible = e.filter(
      (r) =>
        r.participation_type === "student_event" &&
        r.status === "Reported" &&
        r.participants_min != null &&
        r.participants_min === r.participants_max,
    );
    const instances = eligible.reduce((n, r) => n + r.participants_min, 0),
      numeric = e.filter((r) => r.participants_min != null).length;
    const orgs = unique(s, "organization"),
      status = unique(s, "status"),
      cats = unique(e, "category");
    const numericEvents = e
      .filter((r) => r.participants_min != null)
      .sort((a, b) => b.participants_max - a.participants_max);
    const sorted = e
      .slice()
      .sort((a, b) =>
        (a.start_date ?? "9999").localeCompare(b.start_date ?? "9999"),
      );
    const sTable = table(
      [
        "Entry ID",
        "Organization",
        "Activity",
        "Event date",
        "Requested amount",
        "Approved amount",
        "Request status",
        "Fiscal year",
        "Source",
      ],
      s.map((r) => [
        r.id,
        r.organization,
        r.activity,
        r.date,
        money(r.requested_amount),
        money(r.approved_amount),
        r.status,
        r.fiscal_year,
        r.source,
      ]),
    );
    const eTable = table(
      [
        "Activity ID",
        "Activity",
        "Date",
        "Organization",
        "Participation",
        "Count type",
        "Category",
        "Status",
        "Notes",
        "Location",
        "Count verification",
        "Source",
        "Missing information",
      ],
      sorted.map((r) => [
        r.id,
        r.activity,
        date(r),
        r.organization,
        count(r),
        types[r.participation_type],
        r.category,
        r.status,
        r.notes,
        r.location,
        r.count_verification,
        r.source,
        r.missing_reason,
      ]),
    );
    const months = [
      ...new Set(sorted.map((r) => r.start_date?.slice(0, 7) ?? "Undated")),
    ];
    const printTimeline = `<div class="support-print-timeline"><p>Activities by month; full activity names and notes are available in CSV.</p>${table(
      ["Month / date context", "Reported activities", "Planned activities"],
      months.map((month) => {
        const m = sorted.filter(
          (r) => (r.start_date?.slice(0, 7) ?? "Undated") === month,
        );
        return [
          month,
          m.filter((r) => r.status === "Reported").length,
          m.filter((r) => r.status === "Planned").length,
        ];
      }),
    )}</div>`;
    const timeline = `${printTimeline}<div class="support-timeline">${sorted.length ? sorted.map((r) => `<div class="support-timeline-item ${r.status === "Planned" ? "is-planned" : ""}"><time>${esc(date(r))}</time><strong>${esc(r.activity)}</strong><span>${esc(r.organization ?? "Organization not specified")} · ${esc(count(r))} · ${esc(r.status)}</span><small>${esc(types[r.participation_type])}${r.participation_type === "program_enrollment" ? "; date is contextual, not attendance" : ""}</small></div>`).join("") : '<p class="support-empty">No activities match these filters.</p>'}</div><details class="support-data-table"><summary>View timeline as table</summary>${table(
      ["Activity", "Date", "Organization", "Participation", "Status"],
      sorted.map((r) => [
        r.activity,
        date(r),
        r.organization,
        count(r),
        r.status,
      ]),
    )}</details>`;
    const d = Dashboard.definition("sponsorships");
    document.getElementById("panel-sponsorships").innerHTML =
      `<div class="analytic-canvas dashboard-frame support-frame" id="canvas-sponsorships" data-canvas="sponsorships">${Dashboard.titleBar("sponsorships")}${Dashboard.levelKey()}<nav class="support-jumps" aria-label="Support sections"><a href="#sponsorships/scholarships-heading">Scholarships &amp; Sponsorships</a><a href="#sponsorships/support-heading">Sponsorship entries</a><a href="#sponsorships/engagement-heading">Community engagement</a></nav>${scholarshipsSection()}${scholarshipsSection("community")}${filters()}<div class="support-body"><section class="support-section" aria-labelledby="support-heading"><h3 id="support-heading" tabindex="-1">Sponsorships &amp; Community Support</h3><p>Recorded requests and entries, not verified sponsorships or payments. Each request is counted once. Unknown means a decision is unavailable.</p><div class="kpi-strip">${tile("support-entries", "Distinct sponsorship entries", number(s.length), "Includes entries without a named event or amount.", "Fiscal year not available")}${tile("support-requested", "Requested dollars", s.some((r) => r.requested_amount != null) ? money(sum(s)) : "Not available", `${s.filter((r) => r.requested_amount != null).length} entries have amounts; never actual payments.`, "Fiscal year not available")}${tile("support-approvals", "Verified approvals / paid funding", "Not available", "No usable approval or payment fields in this source.", "Fiscal year not available")}</div><div class="support-grid">${graph(
        "support-organizations",
        "Requested dollars by organization",
        orgs.filter((o) =>
          s.some((r) => r.organization === o && r.requested_amount != null),
        ),
        orgs
          .filter((o) =>
            s.some((r) => r.organization === o && r.requested_amount != null),
          )
          .map((o) => sum(s.filter((r) => r.organization === o))),
        "Only entries with requested amounts appear; missing amounts are not zero.",
        "Fiscal year not available",
      )}${graph(
        "support-status",
        "Decision status of sponsorship entries",
        status,
        status.map((v) => s.filter((r) => r.status === v).length),
        "Unknown is a missing decision, not approval.",
        "Fiscal year not available",
      )}</div>${panel("support-details", "Sponsorship entry details", `<p class="scroll-hint">Scroll sideways to view all request details.</p><details open class="support-data-table"><summary>Searchable sponsorship entries (${s.length})</summary>${sTable}</details>`, "Fiscal years are unavailable for these requests.", "Fiscal year not available", "support-detail-panel")}</section><section class="support-section" aria-labelledby="engagement-heading"><h3 id="engagement-heading" tabindex="-1">Community Engagement &amp; Student Participation</h3><p>Provisional staff-reported figures, not independently verified attendance. Participation instances can count a student more than once; unique students served are unavailable. Never add these figures to the separate ${number(data.kpi_metrics.students.value)} enrolled students.</p><div class="kpi-strip">${tile("engagement-activities", "Activities", number(e.length), `${numeric} have numeric counts, including plans and programs.`, "2026")}${tile("engagement-numeric", "Reported activities with numeric counts", number(e.filter((r) => r.status === "Reported" && r.participants_min != null).length), "Includes estimates, general attendees and programs; excludes plans", "2026")}${tile("engagement-instances", "Reported event participation instances", eligible.length ? number(instances) : "Not available", `${eligible.length} exact-count student activities; excludes estimates, general attendees, programs and plans`, "2026")}${tile("engagement-planned", "Planned activities", number(e.filter((r) => r.status === "Planned").length), "Dates passing does not confirm attendance.", "2026")}${tile("engagement-programs", "Ongoing programs", number(e.filter((r) => r.participation_type === "program_enrollment").length), "Program enrollment is separate from event attendance.", "2026")}</div><div class="support-grid">${panel("engagement-timeline", "2026 engagement timeline", timeline, "Reported and planned activities stay distinct. Undated activities appear last; dates do not verify occurrence.")}${graph(
        "engagement-participation",
        "Participation by activity",
        numericEvents.map((r) => r.activity),
        numericEvents.map((r) =>
          r.participants_min === r.participants_max
            ? r.participants_min
            : [r.participants_min, r.participants_max],
        ),
        `Ranges retain both endpoints. Colors identify the count types currently shown: ${[...new Set(numericEvents.map((r) => r.participation_type))].map((t) => ({student_event:"Blue",estimated_event:"Teal",general_attendees:"Gray",program_enrollment:"Purple",planned:"Gold"})[t] + ": " + types[t]).join("; ")}. Program enrollment and plans stay separate from reported event participation. Use Activity size for smaller events.`,
        "2026",
        numericEvents,
      )}${graph(
        "engagement-categories",
        "Activities by category",
        cats,
        cats.map((c) => e.filter((r) => r.category === c).length),
        "Counts of activities, not students. Categories are derived from activity names and notes.",
        "2026",
      )}${panel("engagement-details", "Activity details", `<p class="scroll-hint">Scroll sideways for notes, sources and missing information.</p><details open class="support-data-table"><summary>Searchable activity details (${e.length})</summary>${eTable}</details>`, "Filters apply to these rows and CSV exports. Estimated counts stay ranges; future plans stay planned.", "2026", "support-detail-panel")}</div></section></div><div class="definitions-band"><p>Enrollment counts students in sponsored schools. Participation instances count eligible reported activity participation, with possible repeats. Unique students served are not available.</p><details><summary>How totals are defined</summary><p>The event-instance total uses only reported student events with a single numeric count. Estimated ranges, general attendees, ongoing programs, planned activities and unknown counts are excluded. No payment total is inferred from requests. The spelling-bee finalist subset is not counted twice. No fiscal year is inferred when it is unavailable.</p></details></div>${Dashboard.actions("sponsorships")}</div>`;
    const frame = document.getElementById("canvas-sponsorships");
    if (typeof presenting !== "undefined" && presenting) {
      const slideIndex = deck.findIndex((n) => n.id === "canvas-sponsorships");
      if (slideIndex >= 0) {
        deck[slideIndex] = frame;
        frame.classList.add("deck-panel");
        if (wasSlide) frame.classList.add("deck-active");
      }
    }

    const views = [
      [
        "engagement",
        "Student Engagement",
        frame.querySelector('[aria-labelledby="engagement-heading"]'),
      ],
      [
        "scholarships",
        "Scholarships & Educational Support",
        frame.querySelector(".scholarship-section"),
      ],
      [
        "community",
        "Community Sponsorships",
        frame.querySelector(".community-summary-section"),
      ],
      [
        "requests",
        "Individual Sponsorship Requests",
        frame.querySelector('[aria-labelledby="support-heading"]'),
      ],
    ];
    const tabs = document.createElement("div");
    tabs.className = "support-view-tabs";
    tabs.setAttribute("role", "tablist");
    tabs.setAttribute("aria-label", "Scholarships and support dashboards");
    tabs.innerHTML = views
      .filter(([id]) => id !== "requests")
      .map(
        ([id, label]) =>
          `<button type="button" role="tab" id="support-tab-${id}" aria-controls="support-view-${id}" aria-selected="${selected.view === id}" tabindex="${selected.view === id || (selected.view === "requests" && id === "engagement") ? 0 : -1}" data-support-view-tab="${id}">${label}</button>`,
      )
      .join("");
    frame.querySelector(".support-jumps").replaceWith(tabs);
    const requestLink = document.createElement("p");
    requestLink.className = "portal-request-link";
    requestLink.innerHTML =
      '<button type="button" id="support-tab-requests" data-support-view-tab="requests" aria-controls="support-view-requests">Individual sponsorship requests</button><span>Separate source; not reconciled to the annual summary</span>';
    tabs.after(requestLink);
    views.forEach(([id, label, el]) => {
      const wrapper = document.createElement("div");
      wrapper.dataset.supportView = id;
      wrapper.id = `support-view-${id}`;
      wrapper.setAttribute("role", "tabpanel");
      wrapper.setAttribute("aria-labelledby", `support-tab-${id}`);
      wrapper.hidden = selected.view !== id;
      el.before(wrapper);
      wrapper.append(el);
    });
    frame
      .querySelector('[aria-labelledby="engagement-heading"]')
      .append(frame.querySelector(".definitions-band"));
    const noFilters = ["scholarships", "community"].includes(selected.view);
    const formScope = frame.querySelector("[data-support-filters]");
    formScope.hidden = noFilters;
    frame.querySelector(".support-filter-note").hidden = noFilters;
    frame.querySelector(".active-filters").hidden = noFilters;
    if (!noFilters)
      tabs.after(
        formScope,
        frame.querySelector(".support-filter-note"),
        frame.querySelector(".active-filters"),
      );
    const allowed =
      selected.view === "requests"
        ? ["organization", "status", "fiscal_year", "search"]
        : [
            "engagement_status",
            "category",
            "participation_type",
            "size",
            "search",
          ];
    frame.querySelectorAll("[data-support-clear]").forEach((chip) => {
      chip.hidden = !allowed.includes(chip.dataset.supportClear);
    });
    const extra =
      selected.view === "requests"
        ? ["fiscal_year", "status"]
        : ["category", "participation_type"];
    const advanced = document.createElement("details");
    advanced.className = "advanced-filters";
    advanced.innerHTML =
      '<summary>More filters</summary><div class="advanced-filter-grid"></div>';
    formScope.querySelectorAll("[data-config-filter]").forEach((field) => {
      field.hidden = !allowed.includes(field.dataset.configFilter);
      if (extra.includes(field.dataset.configFilter))
        advanced.lastElementChild.append(field);
    });
    if (extra.some((k) => selected[k] !== defaults[k])) advanced.open = true;
    formScope.append(advanced);
    // Tables remain downloadable while their detailed views start collapsed.
    frame
      .querySelectorAll(".support-detail-panel .support-data-table")
      .forEach((el) => (el.open = false));
    frame.querySelector(".support-filter-note").textContent =
      selected.view === "requests"
        ? "Filter individual workbook requests. The leadership summary is a separate source."
        : "Filter reported activities. Estimated, planned and program counts remain separate.";
    if (focusAfterRender) {
      document
        .getElementById("support-tab-" + focusAfterRender)
        ?.focus({ preventScroll: true });
      focusAfterRender = null;
    }
    Analytics.state.sponsorships = { ...selected };
    const form = document.querySelector("[data-support-filters]");
    form.onsubmit = (ev) => ev.preventDefault();
    form.onchange = (ev) =>
      navigate({ ...selected, [ev.target.name]: ev.target.value });
    form.onreset = (ev) => {
      ev.preventDefault();
      navigate({ ...defaults, view: selected.view });
    };
    const chartValues = {
      "support-organizations": [
        orgs.filter((o) =>
          s.some((r) => r.organization === o && r.requested_amount != null),
        ),
        orgs
          .filter((o) =>
            s.some((r) => r.organization === o && r.requested_amount != null),
          )
          .map((o) => sum(s.filter((r) => r.organization === o))),
      ],
      "support-status": [
        status,
        status.map((v) => s.filter((r) => r.status === v).length),
      ],
      "engagement-participation": [
        numericEvents.map((r) => r.activity),
        numericEvents.map((r) =>
          r.participants_min === r.participants_max
            ? r.participants_min
            : [r.participants_min, r.participants_max],
        ),
      ],
      "engagement-categories": [
        cats,
        cats.map((c) => e.filter((r) => r.category === c).length),
      ],
    };
    for (const [id, [labels, values]] of Object.entries(chartValues))
      draw(
        id,
        labels,
        values,
        id === "engagement-participation" ? numericEvents : null,
      );
  }
  function navigate(s) {
    const p = new URLSearchParams(
      Object.entries(s).filter(([k, v]) => v !== defaults[k]),
    );
    location.hash = "sponsorships" + (p.size ? "?" + p : "");
  }
  function draw(id, labels, values, activities) {
    const canvas = document.getElementById("support-chart-" + id);
    if (!canvas) return;
    if (!window.Chart) {
      canvas.parentElement.hidden = true;
      canvas
        .closest("article")
        .querySelector("details.support-data-table").open = true;
      return;
    }
    const c = new Chart(canvas, {
      type: "bar",
      data: {
        labels,
        datasets: [
          {
            label:
              id === "support-organizations" ? "Requested dollars" : "Count",
            data: values,
            backgroundColor: activities
              ? activities.map((r) => participationColors[r.participation_type])
              : "#003da5",
            maxBarThickness: 22,
            borderWidth: 1,
            borderColor: "#243448",
          },
        ],
      },
      options: {
        responsive: false,
        maintainAspectRatio: false,
        animation: false,
        indexAxis: "y",
        scales: {
          x: {
            beginAtZero: true,
            title: {
              display: true,
              text:
                id === "support-organizations"
                  ? "Requested dollars; not payments"
                  : id === "engagement-participation"
                    ? "Reported participation (ranges retained)"
                    : "Number of entries / activities",
            },
            ticks: { font: { size: 12 }, precision: 0 },
          },
          y: {
            ticks: {
              autoSkip: false,
              font: { size: 12 },
              callback: function (v) {
                const label = this.getLabelForValue(v);
                return wrapLabel(label);
              },
            },
          },
        },
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (ctx) =>
                activities
                  ? `${count(activities[ctx.dataIndex])}; ${types[activities[ctx.dataIndex].participation_type]}; ${activities[ctx.dataIndex].status}; 2026; provisional`
                  : `${ctx.raw.toLocaleString("en-US")}; OSCP entries; ${id.startsWith("support-") ? "fiscal year unavailable" : "2026"}`,
            },
          },
        },
      },
    });
    charts.set(id, c);
    const observer = new ResizeObserver(() => {
      const box = canvas.parentElement.getBoundingClientRect();
      if (box.width && box.height)
        c.resize(Math.max(1, box.width - 16), Math.max(1, box.height - 8));
    });
    observer.observe(canvas.parentElement);
    observers.push(observer);
  }
  function exportCsv(id) {
    const el = document.getElementById(id),
      csvTable = el.querySelector("details.support-data-table table"),
      rows = [
        ["Panel", el.querySelector("h3").textContent],
        ["Level", "OSCP sponsorships and programs"],
        [
          "Year",
          id.startsWith("engagement-") ? "2026" : "Fiscal year not available",
        ],
        [
          "Source and interpretation",
          el.querySelector(".panel-caption").textContent,
        ],
        ...Array.from(csvTable?.querySelectorAll("tr") ?? [], (tr) =>
          Array.from(tr.querySelectorAll("th,td"), (c) => c.textContent.trim()),
        ),
      ];
    download(
      new Blob(
        [
          "\uFEFF" +
            rows
              .map((r) =>
                r
                  .map((v) => '"' + String(v).replace(/"/g, '""') + '"')
                  .join(","),
              )
              .join("\r\n"),
        ],
        { type: "text/csv;charset=utf-8" },
      ),
      id + ".csv",
    );
  }
  document.addEventListener("click", async (ev) => {
    const viewTab = ev.target.closest("[data-support-view-tab]");
    if (viewTab) {
      if (selected.view === viewTab.dataset.supportViewTab) return;
      focusAfterRender = viewTab.dataset.supportViewTab;
      navigate({ ...selected, view: viewTab.dataset.supportViewTab });
      return;
    }

    const csv = ev.target.closest("[data-support-csv]"),
      table = ev.target.closest("[data-support-table]"),
      png = ev.target.closest("[data-support-png]"),
      clear = ev.target.closest("[data-support-clear]");
    if (csv) exportCsv(csv.dataset.supportCsv);
    if (table) {
      const el = document.getElementById(table.dataset.supportTable),
        details = el.querySelector("details.support-data-table");
      details.open = !details.open;
      el.classList.toggle("support-table-mode", details.open);
      el.querySelector(".panel-menu").open = false;
    }
    if (clear)
      navigate({
        ...selected,
        [clear.dataset.supportClear]: defaults[clear.dataset.supportClear],
      });
    if (png) {
      if (!window.html2canvas)
        await new Promise((resolve, reject) => {
          const script = document.createElement("script");
          script.src = "vendor/html2canvas.min.js";
          script.onload = resolve;
          script.onerror = reject;
          document.head.append(script);
        });
      const canvas = await html2canvas(
        document.getElementById(png.dataset.supportPng),
        { ignoreElements: (el) => el.matches(".panel-menu") },
      );
      canvas.toBlob((b) => download(b, png.dataset.supportPng + ".png"));
    }
  });
  document.addEventListener("keydown", (ev) => {
    const tab = ev.target.closest("[data-support-view-tab]");
    if (!tab || !["ArrowLeft", "ArrowRight", "Home", "End"].includes(ev.key))
      return;
    ev.preventDefault();
    const ids = ["engagement", "scholarships", "community"];
    if (!ids.includes(tab.dataset.supportViewTab)) return;
    const index = ids.indexOf(tab.dataset.supportViewTab);
    const next =
      ev.key === "Home"
        ? 0
        : ev.key === "End"
          ? 2
          : (index + (ev.key === "ArrowRight" ? 1 : 2)) % 3;
    if (ids[next] === selected.view) return;
    focusAfterRender = ids[next];
    navigate({ ...selected, view: ids[next] });
  });
  return {
    load: () =>
      loading ??
      (loading = fetch("support-data.json?v=review-20261213")
        .then((r) => {
          if (!r.ok) throw Error("Could not load support data");
          return r.json();
        })
        .then((value) => (packet = value))
        .catch((error) => {
          loading = null;
          throw error;
        })),
    render,
    filtered,
    exportCsv,
    get packet() {
      return packet;
    },
  };
})();
