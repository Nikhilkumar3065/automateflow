import api from "./api";

const root = "workflows/";
const path = id => root + id + "/";
export const getWorkflows = () => api.get(root);
export const createWorkflow = data => api.post(root, data);
export const getWorkflow = id => api.get(path(id));
export const updateWorkflow = (id, data) => api.patch(path(id), data);
export const deleteWorkflow = id => api.delete(path(id));
export const getVersions = id => api.get(path(id) + "versions/");
export const getVersion = (id, version) => api.get(path(id) + "versions/" + version + "/");
export const saveVersion = (id, data) => api.post(path(id) + "versions/", data);
export const validateWorkflow = (id, data) => api.post(path(id) + "validate/", data);
export const activateWorkflow = (id, version_id) => api.post(path(id) + "activate/", { version_id });
export const deactivateWorkflow = id => api.post(path(id) + "deactivate/");
export const restoreVersion = (id, version_id) => api.post(path(id) + "undo/", { version_id });
