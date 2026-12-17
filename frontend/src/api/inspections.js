import {
  API_BASE_URL,
  getAuthHeaders,
  notifyUnauthorized,
  resolveApiUrl,
} from "./client";

function mapInspectionErrorKey(status, detail = "", fallbackKey = "errors.inspectionFailed") {
  if (status === 401) {
    return "auth.sessionExpired";
  }

  if (status === 403) {
    return "auth.forbidden";
  }

  const normalized = detail.toLowerCase();

  if (status === 415) {
    if (normalized.includes("match its extension")) {
      return "errors.formatMismatch";
    }
    return "errors.unsupportedFormat";
  }

  if (status === 413) {
    return "errors.fileTooLarge";
  }

  if (status === 400) {
    if (normalized.includes("empty")) {
      return "errors.emptyFile";
    }
    return "errors.corruptedImage";
  }

  if (status === 503) {
    return "assistant.unavailable";
  }

  if (status === 500) {
    if (normalized.includes("uncertain")) {
      return "errors.saveUncertain";
    }
    if (normalized.includes("save")) {
      return "errors.saveFailed";
    }
  }

  return fallbackKey;
}

export class InspectionApiError extends Error {
  constructor(errorKey, status = null, detail = "") {
    super(detail || errorKey);
    this.name = "InspectionApiError";
    this.errorKey = errorKey;
    this.status = status;
    this.detail = detail;
  }
}

async function requestJson(
  path,
  { method = "GET", body, headers = {}, signal, fallbackErrorKey },
) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers: getAuthHeaders(headers),
      body,
      signal,
    });
  } catch (error) {
    if (error?.name === "AbortError") {
      throw error;
    }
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
    if (response.status === 401) {
      notifyUnauthorized();
    }
    const detail = typeof payload?.detail === "string" ? payload.detail : "";
    throw new InspectionApiError(
      mapInspectionErrorKey(response.status, detail, fallbackErrorKey),
      response.status,
      detail,
    );
  }

  return payload;
}

export async function inspectImage(file) {
  const formData = new FormData();
  formData.append("file", file);

  return requestJson("/inspect", {
    method: "POST",
    body: formData,
    fallbackErrorKey: "errors.inspectionFailed",
  });
}

export function getInspectionImageUrl(imagePath) {
  return resolveApiUrl(imagePath);
}

export async function fetchInspectionImageBlobUrl(imagePath, { signal } = {}) {
  const url = getInspectionImageUrl(imagePath);
  if (!url) {
    return "";
  }

  const response = await fetch(url, {
    headers: getAuthHeaders(),
    signal,
  });

  if (response.status === 401) {
    notifyUnauthorized();
    throw new InspectionApiError("auth.sessionExpired", 401, "");
  }

  if (!response.ok) {
    throw new InspectionApiError(
      response.status === 403 ? "auth.forbidden" : "errors.detailsLoadFailed",
      response.status,
      "",
    );
  }

  const blob = await response.blob();
  return URL.createObjectURL(blob);
}

export async function listInspections({
  skip = 0,
  limit = 50,
  signal,
} = {}) {
  return requestJson(
    `/inspections?skip=${encodeURIComponent(skip)}&limit=${encodeURIComponent(limit)}`,
    {
      signal,
      fallbackErrorKey: "errors.historyLoadFailed",
    },
  );
}

export async function getInspectionById(inspectionId, { signal } = {}) {
  return requestJson(
    `/inspections/${encodeURIComponent(inspectionId)}`,
    {
      signal,
      fallbackErrorKey: "errors.detailsLoadFailed",
    },
  );
}

export async function explainInspection(
  inspectionId,
  { language = "en", signal } = {},
) {
  return requestJson(
    `/inspections/${encodeURIComponent(inspectionId)}/explain`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ language }),
      signal,
      fallbackErrorKey: "assistant.unavailable",
    },
  );
}
