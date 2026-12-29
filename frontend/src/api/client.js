import axios from "axios";

export const ACCESS_KEY = "docuflow.access";
export const REFRESH_KEY = "docuflow.refresh";
const baseURL = import.meta.env.VITE_API_URL || "/api";

const api = axios.create({ baseURL });

api.interceptors.request.use((config) => {
  const access = localStorage.getItem(ACCESS_KEY);
  if (access) {
    config.headers.Authorization = `Bearer ${access}`;
  }
  return config;
});

let refreshing = null;

function clearSession() {
  localStorage.removeItem(ACCESS_KEY);
  localStorage.removeItem(REFRESH_KEY);
  window.dispatchEvent(new Event("docuflow:logout"));
}

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    const status = error.response?.status;
    const isTokenCall = original?.url?.includes("/token/");
    if (status === 401 && original && !original._retry && !isTokenCall) {
      const refresh = localStorage.getItem(REFRESH_KEY);
      if (!refresh) {
        clearSession();
        return Promise.reject(error);
      }
      original._retry = true;
      try {
        refreshing =
          refreshing ||
          axios.post(`${baseURL}/token/refresh/`, { refresh }).then((response) => {
            const data = response.data;
            localStorage.setItem(ACCESS_KEY, data.access);
            if (data.refresh) {
              localStorage.setItem(REFRESH_KEY, data.refresh);
            }
            return data;
          });
        const data = await refreshing;
        original.headers = original.headers || {};
        original.headers.Authorization = `Bearer ${data.access}`;
        return api(original);
      } catch (refreshError) {
        clearSession();
        return Promise.reject(refreshError);
      } finally {
        refreshing = null;
      }
    }
    return Promise.reject(error);
  }
);

export function getErrorMessage(error) {
  const data = error?.response?.data;
  if (!data) {
    return error?.message || "Something went wrong.";
  }
  if (typeof data === "string") {
    return data;
  }
  if (data.detail) {
    return data.detail;
  }
  const [field, messages] = Object.entries(data)[0] || [];
  if (!field) {
    return "Request failed.";
  }
  const text = Array.isArray(messages) ? messages.join(" ") : String(messages);
  return `${field}: ${text}`;
}

export default api;
