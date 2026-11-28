"use strict";
window.EnrollmentUpdates = (() => {
  let packet,
    loading,
    selectedRows = [];
  const topic = "enrollment-updates",
    charts = new Map(),
    models = new Map(),
    observers = [];
  const number = (v) =>
    v == null ? "Not available" : v.toLocaleString("en-US");
  const period = (r) =>
    r.report_date ?? `${r.reporting_period} (exact day not stated)`;
  const meta = (year) =>
    `<span class="level blue">&#9679; Schools</span><span class="year-chip">${esc(year)}</span>`;
  const color = (id) => Analytics.color(id);
  function list(labels, values) {
    return `<ul class="enrollment-values">${labels.map((label, i) => `<li><span>${esc(label)}</span><strong>${esc(Array.isArray(values[i]) ? values[i].map(number).join(" / ") : number(values[i]))}</strong></li>`).join("")}</ul>`;
  }
  function panel(
    id,
    title,
    summary,
    model,
    empty = "Awaiting updated enrollment for this selection.",
  ) {
    models.set(id, model);
    return `<article class="enrollment-chart" id="${id}"><div class="section-heading"><h3>${esc(title)}</h3><span>${meta("2026–27")}</span></div><p class="chart-summary">${esc(summary)}</p>${model.datasets.length ? `<div class="enrollment-plot"><canvas id="plot-${id}" role="img" aria-label="${esc(title)}. ${esc(summary)}"></canvas></div><details class="chart-values"><summary>Read chart values</summary>${model.datasets.map((d) => `<h4>${esc(d.label)}</h4>${list(model.labels, d.data)}`).join("")}</details>` : `<p class="enrollment-empty">${esc(empty)}</p>`}</article>`;
  }
  function render(params = new URLSearchParams()) {
    const previous = document.getElementById("canvas-" + topic),
      wasSlide = previous?.classList.contains("deck-active");
    for (const c of charts.values()) c.destroy();
    charts.clear();
    models.clear();
    observers.forEach((o) => o.disconnect());
    observers.length = 0;
    const school = params.get("school") ?? "all";
    Analytics.state[topic] = { ...Analytics.defaultState(topic), school };
    const selected = packet.schools.find((r) => r.school_id === school);
    selectedRows = selected ? [selected] : packet.schools;
    const submitted = selectedRows.filter((r) => r.submission),
      total = submitted.length
        ? submitted.reduce((n, r) => n + r.submission.k12, 0)
        : null;
    const grades = [
      ...new Set(
        submitted.flatMap((r) =>
          r.submission.grades
            .filter((g) => !g.grade.startsWith("PK"))
            .map((g) => g.grade),
        ),
      ),
    ].sort((a, b) => (a === "K" ? 0 : Number(a)) - (b === "K" ? 0 : Number(b)));
    const demographicSchools = submitted.filter((r) => r.demographics_k12);
    const categories = demographicSchools.length
      ? Object.keys(demographicSchools[0].demographics_k12).filter(
          (c) => c !== "statuses",
        )
      : [];
    const schoolModel = {
      type: "bar",
      labels: submitted.map((r) => r.school),
      datasets: submitted.length
        ? [
            {
              label: "K–12 students",
              data: submitted.map((r) => r.submission.k12),
              backgroundColor: submitted.map((r) => color(r.school_id)),
            },
          ]
        : [],
      rows: submitted,
    };
    const coverageModel = {
      type: "doughnut",
      labels: ["Submitted", "Awaiting updated enrollment"],
      datasets: [
        {
          label: "Schools",
          data: [
            packet.reporting_schools,
            packet.total_schools - packet.reporting_schools,
          ],
          backgroundColor: ["#003da5", "#dce1e7"],
        },
      ],
      global: true,
    };
    const gradeModel = {
      type: "bar",
      labels: grades,
      datasets: submitted.map((r) => ({
        label: r.school,
        data: grades.map(
          (g) => r.submission.grades.find((x) => x.grade === g)?.count ?? null,
        ),
        backgroundColor: color(r.school_id),
        reportingPeriod: period(r.submission),
      })),
    };
    const demoModel = {
      type: "bar",
      labels: categories,
      datasets: demographicSchools.map((r) => ({
        label: r.school,
        data: categories.map((c) => r.demographics_k12[c]),
        backgroundColor: color(r.school_id),
        reportingPeriod: period(r.submission),
      })),
    };
    const tile = (label, value, note, year) =>
      `<article class="mini-kpi"><span>${esc(label)}</span><strong>${esc(value)}</strong><small>${esc(note)}</small><span>${meta(year)}</span></article>`;
    const statuses = selectedRows
      .map(
        (r) =>
          `<article class="enrollment-school ${r.submission ? "is-submitted" : "is-missing"}" data-enrollment-school="${r.school_id}" style="--school-color:${color(r.school_id)}"><h3>${esc(r.school)}</h3><p class="submission-label">${esc(r.status)}</p>${r.submission ? `<strong>${number(r.submission.k12)} <small>K–12</small></strong><p>${number(r.submission.preschool)} grade-level preschool students, separate from K–12.</p><p class="source-date">${esc(period(r.submission))}</p>` : "<p>No count is shown until a report is reviewed.</p>"}</article>`,
      )
      .join("");
    const sourceNotes = submitted
      .map(
        (r) =>
          `<details class="enrollment-source"><summary>${esc(r.school)} — source notes</summary><p>${esc(r.submission.definition)}</p><p>${esc(r.submission.source_file)}; ${esc(period(r.submission))}. Printed all-grade total: ${number(r.submission.reported_all_grades)}; K–12: ${number(r.submission.k12)}; preschool: ${number(r.submission.preschool)}.</p><p>${esc(r.submission.school_mapping)}</p>${r.submission.state_aid_preschool !== null ? `<p>Grade-level PK enrollment is ${number(r.submission.preschool)}. PK membership claimed for state aid is ${number(r.submission.state_aid_preschool)}; this is not used as preschool enrollment.</p>` : ""}<details><summary>Extraction provenance</summary><p>Original source SHA-256: <code>${esc(r.submission.source_sha256)}</code>.</p><ul>${r.submission.grades.map((g) => `<li>Grade ${esc(g.grade)}: ${esc(JSON.stringify(g.provenance))}</li>`).join("")}</ul></details></details>`,
      )
      .join("");
    const history = packet.history
      .filter((e) => !selected || e.submission.school_id === selected.school_id)
      .map(
        (e) =>
          `<li><strong>${esc(packet.schools.find((r) => r.school_id === e.submission.school_id).school)}</strong> — ${esc(e.submission.reporting_period)}; ${number(e.submission.k12)} K–12; ${number(e.submission.preschool)} preschool. ${esc(e.submission.source_file)}${e.supersedes ? `; revised submission ${esc(e.supersedes)}` : ""}</li>`,
      )
      .join("");
    document.getElementById("panel-" + topic).innerHTML =
      `<div class="analytic-canvas dashboard-frame enrollment-frame" id="canvas-${topic}" data-canvas="${topic}">${Dashboard.titleBar(topic)}${Dashboard.levelKey()}<form class="canvas-filters enrollment-filters"><label class="filter-field" data-config-filter="school">School<select name="school"><option value="all">All six schools</option>${packet.schools.map((r) => `<option value="${r.school_id}"${r === selected ? " selected" : ""}>${esc(r.school)}</option>`).join("")}</select></label><button type="reset">Reset</button><button type="button" data-enrollment-csv>Download CSV</button></form><div class="enrollment-notice"><strong>Partial coverage: ${packet.reporting_schools} of ${packet.total_schools} schools.</strong><p>${esc(packet.coverage_note)} No year-over-year change is calculated.</p></div><div class="kpi-strip">${tile(selected ? "Selected school K–12" : "Latest submitted K–12", total === null ? "Awaiting updated enrollment" : number(total), "Preschool excluded; submitted schools only.", "2026–27 partial")}${tile("Schools reporting", `${packet.reporting_schools} of ${packet.total_schools}`, "Missing submissions are not zero.", "2026–27")}${tile("Earlier K–12 baseline", number(packet.baseline.k12), "All six schools; kept separate.", "2025–26 preliminary")}</div><div class="enrollment-chart-grid">${panel("enrollment-submissions", "K–12 enrollment by school", "Only submitted schools have bars. Reporting dates and definitions differ.", schoolModel)}${panel("enrollment-coverage", "Submission coverage", "All six schools: this donut counts reports, not students. Coverage is unchanged by the school filter.", coverageModel)}${panel("enrollment-grades", "K–12 students by grade", "Preschool is excluded. Unreported grades remain gaps; reporting periods are shown in bar tooltips.", gradeModel)}${panel(
        "enrollment-demographics",
        "K–12 race and ethnicity",
        demographicSchools.length
          ? `Published counts for ${demographicSchools.map((r) => r.school).join(", ")} only. Preschool is excluded.${
              submitted.some((r) => !r.demographics_k12)
                ? ` No demographic counts were provided by ${submitted
                    .filter((r) => !r.demographics_k12)
                    .map((r) => r.school)
                    .join(", ")}.`
                : ""
            }`
          : "No complete K–12 demographic counts are available for this selection.",
        demoModel,
        "No demographic counts provided in the selected submission.",
      )}</div><section class="enrollment-status"><h3>School submission status</h3><div class="enrollment-status-grid">${statuses}</div></section><details class="enrollment-notes" id="enrollment-sources"><summary>Source definitions and review</summary>${sourceNotes || "<p>No reviewed submission for this selection.</p>"}</details><details class="enrollment-notes" id="enrollment-history"><summary>Submission history</summary><ul>${history || "<li>No reviewed submission for this selection.</li>"}</ul></details><div class="definitions-band"><p>Rolling 2026–27 reports remain separate from the 2025–26 preliminary baseline. Missing submissions are not zero, and no year-over-year change is inferred.</p></div>${Dashboard.actions(topic)}</div>`;
    const frame = document.getElementById("canvas-" + topic);
    if (typeof presenting !== "undefined" && presenting) {
      const i = deck.findIndex((n) => n.id === frame.id);
      if (i >= 0) {
        deck[i] = frame;
        frame.classList.add("deck-panel");
        if (wasSlide) frame.classList.add("deck-active");
      }
    }
    const form = frame.querySelector("form");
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
    for (const [id, model] of models) draw(id, model);
  }
  function draw(id, m) {
    const canvas = document.getElementById("plot-" + id);
    if (!canvas) return;
    if (!window.Chart) {
      canvas.parentElement.hidden = true;
      canvas.closest("article").querySelector(".chart-values").open = true;
      return;
    }
    const donut = m.type === "doughnut";
    const labelsPlugin = {
      id: "enrollmentValues",
      afterDatasetsDraw(chart) {
        if (donut) {
          const a = chart.chartArea,
            ctx = chart.ctx;
          ctx.save();
          ctx.textAlign = "center";
          ctx.fillStyle = "#003da5";
          ctx.font = "bold 28px system-ui";
          ctx.fillText(
            packet.reporting_schools + " of " + packet.total_schools,
            (a.left + a.right) / 2,
            (a.top + a.bottom) / 2,
          );
          ctx.font = "12px system-ui";
          ctx.fillText(
            "schools reporting",
            (a.left + a.right) / 2,
            (a.top + a.bottom) / 2 + 22,
          );
          ctx.restore();
          return;
        }
        const ctx = chart.ctx;
        ctx.save();
        ctx.font = (m.datasets.length > 1 ? "10px" : "12px") + " system-ui";
        ctx.fillStyle = "#243448";
        chart.data.datasets.forEach((d, di) => {
          const meta = chart.getDatasetMeta(di);
          if (meta.hidden) return;
          meta.data.forEach((bar, i) => {
            if (d.data[i] == null) return;
            const value = number(d.data[i]),
              width = ctx.measureText(value).width;
            const x = bar.x + 6;
            ctx.fillStyle =
              x + width < chart.chartArea.right ? "#243448" : "#fff";
            ctx.textAlign =
              x + width < chart.chartArea.right ? "left" : "right";
            ctx.fillText(
              value,
              x + width < chart.chartArea.right ? x : bar.x - 6,
              bar.y + 4,
            );
          });
        });
        ctx.restore();
      },
    };
    const c = new Chart(canvas, {
      type: m.type,
      data: {
        labels: m.labels,
        datasets: m.datasets.map((d) => ({
          ...d,
          maxBarThickness: 24,
          borderWidth: donut ? 2 : 0,
          borderColor: "#fff",
          borderRadius: donut ? 0 : 4,
        })),
      },
      plugins: [labelsPlugin],
      options: {
        responsive: false,
        maintainAspectRatio: false,
        animation: false,
        indexAxis: "y",
        cutout: donut ? "68%" : undefined,
        layout: { padding: { right: 20 } },
        scales: donut
          ? {}
          : {
              x: {
                beginAtZero: true,
                suggestedMax:
                  Math.max(
                    1,
                    ...m.datasets.flatMap((d) =>
                      d.data.filter((v) => v != null),
                    ),
                  ) * 1.12,
                title: { display: true, text: "K–12 students" },
                ticks: { font: { size: 12 }, precision: 0 },
              },
              y: {
                grid: { display: false },
                ticks: {
                  autoSkip: false,
                  font: { size: 12 },
                  callback: function (v) {
                    const text = this.getLabelForValue(v);
                    return text.length > 25
                      ? (text.match(/.{1,24}(?:\s|$)/g) ?? text)
                      : text;
                  },
                },
              },
            },
        plugins: {
          legend: {
            display: donut || m.datasets.length > 1,
            position: "bottom",
            labels: { font: { size: 12 }, usePointStyle: true },
          },
          tooltip: {
            callbacks: {
              label: (ctx) =>
                donut
                  ? `${ctx.label}: ${ctx.raw} of ${packet.total_schools} schools`
                  : `${ctx.dataset.label}: ${number(ctx.raw)} K–12; ${m.rows ? period(m.rows[ctx.dataIndex].submission) : (ctx.dataset.reportingPeriod ?? "2026–27")}`,
            },
          },
        },
      },
    });
    charts.set(id, c);
    const observer = new ResizeObserver(() => {
      const r = canvas.parentElement.getBoundingClientRect();
      if (r.width && r.height)
        c.resize(Math.max(1, r.width), Math.max(1, r.height));
    });
    observer.observe(canvas.parentElement);
    observers.push(observer);
  }
  document.addEventListener("click", (event) => {
    if (!event.target.closest("[data-enrollment-csv]")) return;
    const rows = [
      ["Level", "Schools"],
      ["Academic year", "2026-27"],
      ["Coverage", packet.coverage_note],
      [
        "School",
        "Status",
        "K–12",
        "Grade-level preschool",
        "Reporting period",
        "Source report",
      ],
      ...selectedRows.map((r) => [
        r.school,
        r.status,
        r.submission ? number(r.submission.k12) : "Not available",
        r.submission ? number(r.submission.preschool) : "Not available",
        r.submission ? period(r.submission) : "Not available",
        r.submission?.source_file ?? "Not available",
      ]),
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
    models,
    get packet() {
      return packet;
    },
  };
})();
