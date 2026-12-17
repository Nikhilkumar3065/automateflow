import { expected, observed, paths } from "./samples";

export default function DataPicker({ sources, results, insert, field }) {
  return <div className="data-picker">
    <strong>Insert into {field}</strong>
    {!sources.length && <p>Connect an upstream step first.</p>}
    {sources.map(source => {
      const output = observed(source, results);
      const actual = paths(output);
      const showExpected = !output || (source.data.config.trigger_type === "schedule" && !actual.length);
      const fields = showExpected ? paths(expected(source.data)) : actual;
      return <details key={source.id}>
        <summary>{source.data.name} · {showExpected ? "Expected" : "Observed"}</summary>
        <small>{source.id}</small>
        {source.optional && <p>May be skipped on another branch.</p>}
        {source.data.type === "storage" && <small>Preview only. Runtime fields shown.</small>}
        {!fields.length && <small>No available fields. Test this step with sample data.</small>}
        {fields.map(({ path, value }) => <button key={path} type="button"
          onClick={() => insert("{{" + source.id + "." + path + "}}")}>
          {path}{!showExpected && <small>{JSON.stringify(value).slice(0, 90)}</small>}
        </button>)}
      </details>;
    })}
  </div>;
}
