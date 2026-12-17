export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

function mapInspectionErrorKey(status, detail = "") {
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

  if (status === 500) {
    if (normalized.includes("uncertain")) {
      return "errors.saveUncertain";
    }
    if (normalized.includes("save")) {
      return "errors.saveFailed";
    }
  }

  return "errors.inspectionFailed";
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

/**
 * Upload a single sheet-metal image to POST /inspect and return the saved result.
 */
export async function inspectImage(file) {
  const formData = new FormData();
  formData.append("file", file);

  let response;
  try {
    response = await fetch(`${API_BASE_URL}/inspect`, {
      method: "POST",
      body: formData,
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
    throw new InspectionApiError(
      mapInspectionErrorKey(response.status, detail),
      response.status,
      detail,
    );
  }

  return payload;
}

export function getInspectionImageUrl(imagePath) {
  if (!imagePath) {
    return "";
  }
  if (/^https?:\/\//i.test(imagePath)) {
    return imagePath;
  }
  const normalized = imagePath.startsWith("/") ? imagePath : `/${imagePath}`;
  return `${API_BASE_URL}${normalized}`;
}

export async function listInspections({
  skip = 0,
  limit = 50,
  signal,
} = {}) {
  let response;
  try {
    response = await fetch(
      `${API_BASE_URL}/inspections?skip=${encodeURIComponent(skip)}&limit=${encodeURIComponent(limit)}`,
      { signal },
    );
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
    const detail = typeof payload?.detail === "string" ? payload.detail : "";
    throw new InspectionApiError(
      "errors.historyLoadFailed",
      response.status,
      detail,
    );
  }

  return payload;
}

export async function getInspectionById(inspectionId, { signal } = {}) {
  let response;
  try {
    response = await fetch(
      `${API_BASE_URL}/inspections/${encodeURIComponent(inspectionId)}`,
      { signal },
    );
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
    const detail = typeof payload?.detail === "string" ? payload.detail : "";
    throw new InspectionApiError(
      "errors.detailsLoadFailed",
      response.status,
      detail,
    );
  }

  return payload;
}
