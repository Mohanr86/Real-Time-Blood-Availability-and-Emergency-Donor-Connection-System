import { test, expect } from "vitest";
import { filterRows, km } from "./utils";
test("great circle distance", () =>
  expect(km({ lat: 0, lon: 0 }, { lat: 0, lon: 1 })).toBeCloseTo(111.195, 2));
test("group, component and geography", () => {
  const entries = [
    { group: "B-", bank: 1, component: "Plasma" },
    { group: "B+", bank: 1, component: "Plasma" },
  ];
  expect(
    filterRows(
      entries,
      () => ({ name: "East", city: "Test" }),
      { group: "B-", component: "Plasma", city: "east" },
      {},
    ),
  ).toHaveLength(1);
});
