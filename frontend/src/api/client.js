import axios from "axios";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE || "/api",
  headers: { "Content-Type": "application/json" },
});

export const listTasks = (params) => api.get("/tasks/", { params }).then((r) => r.data);
export const getTask = (id) => api.get(`/tasks/${id}/`).then((r) => r.data);
export const createTask = (body) => api.post("/tasks/", body).then((r) => r.data);
export const runTask = (id) => api.post(`/tasks/${id}/run/`).then((r) => r.data);
export const getComparison = (id) => api.get(`/tasks/${id}/comparison/`).then((r) => r.data);
export const rateResponse = (id, body) =>
  api.post(`/responses/${id}/rate/`, body).then((r) => r.data);
export const getLeaderboard = (params) =>
  api.get("/leaderboard/", { params }).then((r) => r.data);
export const getHeadToHead = (params) =>
  api.get("/head-to-head/", { params }).then((r) => r.data);
export const getAgreement = () =>
  api.get("/stats/inter-rater-agreement/").then((r) => r.data);
export const getModels = () => api.get("/models/").then((r) => r.data);

export default api;
