export const MAX_UPLOAD_BYTES = 10_000_000;

export const ALLOWED_EXTENSIONS = [".bmp", ".jpg", ".jpeg", ".png"];

/**
 * Validate an image File before uploading it to the inspection endpoint.
 * Mirrors backend rules in backend/app/services/image_validation.py.
 */
export function validateImageFile(file) {
  if (!file) {
    return { valid: false, errorKey: "errors.emptyFile" };
  }

  const name = file.name || "";
  const dotIndex = name.lastIndexOf(".");
  const extension = dotIndex >= 0 ? name.slice(dotIndex).toLowerCase() : "";

  if (!ALLOWED_EXTENSIONS.includes(extension)) {
    return { valid: false, errorKey: "errors.unsupportedFormat" };
  }

  if (file.size === 0) {
    return { valid: false, errorKey: "errors.emptyFile" };
  }

  if (file.size > MAX_UPLOAD_BYTES) {
    return { valid: false, errorKey: "errors.fileTooLarge" };
  }

  return { valid: true, errorKey: null };
}

export function formatFileSize(bytes) {
  if (!Number.isFinite(bytes) || bytes < 0) {
    return "0 B";
  }

  if (bytes < 1024) {
    return `${bytes} B`;
  }

  const kb = bytes / 1024;
  if (kb < 1024) {
    return `${kb.toFixed(1)} KB`;
  }

  return `${(kb / 1024).toFixed(2)} MB`;
}
