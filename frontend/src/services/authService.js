import api from "./api";

const authService = {
  async register(data) {
    const response = await api.post(
      "auth/register/",
      data
    );

    return response.data;
  },

  async login(data) {
    const response = await api.post(
      "auth/login/",
      data
    );

    return response.data;
  },

  async logout() {
    const response = await api.post(
      "auth/logout/"
    );

    return response.data;
  },

  async getCurrentUser() {
    const response = await api.get("auth/me/");

    return response.data;
  },

  saveToken(token) {
    sessionStorage.setItem(
      "automateflow_token",
      token
    );
  },

  getToken() {
    return sessionStorage.getItem(
      "automateflow_token"
    );
  },

  removeToken() {
    sessionStorage.removeItem(
      "automateflow_token"
    );
  },
};

export default authService;