import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { CheckCircle2, AlertTriangle, Clock, ArrowUpRight, ArrowUpLeft } from "lucide-react";

import { formatInspectionDate } from "../../utils/formatters";

const LABEL_BADGE_COLORS = {
  scratch: "var(--scratch)",
  dent: "var(--dent)",
};

export default function InspectionSummary({
  result,
  isAnalyzing = false,
  showDetailsLink = true,
  highlightedIndex,
  onHoverDetection,
}) {
  const { t, i18n } = useTranslation();
  const isRTL = i18n.dir() === "rtl";
  const DetailsArrow = isRTL ? ArrowUpLeft : ArrowUpRight;

  if (!result) {
    return (
      <aside className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-5 shadow-xs">
        <h2 className="text-base font-semibold text-[var(--text)]">
          {t("inspection.results")}
        </h2>

        <div className="mt-4 flex items-center gap-3 rounded-xl border border-[var(--border)] bg-[var(--background)] p-4">
          <Clock size={20} className="shrink-0 text-[var(--muted)]" aria-hidden="true" />
          <p className="text-sm font-medium text-[var(--muted)]">
            {isAnalyzing ? t("inspection.analyzing") : t("verdict.pending")}
          </p>
        </div>
      </aside>
    );
  }

  const isPass = result.verdict === "PASS";
  const detections = result.detections || [];

  return (
    <aside
      className="flex flex-col gap-5 rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-5 shadow-xs"
      aria-live="polite"
    >
      <div className="flex items-center justify-between gap-3">
        <h2 className="text-base font-semibold text-[var(--text)]">
          {t("inspection.results")}
        </h2>

        {showDetailsLink && result.inspection_id && (
          <Link
            to={`/history/${result.inspection_id}`}
            className="inline-flex items-center gap-1 text-xs font-semibold text-[var(--primary)] hover:underline"
          >
            {t("common.viewDetails")}
            <DetailsArrow size={14} aria-hidden="true" />
          </Link>
        )}
      </div>

      {/* Verdict banner */}
      <div
        className="flex items-center gap-3 rounded-xl px-4 py-3.5"
        style={{
          backgroundColor: isPass
            ? "var(--success-background)"
            : "var(--danger-background)",
          color: isPass ? "var(--success)" : "var(--danger)",
        }}
      >
        {isPass ? (
          <CheckCircle2 size={22} className="shrink-0" aria-hidden="true" />
        ) : (
          <AlertTriangle size={22} className="shrink-0" aria-hidden="true" />
        )}
        <span className="text-base font-bold tracking-wide">
          {isPass ? t("verdict.pass") : t("verdict.defectFound")}
        </span>
      </div>

      {/* Metadata grid */}
      <dl className="grid grid-cols-2 gap-3 text-sm">
        <div className="rounded-xl border border-[var(--border)] bg-[var(--background)] p-3">
          <dt className="text-xs text-[var(--muted)]">
            {t("inspection.inspectionId")}
          </dt>
          <dd className="mt-1 font-semibold text-[var(--text)]">
            <bdi dir="ltr">#{result.inspection_id}</bdi>
          </dd>
        </div>

        <div className="rounded-xl border border-[var(--border)] bg-[var(--background)] p-3">
          <dt className="text-xs text-[var(--muted)]">
            {t("inspection.defectCount")}
          </dt>
          <dd className="mt-1 font-semibold text-[var(--text)]">
            <bdi dir="ltr">{result.defect_count}</bdi>
          </dd>
        </div>

        <div className="col-span-2 rounded-xl border border-[var(--border)] bg-[var(--background)] p-3">
          <dt className="text-xs text-[var(--muted)]">
            {t("inspection.resolution")}
          </dt>
          <dd className="mt-1 font-semibold text-[var(--text)]">
            <bdi dir="ltr">
              {result.width} × {result.height} px
            </bdi>
          </dd>
        </div>

        {result.model_version && (
          <div className="col-span-2 rounded-xl border border-[var(--border)] bg-[var(--background)] p-3">
            <dt className="text-xs text-[var(--muted)]">
              {t("inspection.modelVersion")}
            </dt>
            <dd className="mt-1 font-semibold text-[var(--text)]">
              <bdi dir="ltr">{result.model_version}</bdi>
            </dd>
          </div>
        )}

        {result.created_at && (
          <div className="col-span-2 rounded-xl border border-[var(--border)] bg-[var(--background)] p-3">
            <dt className="text-xs text-[var(--muted)]">
              {t("inspection.inspectionDate")}
            </dt>
            <dd className="mt-1 font-semibold text-[var(--text)]">
              {formatInspectionDate(result.created_at, i18n.resolvedLanguage)}
            </dd>
          </div>
        )}
      </dl>

      {/* Detections list */}
      <div>
        <h3 className="mb-2.5 text-sm font-semibold text-[var(--text)]">
          {t("inspection.detectedDefects")}
        </h3>

        {detections.length === 0 ? (
          <p className="rounded-xl border border-[var(--border)] bg-[var(--background)] px-4 py-3 text-sm text-[var(--muted)]">
            {t("verdict.noDefects")}
          </p>
        ) : (
          <ul className="flex flex-col gap-2">
            {detections.map((detection, index) => {
              const color = LABEL_BADGE_COLORS[detection.label] || "var(--primary)";
              const isHighlighted = highlightedIndex === index;

              return (
                <li
                  key={`${detection.label}-${index}`}
                  onMouseEnter={() => onHoverDetection?.(index)}
                  onMouseLeave={() => onHoverDetection?.(null)}
                  className={`flex items-center justify-between gap-3 rounded-xl border px-3.5 py-2.5 text-sm transition-colors ${
                    isHighlighted
                      ? "border-[var(--primary)] bg-[var(--background)]"
                      : "border-[var(--border)] bg-[var(--background)]/60"
                  }`}
                >
                  <div className="flex items-center gap-2.5">
                    <span
                      className="h-3 w-3 shrink-0 rounded-full"
                      style={{ backgroundColor: color }}
                      aria-hidden="true"
                    />
                    <span className="font-medium text-[var(--text)]">
                      {t(`defects.${detection.label}`, detection.label)}
                    </span>
                  </div>

                  <span className="text-xs font-semibold text-[var(--muted)]">
                    {t("inspection.confidence")}:{" "}
                    <bdi dir="ltr" className="text-[var(--text)]">
                      {(detection.score * 100).toFixed(1)}%
                    </bdi>
                  </span>
                </li>
              );
            })}
          </ul>
        )}
      </div>
    </aside>
  );
}
