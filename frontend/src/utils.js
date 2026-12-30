export function km(a, b) {
  const r = Math.PI / 180;
  return (
    12742 *
    Math.asin(
      Math.min(
        1,
        Math.sqrt(
          Math.sin(((a.lat - b.lat) * r) / 2) ** 2 +
            Math.cos(a.lat * r) *
              Math.cos(b.lat * r) *
              Math.sin(((a.lon - b.lon) * r) / 2) ** 2,
        ),
      ),
    )
  );
}
export function filterRows(rows, org, q, p) {
  return rows
    .filter(
      (x) =>
        ["group", "component"].every(
          (k) => !q[k] || q[k] === "All" || x[k] === q[k],
        ) &&
        [org(x.bank).name, org(x.bank).city]
          .join(" ")
          .toLowerCase()
          .includes((q.city || "").toLowerCase()),
    )
    .map((x) => ({
      ...x,
      distance: p.lat != null && p.lon != null ? km(p, org(x.bank)) : null,
    }))
    .sort((a, b) => a.distance - b.distance);
}
