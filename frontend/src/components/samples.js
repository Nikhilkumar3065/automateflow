function ancestors(id, edges, skip) {
  const seen = new Set([id]);
  for (const target of seen) {
    for (const edge of edges) {
      if (edge.target === target && edge.source !== skip) seen.add(edge.source);
    }
  }
  seen.delete(id);
  return seen;
}

export function upstream(id, nodes, edges) {
  const parents = ancestors(id, edges);
  const trigger = nodes.find(n => n.data.type === "trigger");
  return nodes.filter(n => parents.has(n.id)).map(n => ({
    ...n, optional: ancestors(id, edges, n.id).has(trigger?.id),
  }));
}

// A new sample or changed configuration also invalidates dependent tests.
export function invalidate(results, edges, ids) {
  const stale = new Set(ids);
  for (const id of stale) {
    for (const edge of edges) if (edge.source === id) stale.add(edge.target);
  }
  const next = new Map(results);
  for (const id of stale) next.delete(id);
  return next;
}

export function expected({ type, config }) {
  switch (type) {
    case "trigger": return config.trigger_type === "schedule"
      ? { scheduled_for: null, trigger_type: null } : config.sample_data ?? {};
    case "transform": return config.mapping ?? {};
    case "condition": return { result: null, branch: null };
    case "storage": return { saved: null, record_id: null, collection: null };
    case "http": return { status_code: null, body: null };
    case "email": return { sent: null, recipient: null, subject: null };
    case "ai": {
      const fields = config.operation === "extract" ? config.fields :
        [{ classify: "category", summarize: "summary", write: "text" }[config.operation]];
      return Object.fromEntries((Array.isArray(fields) ? fields : []).map(key => [key, null]));
    }
    default: return {};
  }
}

export function observed(node, results) {
  const test = results.get(node.id);
  if (test?.status !== "success" || node.data.type === "storage") return null;
  return test.output;
}

export function paths(object, prefix = "") {
  const fields = [];
  if (!object || typeof object !== "object") return fields;
  for (const [key, value] of Object.entries(object)) {
    if (!/^[a-zA-Z0-9_-]+$/.test(key)) continue;
    const path = prefix + key;
    if (!JSON.stringify(value).includes("[REDACTED]")) fields.push({ path, value });
    fields.push(...paths(value, path + "."));
  }
  return fields;
}

export function insertReference(text, start, end, ref, json, objectField) {
  const before = text.slice(0, start);
  const after = text.slice(end);
  if (!json) return before + ref + after;
  const inString = (before.replace(/\\./g, "").match(/"/g) ?? []).length % 2;
  if (inString) {
    if (/^[^"]*"\s*:/.test(after)) throw Error("Field names must be literal.");
    return before + ref + after;
  }
  if (/[:[,]\s*$/.test(before) && /^\s*[,}\]]/.test(after))
    return before + JSON.stringify(ref) + after;
  if (objectField && (start === end || (start === 0 && end === text.length))) {
    const obj = !text.trim() || (start === 0 && end === text.length) ? {} : JSON.parse(text);
    if (obj && typeof obj === "object" && !Array.isArray(obj)) {
      const key = ref.slice(2, -2).split(".").at(-1);
      if (Object.hasOwn(obj, key)) throw Error("Select the value to replace inside its quotes.");
      return JSON.stringify({ ...obj, [key]: ref }, null, 2);
    }
  }
  if (!objectField && (!text || text === '""' || text === '{}')) return JSON.stringify(ref);
  return before + JSON.stringify(ref) + after;
}
