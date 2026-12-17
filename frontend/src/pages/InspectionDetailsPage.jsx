import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { AlertCircle, ArrowLeft, ArrowRight, ImageOff } from "lucide-react";

import NotFoundPage from "./NotFoundPage";
import InspectionCanvas from "../components/inspection/InspectionCanvas";
import InspectionSummary from "../components/inspection/InspectionSummary";
import SopAssistantCard from "../components/inspection/SopAssistantCard";
import { useAuthorizedImageUrl } from "../hooks/useAuthorizedImageUrl";
import {
  getInspectionById,
  InspectionApiError,
} from "../api/inspections";

export default function InspectionDetailsPage() {
  const { t, i18n } = useTranslation();
  const { inspectionId } = useParams();
  const isRTL = i18n.dir() === "rtl";
  const BackArrow = isRTL ? ArrowRight : ArrowLeft;

  const isValidId =
    /^[1-9]\d*$/.test(inspectionId ?? "") &&
    Number.isSafeInteger(Number(inspectionId));

  const [inspection, setInspection] = useState(null);
  const [isLoading, setIsLoading] = useState(isValidId);
  const [notFound, setNotFound] = useState(false);
  const [errorKey, setErrorKey] = useState("");
  const [highlightedIndex, setHighlightedIndex] = useState(null);
  const [reloadNonce, setReloadNonce] = useState(0);

  const loadInspection = useCallback(
    (signal) => {
      if (!isValidId) {
        return;
      }

      setIsLoading(true);
      setNotFound(false);
      setErrorKey("");

      getInspectionById(inspectionId, { signal })
        .then((data) => {
          setInspection(data);
        })
        .catch((error) => {
          if (error?.name === "AbortError") {
            return;
          }
          if (error instanceof InspectionApiError) {
            if (error.status === 404) {
              setNotFound(true);
            } else {
              setErrorKey(error.errorKey);
            }
          } else {
            setErrorKey("errors.detailsLoadFailed");
          }
        })
        .finally(() => {
          if (!signal?.aborted) {
            setIsLoading(false);
          }
        });
    },
    [inspectionId, isValidId],
  );

  useEffect(() => {
    if (!isValidId) {
      return undefined;
    }
    const controller = new AbortController();
    loadInspection(controller.signal);
    return () => controller.abort();
  }, [isValidId, loadInspection, reloadNonce]);

  const { blobUrl: imageUrl, failed: imageFailed } = useAuthorizedImageUrl(
    inspection?.image_url,
  );

  if (!isValidId) {
    return <NotFoundPage />;
  }

  return (
    <section className="mx-auto flex w-full max-w-6xl flex-col gap-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          to="/history"
          className="inline-flex min-h-10 items-center gap-2 rounded-xl border border-[var(--border)] bg-[var(--surface)] px-4 py-2 text-sm font-medium text-[var(--text)] transition-colors hover:border-[var(--primary)]"
        >
          <BackArrow size={16} aria-hidden="true" />
          {t("history.backToHistory")}
        </Link>

        <span className="text-sm font-semibold text-[var(--muted)]">
          {t("inspection.inspectionId")}{" "}
          <bdi dir="ltr" className="text-[var(--text)]">
            #{inspectionId}
          </bdi>
        </span>
      </div>

      {isLoading ? (
        <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-10 text-center text-sm text-[var(--muted)]">
          {t("common.loading")}
        </div>
      ) : notFound ? (
        <div className="flex flex-col items-center gap-3 rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-10 text-center">
          <AlertCircle size={32} className="text-[var(--warning)]" aria-hidden="true" />
          <p className="text-base font-semibold text-[var(--text)]">
            {t("history.notFound")}
          </p>
          <Link
            to="/history"
            className="mt-1 inline-flex min-h-10 items-center rounded-xl bg-[#2563eb] px-4 py-2 text-sm font-semibold text-white hover:bg-[#1d4ed8]"
          >
            {t("history.backToHistory")}
          </Link>
        </div>
      ) : errorKey ? (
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
      ) : inspection ? (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-[minmax(0,1.35fr)_minmax(300px,0.65fr)] lg:items-start">
          {imageUrl && !imageFailed ? (
            <InspectionCanvas
              imageUrl={imageUrl}
              altText={`${t("inspection.inspectionId")} #${inspection.inspection_id}`}
              imageWidth={inspection.width}
              imageHeight={inspection.height}
              detections={inspection.detections || []}
              highlightedIndex={highlightedIndex}
              onHoverDetection={setHighlightedIndex}
            />
          ) : (
            <div className="flex flex-col items-center justify-center gap-2 rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-12 text-center text-sm text-[var(--muted)]">
              <ImageOff size={28} aria-hidden="true" />
              <span>{t("history.imageUnavailable")}</span>
            </div>
          )}

          <div className="flex flex-col gap-5">
            <InspectionSummary
              result={inspection}
              showDetailsLink={false}
              highlightedIndex={highlightedIndex}
              onHoverDetection={setHighlightedIndex}
            />

            <SopAssistantCard inspectionId={inspection.inspection_id} />
          </div>
        </div>
      ) : null}
    </section>
  );
}
