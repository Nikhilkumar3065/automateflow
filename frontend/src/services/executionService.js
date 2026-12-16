import api from "./api";
export const testStep = (id, data) => api.post("workflows/" + id + "/test-step/", data, { timeout: 40000 });

export const runWorkflow = (id, input_data) => api.post("workflows/" + id + "/run/", { input_data });
export const getWebhookUrl = id => api.get("workflows/" + id + "/webhook-url/");
export const getSchedule = id => api.get("workflows/" + id + "/schedule/");
export const getRuns = signal => api.get("runs/", { signal });
export const getRun = (id, signal) => api.get("runs/" + id + "/", { signal });
export const retryRun = id => api.post("runs/" + id + "/retry/");
