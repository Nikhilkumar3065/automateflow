import api from "./api";

export const listRecords = collection => api.get("records/", { params: { collection } });
export const getRecord = id => api.get("records/" + id + "/");
