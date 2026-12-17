import { useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { Upload, ImagePlus, Trash2, ScanLine, Loader2 } from "lucide-react";

import { formatFileSize } from "../../utils/imageValidation";

export default function ImageDropzone({
  file,
  isAnalyzing,
  onSelectFile,
  onRemoveFile,
  onAnalyze,
}) {
  const { t } = useTranslation();
  const inputRef = useRef(null);
  const [isDragging, setIsDragging] = useState(false);

  function openFilePicker() {
    if (isAnalyzing) {
      return;
    }
    inputRef.current?.click();
  }

  function handleFileInputChange(event) {
    const selected = event.target.files?.[0];
    event.target.value = "";
    if (selected) {
      onSelectFile(selected);
    }
  }

  function handleDragOver(event) {
    event.preventDefault();
    if (!isAnalyzing) {
      setIsDragging(true);
    }
  }

  function handleDragLeave(event) {
    event.preventDefault();
    setIsDragging(false);
  }

  function handleDrop(event) {
    event.preventDefault();
    setIsDragging(false);
    if (isAnalyzing) {
      return;
    }
    const dropped = event.dataTransfer.files?.[0];
    if (dropped) {
      onSelectFile(dropped);
    }
  }

  return (
    <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-5 shadow-xs">
      <input
        ref={inputRef}
        type="file"
        accept=".bmp,.jpg,.jpeg,.png,image/bmp,image/jpeg,image/png"
        className="sr-only"
        onChange={handleFileInputChange}
        disabled={isAnalyzing}
      />

      {!file ? (
        <div
          role="button"
          tabIndex={0}
          onClick={openFilePicker}
          onKeyDown={(event) => {
            if (event.key === "Enter" || event.key === " ") {
              event.preventDefault();
              openFilePicker();
            }
          }}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-12 text-center transition-colors focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-[var(--primary)] ${
            isDragging
              ? "border-[var(--primary)] bg-[var(--background)]"
              : "border-[var(--border)] bg-[var(--background)]/60 hover:border-[var(--primary)]"
          }`}
        >
          <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-[var(--surface)] text-[var(--primary)] shadow-xs">
            <Upload size={26} aria-hidden="true" />
          </div>

          <h2 className="text-lg font-semibold text-[var(--text)]">
            {t("inspection.uploadTitle")}
          </h2>

          <p className="mt-1.5 max-w-md text-sm text-[var(--muted)]">
            {t("inspection.uploadDescription")}
          </p>

          <button
            type="button"
            onClick={(event) => {
              event.stopPropagation();
              openFilePicker();
            }}
            className="mt-5 inline-flex min-h-11 cursor-pointer items-center gap-2 rounded-xl bg-[#2563eb] px-5 py-2.5 text-sm font-medium text-white transition-colors hover:bg-[#1d4ed8] focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-[var(--primary)]"
          >
            <ImagePlus size={18} aria-hidden="true" />
            {t("inspection.browse")}
          </button>

          <div className="mt-4 flex flex-wrap items-center justify-center gap-x-4 gap-y-1 text-xs text-[var(--muted)]">
            <span>{t("inspection.supportedFormats")}</span>
            <span aria-hidden="true">•</span>
            <span>{t("inspection.maximumSize")}</span>
          </div>
        </div>
      ) : (
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-semibold text-[var(--text)]">
              <bdi dir="ltr">{file.name}</bdi>
            </p>
            <p className="mt-0.5 text-xs text-[var(--muted)]">
              <bdi dir="ltr">{formatFileSize(file.size)}</bdi>
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              onClick={openFilePicker}
              disabled={isAnalyzing}
              className="inline-flex min-h-10 cursor-pointer items-center gap-2 rounded-xl border border-[var(--border)] bg-[var(--background)] px-3.5 py-2 text-sm font-medium text-[var(--text)] transition-colors hover:border-[var(--primary)] disabled:cursor-not-allowed disabled:opacity-50"
            >
              <ImagePlus size={16} aria-hidden="true" />
              {t("inspection.replaceImage")}
            </button>

            <button
              type="button"
              onClick={onRemoveFile}
              disabled={isAnalyzing}
              className="inline-flex min-h-10 cursor-pointer items-center gap-2 rounded-xl border border-[var(--border)] bg-[var(--background)] px-3.5 py-2 text-sm font-medium text-[var(--danger)] transition-colors hover:bg-[var(--danger-background)] disabled:cursor-not-allowed disabled:opacity-50"
            >
              <Trash2 size={16} aria-hidden="true" />
              {t("inspection.removeImage")}
            </button>

            <button
              type="button"
              onClick={onAnalyze}
              disabled={isAnalyzing}
              className="inline-flex min-h-10 cursor-pointer items-center gap-2 rounded-xl bg-[#2563eb] px-5 py-2 text-sm font-semibold text-white transition-colors hover:bg-[#1d4ed8] disabled:cursor-not-allowed disabled:opacity-60"
            >
              {isAnalyzing ? (
                <Loader2 size={16} className="animate-spin" aria-hidden="true" />
              ) : (
                <ScanLine size={16} aria-hidden="true" />
              )}
              {isAnalyzing ? t("inspection.analyzing") : t("inspection.analyze")}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
