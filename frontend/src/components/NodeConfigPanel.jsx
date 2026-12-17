import { useEffect, useRef, useState } from "react";
import DataPicker from "./DataPicker";
import { insertReference } from "./samples";
import { listCredentials } from "../services/credentialService";

const choices = {
  method: "GET POST PUT PATCH DELETE HEAD OPTIONS",
  operator: "equals not_equals greater_than less_than greater_than_or_equal less_than_or_equal contains not_contains is_empty is_not_empty",
  operation: "classify extract summarize write",
};
const optional = ["instructions", "timeout", "output_schema", "headers"];
const labels = { to: "Recipient", interval_seconds: "Interval (seconds)", url: "URL",
  data: "Data to save", mapping: "Output mappings", timeout: "Timeout (seconds)", credential_id: "Credential" };

export default function NodeConfigPanel({ node, update, invalid, setInvalid, sources, results }) {
  const { name, config, type } = node.data;
  const [raw, setRaw] = useState({});
  const [output, setOutput] = useState("");
  const [reference, setReference] = useState("");
  const [credentials, setCredentials] = useState([]);
  const [target, setTarget] = useState("");
  const [hint, setHint] = useState("");
  const editor = useRef(null);

  function focus(key, event) {
    editor.current = event.target;
    setTarget(key);
    setHint("");
  }

  function insert(ref) {
    const el = editor.current;
    const objectField = ["mapping", "headers", "data"].includes(target);
    const json = objectField || ["left", "right"].includes(target) || (type === "http" && target === "body");
    try {
      const text = insertReference(el.value, el.selectionStart, el.selectionEnd, ref, json, objectField);
      if (target === "reference") setReference(text);
      else if (json) {
        change(target, JSON.parse(text));
        setRaw({ ...raw, [target]: text });
        setInvalid("");
      } else change(target, text);
      setHint("");
    } catch {
      setHint("Select a value inside its quotes or use an empty object for a new field.");
    }
  }

  useEffect(() => {
    if (type === "http") listCredentials().then(r => setCredentials(r.data)).catch(() => setCredentials(null));
  }, [type]);

  const fields = {
    manual: ["sample_data"], schedule: ["interval_seconds"], webhook: [],
    http: ["method", "url", "headers", "body", "credential_id", "timeout"],
    email: ["to", "subject", "body"], storage: ["collection", "data"], transform: ["mapping"],
    condition: ["left", "operator", ...(["is_empty", "is_not_empty"].includes(config.operator) ? [] : ["right"])],
    ai: ["operation", "input", ...(config.operation === "classify" ? ["categories"] :
      config.operation === "extract" ? ["fields"] : []), "instructions", "output_schema"],
  };

  function change(key, value) {
    const next = { ...config, [key]: value };
    if (value === undefined || (value === "" && optional.includes(key))) delete next[key];
    if (key === "operator") {
      if (["is_empty", "is_not_empty"].includes(value)) delete next.right;
      else if (!("right" in next)) next.right = "";
    }
    if (key === "operation") {
      delete next.fields;
      delete next.categories;
      if (value === "classify") next.categories = [];
      if (value === "extract") next.fields = [];
    }
    update({ config: next });
  }

  function field(key) {
    const value = config[key];
    if (choices[key]) return <select value={value} onChange={e => {
      setRaw({});
      change(key, e.target.value);
    }}>{choices[key].split(" ").map(item => <option key={item}>{item}</option>)}</select>;
    if (key === "credential_id") return <>
      <select value={value ?? ""} onChange={e => change(key, Number(e.target.value) || undefined)}>
        <option value="">None</option>
        {credentials?.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
        {value && !credentials?.some(c => c.id === value) && <option value={value}>Unavailable</option>}
      </select>{!credentials && "Could not load credentials."}
    </>;
    if (["timeout", "interval_seconds"].includes(key)) return <input type="number" min="1"
      value={value ?? ""} onChange={e => change(key, e.target.value ? Number(e.target.value) : undefined)} />;
    const props = { value: value ?? "", onChange: e => change(key, e.target.value) };
    if (["subject", "url", "to", "collection"].includes(key)) return <input {...props} />;
    if (["input", "instructions"].includes(key) || (type === "email" && key === "body"))
      return <textarea rows={4} {...props} />;

    return <> (JSON)
      <textarea rows={4} spellCheck={false} value={raw[key] ?? JSON.stringify(value, null, 2) ?? ""}
        onChange={e => {
          const text = e.target.value;
          setRaw({ ...raw, [key]: text });
          try {
            const parsed = !text && (optional.includes(key) || key === "body") ? undefined : JSON.parse(text);
            setInvalid("");
            change(key, parsed);
          } catch {
            setInvalid(key);
          }
        }} />
    </>;
  }

  return <>
    <strong>{node.id}</strong>
    <label>Node name<input maxLength={200} value={name} onChange={e => update({ name: e.target.value })} /></label>
    {config.trigger_type === "webhook" && <p>Save and activate, then use Show Webhook URL above. POST a JSON object to that private URL.</p>}
    {type === "email" && <p>Local Mailpit only (127.0.0.1 port 1025).</p>}
    {type === "http" && <p>Use a saved credential. Keep secrets out of headers and URLs.</p>}
    <small>Quote JSON strings, including references like {"\"{{start.name}}\""}.
      {type === "ai" && " Use arrays of strings for categories or fields."}</small>
    {type !== "trigger" && <small>Focus a text or mapping field to pick upstream data.</small>}
    {fields[config.trigger_type ?? type].map(key => <label key={key}
      onFocus={event => focus(["url","headers","body","to","subject","data","collection","left","right","mapping","input","instructions"].includes(key) ? key : "", event)}
      inert={!!invalid && invalid !== key}>
      {labels[key] ?? key.replaceAll("_", " ")}{field(key)}
    </label>)}
    {type === "transform" && <div inert={!!invalid}>
      <label>Output field<input value={output} onChange={e => setOutput(e.target.value)} /></label>
      <label>Text or reference<input value={reference} onFocus={e => focus("reference", e)} onChange={e => setReference(e.target.value)} /></label>
      <button disabled={!output.trim() || Object.hasOwn(config.mapping ?? {}, output.trim())}
        onClick={() => {
          change("mapping", { ...config.mapping, [output.trim()]: reference });
          setRaw({});
          setOutput("");
          setReference("");
        }}>Add mapping</button>
    </div>}
    {target && (!invalid || invalid === target) && <DataPicker sources={sources} results={results}
      field={target} insert={insert} />}
    {hint && <p role="alert">{hint}</p>}
  </>;
}
