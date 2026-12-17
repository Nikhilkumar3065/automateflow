import test from "node:test";
import assert from "node:assert/strict";
import { upstream, invalidate, expected, observed, paths, insertReference } from "../src/components/samples.js";

const nodes = ["start", "check", "left", "right", "join", "end"].map(id =>
  ({ id, data: { type: id === "start" ? "trigger" : "transform" } }));
const edges = [["start","check"],["check","left"],["check","right"],["left","join"],["right","join"],["join","end"]]
  .map(([source, target]) => ({ source, target }));

test("only ancestors appear and branch-only sources are marked at joins", () => {
  const sources = upstream("join", nodes, edges);
  assert.deepEqual(sources.map(n => n.id), ["start","check","left","right"]);
  assert.deepEqual(sources.filter(n => n.optional).map(n => n.id), ["left","right"]);
  assert.deepEqual(upstream("right", nodes, edges).map(n => n.id), ["start","check"]);
});

test("upstream change invalidates descendants without losing independent tests", () => {
  const results = new Map(nodes.map(n => [n.id, { status: "success" }]));
  assert.deepEqual([...invalidate(results, edges, ["left"]).keys()], ["start","check","right"]);
  assert.equal(invalidate(results, edges, ["start"]).size, 0);
});

test("nested indexes omit masked parents and unsupported keys", () => {
  assert.deepEqual(paths({ people: [{ score: 42, token: "[REDACTED]" }], "bad.key": 1 }),
    [{ path: "people.0.score", value: 42 }]);
});

test("expected AI fields and runtime storage fields exclude preview-only data", () => {
  assert.deepEqual(expected({ type: "ai", config: { operation: "classify" } }), { category: null });
  assert.deepEqual(expected({ type: "ai", config: { operation: "extract", fields: ["city"] } }), { city: null });
  const results = new Map([["save", { status: "success", output: { preview: true } }]]);
  assert.equal(observed({ id: "save", data: { type: "storage" } }, results), null);
  assert.deepEqual(Object.keys(expected({ type: "storage" })), ["saved","record_id","collection"]);
});

test("insert standalone values, JSON fields and embedded text at selection", () => {
  const ref = "{{start.people.0.score}}";
  assert.deepEqual(JSON.parse(insertReference("{}", 0, 0, ref, true, true)), { score: ref });
  assert.equal(JSON.parse(insertReference('""', 0, 0, ref, true)), ref);
  assert.equal(insertReference("Hi world!", 3, 8, ref, false), "Hi " + ref + "!");
  assert.equal(JSON.parse(insertReference('{"a":"Hi "}', 9, 9, ref, true, true)).a, "Hi " + ref);
  assert.equal(JSON.parse(insertReference('{"a": }', 6, 6, ref, true, true)).a, ref);
  assert.throws(() => insertReference('{"a":1}', 2, 2, ref, true, true));
});
