import axios from "axios";

const api = axios.create({
  baseURL:
    import.meta.env.VITE_API_URL ||
    "http://127.0.0.1:8000/api/",

  timeout: 15000,

  headers: {
    "Content-Type": "application/json",
  },
});

api.interceptors.request.use(
  (config) => {
    const token = sessionStorage.getItem(
      "automateflow_token"
    );

    if (token) {
      config.headers.Authorization = `Token ${token}`;
    }

    return config;
  },

  (error) => Promise.reject(error)
);

export default api;