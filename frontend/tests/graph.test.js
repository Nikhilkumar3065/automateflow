import test from "node:test";
import assert from "node:assert/strict";
import { canConnect, loadGraph, serialize } from "../src/components/graph.js";

const nodes = ["trigger", "condition", "transform", "transform", "storage"].map((type, i) =>
  ({ id: String(i), type, config: {}, name: type }));
const graph = loadGraph(JSON.stringify({ nodes, edges: [] }));
const link = (source, target, sourceHandle) => ({ source, target, sourceHandle });

test("a condition can split and rejoin once per output", () => {
  const edges = [];
  for (const edge of [link("0","1"), link("1","2","true"), link("1","3","false"), link("2","4"), link("3","4")]) {
    assert.ok(canConnect(graph.nodes, edges, edge));
    edges.push(edge);
    assert.ok(!canConnect(graph.nodes, edges, edge));
  }
  for (const bad of [link("4","1"), link("4","0"), link("4","4"), link("1","4","false"),
    link("1","4","other"), link("4","2","true"), link("4","missing")]) {
    assert.ok(!canConnect(graph.nodes, edges, bad));
  }
});

test("legacy layout, branch and position round trip without selection or dimensions", () => {
  const edges = [{ id: "branch", ...link("1","2","true") }];
  const loaded = loadGraph(JSON.stringify({ nodes, edges }));
  assert.notDeepEqual(loaded.nodes[0].position, loaded.nodes[1].position);
  loaded.nodes[1].position = { x: -12.5, y: 180 };
  loaded.nodes[1].selected = true;
  loaded.nodes[1].measured = { width: 120 };
  const saved = JSON.parse(serialize(loaded.nodes, loaded.edges));
  assert.deepEqual(saved.edges, edges);
  assert.deepEqual(saved.nodes[1], { ...nodes[1], position: loaded.nodes[1].position });
  assert.deepEqual(loadGraph(JSON.stringify(saved)).nodes[1].position, loaded.nodes[1].position);
});
