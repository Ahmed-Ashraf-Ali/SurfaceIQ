export function formatInspectionDate(value, language = "en") {
  if (!value) {
    return "";
  }

  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) {
    return String(value);
  }

  return parsed.toLocaleString(language === "ar" ? "ar" : "en", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}
