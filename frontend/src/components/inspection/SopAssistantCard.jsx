import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { Sparkles, Loader2, BookOpen, AlertCircle } from "lucide-react";

import { explainInspection, InspectionApiError } from "../../api/inspections";

export default function SopAssistantCard({ inspectionId }) {
  const { t, i18n } = useTranslation();
  const currentLanguage = i18n.resolvedLanguage === "ar" ? "ar" : "en";

  const [isLoading, setIsLoading] = useState(false);
  const [data, setData] = useState(null);
  const [errorKey, setErrorKey] = useState("");

  useEffect(() => {
    setData(null);
    setErrorKey("");
    setIsLoading(false);
  }, [inspectionId]);

  if (!inspectionId) {
    return null;
  }

  async function handleGenerate() {
    if (isLoading) {
      return;
    }

    setIsLoading(true);
    setErrorKey("");

    try {
      const response = await explainInspection(inspectionId, {
        language: currentLanguage,
      });
      setData(response);
    } catch (error) {
      if (error instanceof InspectionApiError) {
        setErrorKey(error.errorKey);
      } else {
        setErrorKey("assistant.unavailable");
      }
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <section
      className="flex flex-col gap-4 rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-5 shadow-xs"
      aria-live="polite"
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-[var(--text)]">
            {t("assistant.title")}
          </h2>
          <p className="mt-1 text-xs text-[var(--muted)]">
            {t("assistant.description")}
          </p>
        </div>
      </div>

      <button
        type="button"
        onClick={handleGenerate}
        disabled={isLoading}
        className="inline-flex min-h-10 cursor-pointer items-center justify-center gap-2 rounded-xl bg-[#2563eb] px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-[#1d4ed8] disabled:cursor-not-allowed disabled:opacity-60"
      >
        {isLoading ? (
          <Loader2 size={16} className="animate-spin" aria-hidden="true" />
        ) : (
          <Sparkles size={16} aria-hidden="true" />
        )}
        {isLoading ? t("assistant.generating") : t("assistant.generate")}
      </button>

      {errorKey && (
        <div
          role="alert"
          className="flex items-center gap-2.5 rounded-xl border px-3.5 py-2.5 text-xs font-medium"
          style={{
            borderColor: "var(--warning)",
            backgroundColor: "var(--warning-background)",
            color: "var(--warning)",
          }}
        >
          <AlertCircle size={16} className="shrink-0" aria-hidden="true" />
          <span>{t(errorKey)}</span>
        </div>
      )}

      {data && (
        <div className="flex flex-col gap-3">
          {!data.grounded ? (
            <p className="rounded-xl border border-[var(--border)] bg-[var(--background)] px-3.5 py-3 text-xs text-[var(--muted)]">
              {t("assistant.noEvidence")}
            </p>
          ) : (
            <>
              <div className="whitespace-pre-line rounded-xl border border-[var(--border)] bg-[var(--background)] p-3.5 text-sm leading-relaxed text-[var(--text)]">
                {data.explanation}
              </div>

              <p className="text-[11px] text-[var(--muted)]">
                {t("assistant.sampleNotice")}
                {data.model && (
                  <>
                    {" · "}
                    <bdi dir="ltr">{data.model}</bdi>
                  </>
                )}
              </p>

              {data.sources?.length > 0 && (
                <div className="flex flex-col gap-2">
                  <h3 className="flex items-center gap-1.5 text-xs font-semibold text-[var(--text)]">
                    <BookOpen size={14} aria-hidden="true" />
                    {t("assistant.sources")}
                  </h3>

                  <ul className="flex flex-col gap-2">
                    {data.sources.map((source, index) => (
                      <li
                        key={`${source.sop_id}-${index}`}
                        className="rounded-xl border border-[var(--border)] bg-[var(--background)]/70 p-3 text-xs"
                      >
                        <p className="font-semibold text-[var(--text)]">
                          <bdi dir="ltr">{source.sop_id}</bdi>
                          {" — "}
                          {source.title}
                        </p>
                        <p className="mt-1 text-[var(--muted)]">
                          {source.excerpt}
                        </p>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </>
          )}
        </div>
      )}
    </section>
  );
}
