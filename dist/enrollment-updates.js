"use strict";
window.EnrollmentUpdates = (() => {
  let packet, loading;
  const topic = "enrollment-updates";
  const number = (v) =>
    v == null ? "Not available" : v.toLocaleString("en-US");
  const period = (r) =>
    r.report_date ?? r.reporting_period + " (September; exact day not stated)";
  const meta = (year) =>
    `<span class="level blue">&#9679; Schools</span><span class="year-chip">${esc(year)}</span>`;
  const grid = (headers, rows) =>
    `<div class="scroll" tabindex="0" aria-label="Scrollable enrollment table"><table><thead><tr>${headers.map((h) => `<th scope="col">${esc(h)}</th>`).join("")}</tr></thead><tbody>${rows.map((r) => `<tr>${r.map((x) => `<td>${esc(x ?? "Not available")}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
  function card(id, title, content, note, year = "2026–27") {
    return `<article class="enrollment-card" id="${id}"><div class="section-heading"><h3>${esc(title)}</h3><span>${meta(year)}</span></div><p>${esc(note)}</p>${content}</article>`;
  }
  function render(params = new URLSearchParams()) {
    const school = params.get("school") ?? "all";
    Analytics.state[topic] = { ...Analytics.defaultState(topic), school };
    const selected = packet.schools.find((r) => r.school_id === school);
    const shown = selected ? [selected] : packet.schools;
    const submitted = shown.filter((r) => r.submission);
    const total = submitted.length
      ? submitted.reduce((n, r) => n + r.submission.k12, 0)
      : null;
    const countRows = shown.map((r) => [
      r.school,
      r.status,
      r.submission ? number(r.submission.k12) : "Not available",
      r.submission ? number(r.submission.preschool) : "Not available",
      r.submission ? period(r.submission) : "Not available",
      r.submission?.source_file ?? "Not available",
    ]);
    const grades = submitted.flatMap((r) =>
      r.submission.grades.map((g) => [
        r.school,
        g.grade,
        number(g.count),
        g.grade.startsWith("PK") ? "Preschool; excluded from K–12" : "K–12",
        period(r.submission),
      ]),
    );
    const details = submitted
      .map(
        (r) =>
          `<details class="enrollment-source"><summary>${esc(r.school)} — source definitions and extraction</summary><p>${esc(r.submission.definition)}</p><p>Reporting period: ${esc(period(r.submission))}. Source: ${esc(r.submission.source_file)}. Printed total across reported grades: ${number(r.submission.reported_all_grades)}; K?12: ${number(r.submission.k12)}; grade-level preschool: ${number(r.submission.preschool)}. School identifier: ${esc(r.school_id)}.</p><p>${esc(r.submission.school_mapping)}</p>${r.submission.state_aid_preschool !== null ? `<p>Grade-level PK enrollment: ${number(r.submission.preschool)}. PK membership claimed for state aid: ${number(r.submission.state_aid_preschool)}. These are separate source measures; the state-aid figure is not used as PK enrollment.</p>` : ""}<details><summary>Extraction provenance</summary><p>Source SHA-256: <code>${esc(r.submission.source_sha256)}</code>. Extractor version: ${r.submission.parser_version}.</p>${grid(
            ["Grade", "Source position"],
            r.submission.grades.map((g) => [
              g.grade,
              JSON.stringify(g.provenance),
            ]),
          )}</details></details>`,
      )
      .join("");
    const categories = [
      ...new Set(
        submitted.flatMap((r) =>
          r.submission.grades.flatMap((g) => Object.keys(g.demographics ?? {})),
        ),
      ),
    ];
    const demoRows = submitted.flatMap((r) =>
      r.submission.grades
        .filter((g) => g.demographics)
        .map((g) => [
          r.school,
          g.grade,
          number(g.count),
          ...categories.map((c) => number(g.demographics[c])),
        ]),
    );
    const history = packet.history
      .filter(
        (r) =>
          school === "all" || !selected || r.submission.school_id === school,
      )
      .map((r) => [
        packet.schools.find((s) => s.school_id === r.submission.school_id)
          .school,
        r.submission.reporting_period,
        number(r.submission.k12),
        number(r.submission.preschool),
        r.submission.source_file,
        r.id,
        r.supersedes ?? "No earlier version replaced",
      ]);
    const tile = (label, value, note, year) =>
      `<article class="mini-kpi"><span>${esc(label)}</span><strong>${esc(value)}</strong><small>${esc(note)}</small><span>${meta(year)}</span></article>`;
    document.getElementById("panel-" + topic).innerHTML =
      `<div class="analytic-canvas dashboard-frame enrollment-frame" id="canvas-${topic}" data-canvas="${topic}">${Dashboard.titleBar(topic)}${Dashboard.levelKey()}<form class="canvas-filters enrollment-filters"><label class="filter-field" data-config-filter="school">School<select name="school"><option value="all">All six schools</option>${packet.schools.map((s) => `<option value="${s.school_id}"${s === selected ? " selected" : ""}>${esc(s.school)}</option>`).join("")}</select></label><button type="reset">Reset</button><button type="button" data-enrollment-csv>Download CSV</button></form><div class="enrollment-notice" role="note"><strong>Partial coverage: ${packet.reporting_schools} of ${packet.total_schools} schools have submitted reviewed reports.</strong><p>${esc(packet.coverage_note)} No year-over-year change is calculated because periods and definitions are not matched.</p></div><div class="kpi-strip">${tile(selected ? "Selected school K–12" : "Latest submitted K–12", total === null ? "Awaiting updated enrollment" : number(total), "Preschool excluded; submitted schools only.", "2026–27 partial")}${tile("Schools reporting", `${packet.reporting_schools} of ${packet.total_schools}`, `${packet.total_schools - packet.reporting_schools} schools remain unreported; missing submissions are not zero.`, "2026–27")}${tile("Earlier K–12 baseline", number(packet.baseline.k12), "All six schools; preserved separately.", "2025–26 preliminary")}</div><div class="enrollment-content">${card("enrollment-submissions", "School submissions", grid(["School", "Submission status", "Latest K–12", "Grade-level preschool", "Reporting date / period", "Source report"], countRows), "Counts come from each school’s latest reviewed report. Reporting dates differ.")}<details class="enrollment-detail" id="enrollment-grades"><summary>Enrollment by grade</summary>${meta("2026–27")}${grid(["School", "Grade", "Students", "Population", "Reporting period"], grades)}</details><details class="enrollment-detail" id="enrollment-demographics"><summary>Available grade-level race and ethnicity</summary>${meta("2026–27")}<p>Only Lafayette’s submission includes these counts. Genesis does not provide race/ethnicity in this report. Preschool rows remain separate; no missing categories are inferred.</p>${demoRows.length ? grid(["School", "Grade", "Grade total", ...categories], demoRows) : "<p>No demographic counts are available for this selection.</p>"}</details>${card("enrollment-sources", "Source definitions and review", details || "<p>No submission is available for this selection.</p>", "Reviewed extractions retain the original file, reporting period and source positions.")}<details class="enrollment-detail" id="enrollment-history"><summary>Submission history</summary>${meta("2026–27")}${grid(["School", "Reporting period", "K–12", "Preschool", "Source report", "Submission ID", "Revision reference"], history)}</details></div><div class="definitions-band"><p>The 2025–26 preliminary baseline and these rolling 2026–27 reports are separate measures. An unreported school displays Awaiting updated enrollment, never zero.</p></div>${Dashboard.actions(topic)}</div>`;
    const form = document.querySelector(".enrollment-filters");
    form.onsubmit = (e) => e.preventDefault();
    form.onreset = (e) => {
      e.preventDefault();
      location.hash = topic;
    };
    form.onchange = (e) =>
      (location.hash =
        topic +
        (e.target.value === "all"
          ? ""
          : "?school=" + encodeURIComponent(e.target.value)));
  }
  document.addEventListener("click", (event) => {
    if (!event.target.closest("[data-enrollment-csv]")) return;
    const node = document.querySelector("#enrollment-submissions table");
    const rows = [
      ["Level", "Schools"],
      ["Academic year", "2026-27"],
      ["Coverage", packet.coverage_note],
      ...Array.from(node.rows, (r) =>
        Array.from(r.cells, (c) => c.textContent.trim()),
      ),
    ];
    const csv = rows
      .map((r) =>
        r.map((v) => '"' + String(v).replace(/"/g, '""') + '"').join(","),
      )
      .join("\r\n");
    download(
      new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8" }),
      "enrollment-updates.csv",
    );
  });
  return {
    load: () =>
      loading ??
      (loading = fetch("enrollment-updates.json")
        .then((r) => {
          if (!r.ok) throw Error("Could not load enrollment updates");
          return r.json();
        })
        .then((p) => (packet = p))
        .catch((e) => {
          loading = null;
          throw e;
        })),
    render,
    get packet() {
      return packet;
    },
  };
})();
