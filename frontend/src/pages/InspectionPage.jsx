import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { AlertCircle } from "lucide-react";

import ImageDropzone from "../components/inspection/ImageDropzone";
import InspectionCanvas from "../components/inspection/InspectionCanvas";
import InspectionSummary from "../components/inspection/InspectionSummary";
import SopAssistantCard from "../components/inspection/SopAssistantCard";
import { inspectImage, InspectionApiError } from "../api/inspections";
import { validateImageFile } from "../utils/imageValidation";

export default function InspectionPage() {
  const { t } = useTranslation();

  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [result, setResult] = useState(null);
  const [errorKey, setErrorKey] = useState("");
  const [highlightedIndex, setHighlightedIndex] = useState(null);

  useEffect(() => {
    if (!selectedFile) {
      setPreviewUrl("");
      return undefined;
    }

    const objectUrl = URL.createObjectURL(selectedFile);
    setPreviewUrl(objectUrl);

    return () => {
      URL.revokeObjectURL(objectUrl);
    };
  }, [selectedFile]);

  function handleSelectFile(file) {
    const validation = validateImageFile(file);
    if (!validation.valid) {
      setErrorKey(validation.errorKey);
      return;
    }

    setErrorKey("");
    setResult(null);
    setHighlightedIndex(null);
    setSelectedFile(file);
  }

  function handleRemoveFile() {
    setSelectedFile(null);
    setResult(null);
    setErrorKey("");
    setHighlightedIndex(null);
  }

  async function handleAnalyze() {
    if (!selectedFile || isAnalyzing) {
      return;
    }

    setIsAnalyzing(true);
    setErrorKey("");
    setHighlightedIndex(null);

    try {
      const response = await inspectImage(selectedFile);
      setResult(response);
    } catch (error) {
      if (error instanceof InspectionApiError) {
        setErrorKey(error.errorKey);
      } else {
        setErrorKey("errors.inspectionFailed");
      }
    } finally {
      setIsAnalyzing(false);
    }
  }

  return (
    <section className="mx-auto flex w-full max-w-6xl flex-col gap-5">
      <ImageDropzone
        file={selectedFile}
        isAnalyzing={isAnalyzing}
        onSelectFile={handleSelectFile}
        onRemoveFile={handleRemoveFile}
        onAnalyze={handleAnalyze}
      />

      {errorKey && (
        <div
          role="alert"
          className="flex items-center gap-3 rounded-xl border px-4 py-3 text-sm font-medium"
          style={{
            borderColor: "var(--danger)",
            backgroundColor: "var(--danger-background)",
            color: "var(--danger)",
          }}
        >
          <AlertCircle size={18} className="shrink-0" aria-hidden="true" />
          <span>{t(errorKey)}</span>
        </div>
      )}

      {previewUrl && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-[minmax(0,1.35fr)_minmax(300px,0.65fr)] lg:items-start">
          <InspectionCanvas
            imageUrl={previewUrl}
            altText={selectedFile?.name || t("inspection.originalImage")}
            imageWidth={result?.width}
            imageHeight={result?.height}
            detections={result?.detections || []}
            highlightedIndex={highlightedIndex}
            onHoverDetection={setHighlightedIndex}
          />

          <div className="flex flex-col gap-5">
            <InspectionSummary
              result={result}
              isAnalyzing={isAnalyzing}
              highlightedIndex={highlightedIndex}
              onHoverDetection={setHighlightedIndex}
            />

            {result?.inspection_id && (
              <SopAssistantCard inspectionId={result.inspection_id} />
            )}
          </div>
        </div>
      )}
    </section>
  );
}
