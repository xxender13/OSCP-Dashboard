"use strict";
window.PublicDisplay = Object.freeze({
  office: "Office of School and Community Partnerships",
  networkOrder: ["048914", "115911", "048922", "048905", "048925", "115926"],
  compareSchools(a, b) {
    const rank = r => this.networkOrder.indexOf(r.lea ?? r["DESE LEA"] ?? r.school_id);
    return rank(a) - rank(b);
  },
  grades(value) {
    return String(value).replace(/\b0+(\d+)/g, (_, n) => String(Number(n))).replace(/-/g, "–");
  },
});
