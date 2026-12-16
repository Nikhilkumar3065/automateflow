import { useEffect, useState } from "react";
import { getRun, getRuns } from "../services/executionService";

export default function useRuns(id) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(true);
  const [revision, setRevision] = useState(0);

  useEffect(() => {
    let timer;
    const controller = new AbortController();
    const signal = controller.signal;
    async function load() {
      setBusy(true);
      setError("");
      try {
        const result = id ? await getRun(id, signal) : await getRuns(signal);
        if (signal.aborted) return;
        setData(result.data);
        // Schedule the next check only after the previous response arrives.
        const rows = id ? [result.data] : result.data;
        if (rows.some(row => ["queued", "running", "retrying"].includes(row.status))) {
          timer = setTimeout(load, 2000);
        }
      } catch {
        if (!signal.aborted) setError("Unable to load run information. Refresh or check your sign-in.");
      } finally {
        if (!signal.aborted) setBusy(false);
      }
    }
    load();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [id, revision]);

  return { data, busy, error, refresh: () => setRevision(value => value + 1) };
}
