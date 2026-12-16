import api from "./api";

export const listCredentials = () => api.get("credentials/");
export const createCredential = data => api.post("credentials/", data);
export const editCredential = (id, data) => api.patch("credentials/" + id + "/", data);
export const deleteCredential = id => api.delete("credentials/" + id + "/");
