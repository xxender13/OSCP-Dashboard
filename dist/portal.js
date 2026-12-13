"use strict";
window.Portal = (() => {
  const groups = () => dashboardConfig.portal.groups;
  const icon = (id) => {
    const paths = {
      schools:
        "M3 21h18M5 21V7l7-4 7 4v14M9 21v-6h6v6M8 9h1m6 0h1M8 12h1m6 0h1",
      students:
        "M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8M22 21v-2a4 4 0 0 0-3-4M16 3a4 4 0 0 1 0 8",
      academic: "M4 20V10m8 10V4m8 16v-7M2 21h20",
      community: "M12 21s-9-6-9-12a5 5 0 0 1 9-3 5 5 0 0 1 9 3c0 6-9 12-9 12",
    };
    return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[id] ?? paths.academic}"/></svg>`;
  };
  const cards = () =>
    `<div class="portal-dashboard-cards">${groups()
      .map(
        (g) =>
          `<a class="portal-dashboard-card" href="#${g.id}" data-portal-dashboard="${g.id}"><span class="portal-card-icon">${icon(g.icon)}</span><h3>${esc(g.label)}</h3><p>${esc(g.description)}</p><span class="portal-card-open">Open dashboard <span aria-hidden="true">→</span></span></a>`,
      )
      .join("")}</div>`;
  function home() {
    const count = data.schools.length,
      buildings = data.directory.length,
      enrolled = data.kpi_metrics.students;
    return shell(
      "home",
      "",
      [],
      `<div class="portal-home-page dashboard-frame" id="canvas-home" data-canvas="home"><section class="portal-hero"><p class="portal-eyebrow">Saint Louis University · OSCP</p><h2>${esc(dashboardConfig.portal.headline)}</h2><p id="home-intro">${esc(dashboardConfig.intro)}</p><a class="portal-button" href="#dashboards">Explore Dashboards <span aria-hidden="true">→</span></a><span class="portal-hero-note">School &amp; Community Impact Portal</span></section><section class="portal-section portal-about" aria-labelledby="portal-about-title"><div><p class="portal-eyebrow">About OSCP</p><h2 id="portal-about-title">Schools, students and community connections</h2></div><p>The Office of School and Community Partnerships (OSCP) connects Saint Louis University’s School of Education with local schools and organizations. Its work brings together research, practice and community engagement to support students, educators and communities. This portal describes charter school sponsorship and reported educational and community initiatives.</p><p>Explore the information by topic, choose a school and read each figure with its source and reporting period. The figures describe reported activity and outcomes; they do not establish that SLU sponsorship caused them. <a href="https://www.slu.edu/education/institutes/office-of-school-and-community-partnerships/" target="_blank" rel="noopener noreferrer">Visit the OSCP website (opens in a new tab)</a>.</p></section><section class="portal-section" aria-labelledby="glance-title"><p class="portal-eyebrow">Reported scope</p><h2 id="glance-title">Impact at a Glance</h2><div class="portal-glance"><article><strong>${count}</strong><h3>Sponsored Charter Networks</h3><p>The six sponsored charter schools.<br>Directory: June 2026.</p></article><article><strong>${buildings}</strong><h3>School-Building Records</h3><p>School buildings at ${data.directory_summary.distinct_normalized_street_addresses} street addresses.<br>Directory: June 2026.</p></article><article><strong>${fmt(enrolled.value)}</strong><h3>Preliminary K–12 Students Enrolled</h3><p>${esc(enrolled.year)}.<br>Six-school baseline; separate from rolling updates.</p></article><article><strong>~$100,000</strong><h3>Annual Community Sponsorships</h3><p>Annual sponsorships and donations supporting approximately 15 community organizations.<br>Per fiscal year; approximate support estimate.</p></article></div></section><section class="portal-section portal-dashboard-section" id="portal-dashboard-directory"><p class="portal-eyebrow">Find your view</p><h2>Explore Our Dashboards</h2>${cards()}</section><section class="portal-section" aria-labelledby="initiatives-title"><p class="portal-eyebrow">Work and initiatives</p><h2 id="initiatives-title">How OSCP connects the work</h2><div class="portal-initiatives">${[
        [
          "Charter school sponsorship",
          "Sponsorship provides the institutional context for the schools shown in this portal. School profiles identify the sponsored schools and their school buildings.",
        ],
        [
          "Academic performance and accountability",
          "Published performance and growth reports support transparent educational accountability. Comparisons retain their reporting populations and limitations.",
        ],
        [
          "Scholarships",
          "Tuition commitments and educational program support are described with their beneficiary groups, reporting periods and funding definitions.",
        ],
        [
          "Student engagement",
          "Reported campus visits, STEM activities and student programs describe different forms of participation. Repeated participation is separate from unique students.",
        ],
        [
          "Community partnerships and support",
          "Reported organization-level support is kept distinct from individual requests and from confirmed payments.",
        ],
      ]
        .map(
          ([title, text]) =>
            `<article><h3>${title}</h3><p>${text}</p></article>`,
        )
        .join(
          "",
        )}</div></section><section class="portal-section portal-data-note"><div><p class="portal-eyebrow">About the Data</p><h2>Clear sources. Visible reporting periods.</h2></div><p>Sources include Missouri DESE enrollment, demographic, assessment and growth reports; reviewed school-submitted enrollment updates; and staff-reported program and community information. Reporting years differ. Preliminary, partial, estimated and planned figures remain labelled.</p><a class="portal-text-link" href="#about">Read the methodology and definitions →</a></section><section class="portal-section community-highlight"><p class="portal-eyebrow">Community connections</p><h2>Learning beyond the classroom</h2><p>Explore campus visits, STEM activities and community events. Reports distinguish planned activities, participation instances and program enrollment.</p><a class="portal-text-link" href="#community-impact">Explore Student Engagement <span aria-hidden="true">&rarr;</span></a></section><p class="portal-home-caption">Figures describe reported schools, outcomes and activities. Participation is not the same as unique students served, and commitments are not confirmed expenditures.</p></div>`,
    );
  }
  function hub() {
    return shell(
      "dashboards",
      "",
      [],
      `<div class="portal-hub dashboard-frame" id="canvas-dashboards" data-canvas="dashboards"><div class="portal-page-heading"><p class="portal-eyebrow">Explore the portal</p><h2>Four dashboards. One connected view.</h2><p>Choose a topic below. School-level detail, advanced filters and downloads stay within the relevant dashboard.</p></div><div id="portal-dashboard-cards">${cards()}</div><details class="portal-detail-directory"><summary>Detailed views and downloads</summary><div>${dashboardConfig.dashboards
        .filter((d) => !["home", "dashboards"].includes(d.id))
        .map(
          (d) =>
            `<a href="#${d.id}"><strong>${esc(d.nav_label)}</strong><span>${esc(d.question)}</span></a>`,
        )
        .join("")}</div></details></div>`,
    );
  }
  function resolve(path, params) {
    const [first, section] = path.split("/");
    const g = groups().find((g) => g.id === first);
    if (g) {
      if (g.id === "community-impact" && !params.has("view"))
        params.set("view", "engagement");
      return { topic: g.default_topic, section, group: g };
    }
    if (first === "enrollment-updates" && section === "enrollment-history")
      return { topic: first, section: "enrollment-sources" };
    if (first === "home" && ["home-scorecard", "scorecard"].includes(section))
      return { topic: "baseline-overview", section: "home-scorecard" };
    return { topic: first, section };
  }
  function groupFor(topic, section) {
    if (topic === "explore")
      return groups().find(
        (g) =>
          g.id ===
          (["history", "groups"].includes(section ?? reportActive)
            ? "student-demographics"
            : (section ?? reportActive) === "directory"
              ? "enrollment-schools"
              : "academic-outcomes"),
      );
    return groups().find((g) => g.topics.includes(topic));
  }
  function sync(topic, section) {
    const g = groupFor(topic, section);
    document.body.classList.toggle("portal-landing", topic === "home");
    document.body.classList.toggle("portal-directory", topic === "dashboards");
    const primary =
      topic === "home"
        ? "home"
        : topic === "schools"
          ? "schools"
          : topic === "about"
            ? "about"
            : "dashboards";
    document.querySelectorAll("[data-primary-nav]").forEach((a) => {
      if (a.dataset.primaryNav === primary)
        a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    });
    document.getElementById("portal-groupbar").innerHTML = groups()
      .map(
        (item) =>
          `<a href="#${item.id}"${g === item ? ' aria-current="page"' : ""}>${esc(item.label)}</a>`,
      )
      .join("");
    const links = g?.views ?? [];
    document.getElementById("portal-viewbar").innerHTML = g
      ? `<span class="portal-view-label">${esc(g.label)}</span>${links.map((v) => `<a href="#${v.path}"${v.path.split("/")[0] === topic && (!v.path.includes("/") || v.path.split("/")[1] === (section ?? reportActive)) ? ' aria-current="page"' : ""}>${esc(v.label)}</a>`).join("")}`
      : "";
    document.querySelector(".tabs").hidden = !g;
    document
      .querySelectorAll("#dashboard > [role=tabpanel]")
      .forEach((p) =>
        p.setAttribute(
          "aria-label",
          dashboardConfig.dashboards.find((d) => "panel-" + d.id === p.id)
            ?.nav_label ?? "",
        ),
      );
    if (["home", "dashboards"].includes(topic) && !presenting)
      window.scrollTo({ top: 0, behavior: "instant" });
    if (topic === "home")
      document.title =
        "School & Community Impact Portal | Saint Louis University";
    else
      document.title =
        (g?.label ??
          dashboardConfig.dashboards.find((d) => d.id === topic)?.nav_label) +
        " | SLU OSCP";
  }
  return { home, hub, cards, resolve, sync, groupFor };
})();
