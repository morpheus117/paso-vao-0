import test from "node:test";
import assert from "node:assert/strict";
import { nearby } from "./gps.mjs";
const p = { latitude: 0, longitude: 0, accuracy: 10 };
const a = {
  ...p,
  route: "demo",
  id: "demo",
  coordinatesVerified: true,
  validated: true,
};
test("único compatible", () => assert.equal(nearby(p, [a], "demo"), a));
for (const [name, entries, pos] of [
  ["vacío", []],
  ["ambiguo", [a, { ...a, route: "otra" }]],
  ["otra ruta", [{ ...a, route: "otra" }]],
  ["precisión", [a], { ...p, accuracy: 31 }],
  ["sin validar", [{ ...a, validated: false }]],
  ["coordenadas dudosas", [{ ...a, coordinatesVerified: false }]],
  ["lejos", [{ ...a, latitude: 1 }]],
  ["borde", [{ ...a, latitude: 0.00085 }]],
])
  test(name, () => assert.equal(nearby(pos || p, entries, "demo"), null));
