import { useState } from "react";

export default function useWorkflowRequest() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function run(action) {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await action();
    } catch (err) {
      const data = err.response?.data;
      setError(data?.errors?.join(" ") || data?.detail || data?.name?.[0] ||
        data?.description?.[0] || "Request failed. Check your connection and sign-in.");
    } finally {
      setBusy(false);
    }
  }

  return { busy, error, message, setMessage, setError, run };
}
