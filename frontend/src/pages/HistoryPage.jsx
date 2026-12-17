import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import {
  AlertCircle,
  CheckCircle2,
  AlertTriangle,
  History as HistoryIcon,
  RefreshCw,
  ScanLine,
  ArrowUpRight,
  ArrowUpLeft,
  ImageOff,
} from "lucide-react";

import {
  getInspectionImageUrl,
  InspectionApiError,
  listInspections,
} from "../api/inspections";
import { formatInspectionDate } from "../utils/formatters";

const VERDICT_FILTERS = ["ALL", "PASS", "DEFECT FOUND"];

export default function HistoryPage() {
  const { t, i18n } = useTranslation();
  const isRTL = i18n.dir() === "rtl";
  const DetailsArrow = isRTL ? ArrowUpLeft : ArrowUpRight;

  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [filter, setFilter] = useState("ALL");
  const [isLoading, setIsLoading] = useState(true);
  const [errorKey, setErrorKey] = useState("");
  const [reloadNonce, setReloadNonce] = useState(0);

  const loadHistory = useCallback((signal) => {
    setIsLoading(true);
    setErrorKey("");

    return listInspections({ skip: 0, limit: 50, signal })
      .then((data) => {
        setItems(data.items || []);
        setTotal(data.total ?? 0);
      })
      .catch((error) => {
        if (error?.name === "AbortError") {
          return;
        }
        if (error instanceof InspectionApiError) {
          setErrorKey(error.errorKey);
        } else {
          setErrorKey("errors.historyLoadFailed");
        }
      })
      .finally(() => {
        if (!signal?.aborted) {
          setIsLoading(false);
        }
      });
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    loadHistory(controller.signal);
    return () => controller.abort();
  }, [loadHistory, reloadNonce]);

  const filteredItems =
    filter === "ALL"
      ? items
      : items.filter((item) => item.verdict === filter);

  return (
    <section className="mx-auto flex w-full max-w-6xl flex-col gap-5">
      {/* Header / Filter bar */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-[var(--border)] bg-[var(--surface)] px-5 py-4 shadow-xs">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[var(--background)] text-[var(--primary)]">
            <HistoryIcon size={20} aria-hidden="true" />
          </div>
          <div>
            <h2 className="text-base font-semibold text-[var(--text)]">
              {t("navigation.history")}
            </h2>
            <p className="text-xs text-[var(--muted)]">
              {t("history.totalRecords")}:{" "}
              <bdi dir="ltr" className="font-semibold text-[var(--text)]">
                {total}
              </bdi>
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div
            role="group"
            aria-label={t("navigation.history")}
            className="inline-flex gap-1 rounded-xl border border-[var(--border)] bg-[var(--background)] p-1"
          >
            {VERDICT_FILTERS.map((option) => {
              const isActive = filter === option;
              const label =
                option === "ALL"
                  ? t("history.filterAll")
                  : option === "PASS"
                    ? t("verdict.pass")
                    : t("verdict.defectFound");

              return (
                <button
                  key={option}
                  type="button"
                  aria-pressed={isActive}
                  onClick={() => setFilter(option)}
                  className={`min-h-9 cursor-pointer rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors ${
                    isActive
                      ? "bg-[#2563eb] text-white"
                      : "text-[var(--muted)] hover:bg-[var(--surface)] hover:text-[var(--text)]"
                  }`}
                >
                  {label}
                </button>
              );
            })}
          </div>

          <button
            type="button"
            onClick={() => setReloadNonce((n) => n + 1)}
            disabled={isLoading}
            className="inline-flex min-h-10 cursor-pointer items-center gap-2 rounded-xl border border-[var(--border)] bg-[var(--background)] px-3.5 py-2 text-xs font-semibold text-[var(--text)] transition-colors hover:border-[var(--primary)] disabled:opacity-50"
          >
            <RefreshCw
              size={14}
              className={isLoading ? "animate-spin" : ""}
              aria-hidden="true"
            />
            {t("common.retry")}
          </button>
        </div>
      </div>

      {errorKey && (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-3 rounded-xl border px-4 py-3 text-sm font-medium"
          style={{
            borderColor: "var(--danger)",
            backgroundColor: "var(--danger-background)",
            color: "var(--danger)",
          }}
        >
          <div className="flex items-center gap-2.5">
            <AlertCircle size={18} className="shrink-0" aria-hidden="true" />
            <span>{t(errorKey)}</span>
          </div>
          <button
            type="button"
            onClick={() => setReloadNonce((n) => n + 1)}
            className="cursor-pointer rounded-lg border border-current px-3 py-1 text-xs font-semibold"
          >
            {t("common.retry")}
          </button>
        </div>
      )}

      {isLoading ? (
        <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-10 text-center text-sm text-[var(--muted)]">
          {t("common.loading")}
        </div>
      ) : !errorKey && filteredItems.length === 0 ? (
        <div className="flex flex-col items-center justify-center gap-3 rounded-2xl border border-[var(--border)] bg-[var(--surface)] px-6 py-12 text-center">
          <HistoryIcon size={36} className="text-[var(--muted)]" aria-hidden="true" />
          <h3 className="text-lg font-semibold text-[var(--text)]">
            {items.length === 0 ? t("history.emptyTitle") : t("common.noData")}
          </h3>
          {items.length === 0 && (
            <>
              <p className="max-w-md text-sm text-[var(--muted)]">
                {t("history.emptyDescription")}
              </p>
              <Link
                to="/inspect"
                className="mt-2 inline-flex min-h-10 items-center gap-2 rounded-xl bg-[#2563eb] px-4 py-2 text-sm font-semibold text-white hover:bg-[#1d4ed8]"
              >
                <ScanLine size={16} aria-hidden="true" />
                {t("history.startFirst")}
              </Link>
            </>
          )}
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {filteredItems.map((item) => {
            const isPass = item.verdict === "PASS";
            const thumbUrl = getInspectionImageUrl(item.image_url);

            return (
              <article
                key={item.inspection_id}
                className="flex gap-4 rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-4 shadow-xs transition-colors hover:border-[var(--primary)]"
              >
                <div className="flex h-24 w-28 shrink-0 items-center justify-center overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--background)]">
                  {thumbUrl ? (
                    <img
                      src={thumbUrl}
                      alt={`${t("inspection.inspectionId")} #${item.inspection_id}`}
                      loading="lazy"
                      className="h-full w-full object-cover"
                    />
                  ) : (
                    <ImageOff
                      size={22}
                      className="text-[var(--muted)]"
                      aria-hidden="true"
                    />
                  )}
                </div>

                <div className="flex min-w-0 flex-1 flex-col justify-between gap-2">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <p className="text-sm font-bold text-[var(--text)]">
                        {t("inspection.inspectionId")}{" "}
                        <bdi dir="ltr">#{item.inspection_id}</bdi>
                      </p>
                      <p className="mt-0.5 text-xs text-[var(--muted)]">
                        {formatInspectionDate(
                          item.created_at,
                          i18n.resolvedLanguage,
                        )}
                      </p>
                    </div>

                    <span
                      className="inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-bold"
                      style={{
                        backgroundColor: isPass
                          ? "var(--success-background)"
                          : "var(--danger-background)",
                        color: isPass ? "var(--success)" : "var(--danger)",
                      }}
                    >
                      {isPass ? (
                        <CheckCircle2 size={13} aria-hidden="true" />
                      ) : (
                        <AlertTriangle size={13} aria-hidden="true" />
                      )}
                      {isPass ? t("verdict.pass") : t("verdict.defectFound")}
                    </span>
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[var(--muted)]">
                    <span>
                      {t("inspection.defectCount")}:{" "}
                      <bdi dir="ltr" className="font-semibold text-[var(--text)]">
                        {item.defect_count}
                      </bdi>
                      {" · "}
                      <bdi dir="ltr">
                        {item.width}×{item.height}
                      </bdi>
                    </span>

                    <Link
                      to={`/history/${item.inspection_id}`}
                      className="inline-flex items-center gap-1 font-semibold text-[var(--primary)] hover:underline"
                    >
                      {t("common.viewDetails")}
                      <DetailsArrow size={14} aria-hidden="true" />
                    </Link>
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}
