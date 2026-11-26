import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "";

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 185000,
});

export function extractApiError(error, fallback = "An unexpected error occurred.") {
  if (error?.response?.data?.detail) {
    const detail = error.response.data.detail;
    if (typeof detail === "string") {
      return detail;
    }
    if (Array.isArray(detail) && detail.length > 0) {
      return detail.map((item) => item.msg || JSON.stringify(item)).join("; ");
    }
  }
  if (error?.code === "ECONNABORTED") {
    return "Request timed out while waiting for the AI model. Please try again.";
  }
  if (error?.message) {
    return error.message;
  }
  return fallback;
}

export async function checkHealth() {
  const response = await apiClient.get("/api/health", { timeout: 8000 });
  return response.data;
}

export async function extractTasks(message) {
  const response = await apiClient.post("/api/tasks/extract", { message });
  return response.data;
}

export async function fetchTasks(params = {}) {
  const response = await apiClient.get("/api/tasks", { params });
  return response.data;
}

export async function fetchTaskById(taskId) {
  const response = await apiClient.get(`/api/tasks/${taskId}`);
  return response.data;
}

export async function updateTask(taskId, payload) {
  const response = await apiClient.put(`/api/tasks/${taskId}`, payload);
  return response.data;
}

export async function updateTaskStatus(taskId, status) {
  const response = await apiClient.patch(`/api/tasks/${taskId}/status`, { status });
  return response.data;
}

export async function deleteTask(taskId) {
  const response = await apiClient.delete(`/api/tasks/${taskId}`);
  return response.data;
}
