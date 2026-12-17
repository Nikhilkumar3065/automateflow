export function loadGraph(text) {
  try {
    const { nodes, edges } = JSON.parse(text);
    return {
      nodes: nodes.map(({ id, position, type, name, config }, index) => ({
        id, type: "workflow",
        position: position ?? { x: index % 4 * 240, y: Math.floor(index / 4) * 160 },
        data: { type, name, config },
      })),
      edges: edges.map(edge => ({ ...edge, label: edge.sourceHandle })),
    };
  } catch {
    return null;
  }
}

export function serialize(nodes, edges) {
  return JSON.stringify({
    nodes: nodes.map(({ id, position, data }) => ({ id, ...data, position })),
    edges: edges.map(({ id, source, target, sourceHandle }) =>
      ({ id, source, target, sourceHandle: sourceHandle || undefined })),
  }, null, 2);
}

export function canConnect(nodes, edges, { source, target, sourceHandle, targetHandle }) {
  const from = nodes.find(n => n.id === source);
  const to = nodes.find(n => n.id === target);
  if (!from || !to || to.data.type === "trigger" || targetHandle != null) return false;
  if (from.data.type === "condition" ? !["true", "false"].includes(sourceHandle) : sourceHandle != null) return false;
  if (edges.some(e => e.source === source &&
    (e.target === target || (e.sourceHandle ?? null) === (sourceHandle ?? null)))) return false;

  // Adding source -> target would close a loop if target already reaches source.
  const reachable = new Set([target]);
  for (const id of reachable) {
    if (id === source) return false;
    for (const edge of edges) if (edge.source === id) reachable.add(edge.target);
  }
  return true;
}
