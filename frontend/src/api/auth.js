import {
  API_BASE_URL,
  getAuthHeaders,
  getAuthToken,
} from "./client";
import { InspectionApiError } from "./inspections";

export async function loginUser(username, password) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
  } catch (error) {
    throw new InspectionApiError(
      "errors.serverUnavailable",
      null,
      error?.message || "",
    );
  }

  let payload = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }

  if (!response.ok) {
    const detail = typeof payload?.detail === "string" ? payload.detail : "";
    if (response.status === 401) {
      throw new InspectionApiError("auth.invalidCredentials", 401, detail);
    }
    throw new InspectionApiError(
      "errors.serverUnavailable",
      response.status,
      detail,
    );
  }

  return payload;
}

export async function fetchCurrentUser({ signal } = {}) {
  const token = getAuthToken();
  if (!token) {
    return null;
  }

  const response = await fetch(`${API_BASE_URL}/auth/me`, {
    headers: getAuthHeaders(),
    signal,
  });

  if (response.status === 401) {
    return null;
  }

  if (!response.ok) {
    throw new InspectionApiError(
      "errors.serverUnavailable",
      response.status,
      "",
    );
  }

  return response.json();
}
