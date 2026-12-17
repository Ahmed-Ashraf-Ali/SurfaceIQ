import { useState } from "react";
import { useTranslation } from "react-i18next";
import { Eye, EyeOff } from "lucide-react";

const LABEL_COLORS = {
  scratch: "var(--scratch)",
  dent: "var(--dent)",
};

export default function InspectionCanvas({
  imageUrl,
  altText,
  imageWidth,
  imageHeight,
  detections = [],
  highlightedIndex = null,
  onHoverDetection,
}) {
  const { t } = useTranslation();
  const [showBoxes, setShowBoxes] = useState(true);
  const [naturalSize, setNaturalSize] = useState({ width: 0, height: 0 });

  const viewWidth = imageWidth || naturalSize.width;
  const viewHeight = imageHeight || naturalSize.height;
  const hasOverlay = showBoxes && detections.length > 0 && viewWidth > 0 && viewHeight > 0;
  const strokeWidth = viewWidth > 0 ? Math.max(2, viewWidth * 0.004) : 3;
  const fontSize = viewWidth > 0 ? Math.max(13, Math.round(viewWidth * 0.02)) : 16;

  return (
    <div className="rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-5 shadow-xs">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-base font-semibold text-[var(--text)]">
          {t("inspection.originalImage")}
        </h2>

        {detections.length > 0 && (
          <button
            type="button"
            aria-pressed={showBoxes}
            onClick={() => setShowBoxes((prev) => !prev)}
            className="inline-flex min-h-9 cursor-pointer items-center gap-2 rounded-lg border border-[var(--border)] bg-[var(--background)] px-3 py-1.5 text-xs font-medium text-[var(--text)] transition-colors hover:border-[var(--primary)]"
          >
            {showBoxes ? (
              <Eye size={15} aria-hidden="true" />
            ) : (
              <EyeOff size={15} aria-hidden="true" />
            )}
            {t("inspection.showBoxes")}
          </button>
        )}
      </div>

      <div className="flex justify-center overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--background)] p-2">
        <div className="relative inline-block max-w-full" dir="ltr">
          <img
            src={imageUrl}
            alt={altText}
            onLoad={(event) => {
              setNaturalSize({
                width: event.currentTarget.naturalWidth,
                height: event.currentTarget.naturalHeight,
              });
            }}
            className="block max-h-[540px] w-auto max-w-full rounded-lg object-contain"
          />

          {hasOverlay && (
            <svg
              viewBox={`0 0 ${viewWidth} ${viewHeight}`}
              className="pointer-events-none absolute inset-0 h-full w-full"
              aria-hidden="true"
            >
              {detections.map((detection, index) => {
                const [x1, y1, x2, y2] = detection.bbox_xyxy;
                const boxWidth = Math.max(1, x2 - x1);
                const boxHeight = Math.max(1, y2 - y1);
                const color = LABEL_COLORS[detection.label] || "var(--primary)";
                const isHighlighted = highlightedIndex === index;
                const labelText = `${t(`defects.${detection.label}`, detection.label)} ${Math.round(detection.score * 100)}%`;
                const badgeHeight = fontSize * 1.45;
                const badgeWidth = Math.max(
                  badgeHeight * 2.5,
                  labelText.length * fontSize * 0.58 + fontSize * 0.9,
                );
                const badgeY = y1 >= badgeHeight + 4 ? y1 - badgeHeight - 2 : y1 + 2;
                const badgeX = Math.min(
                  Math.max(0, x1),
                  Math.max(0, viewWidth - badgeWidth),
                );

                return (
                  <g
                    key={`${detection.label}-${index}`}
                    onMouseEnter={() => onHoverDetection?.(index)}
                    onMouseLeave={() => onHoverDetection?.(null)}
                    className="pointer-events-auto"
                  >
                    <rect
                      x={x1}
                      y={y1}
                      width={boxWidth}
                      height={boxHeight}
                      fill={isHighlighted ? color : "transparent"}
                      fillOpacity={isHighlighted ? 0.16 : 0}
                      stroke={color}
                      strokeWidth={isHighlighted ? strokeWidth * 1.6 : strokeWidth}
                      rx={strokeWidth}
                    />
                    <rect
                      x={badgeX}
                      y={badgeY}
                      width={badgeWidth}
                      height={badgeHeight}
                      fill={color}
                      rx={strokeWidth}
                    />
                    <text
                      x={badgeX + fontSize * 0.45}
                      y={badgeY + badgeHeight * 0.72}
                      fill="#ffffff"
                      fontSize={fontSize}
                      fontWeight="700"
                      fontFamily="Segoe UI, Arial, sans-serif"
                    >
                      {labelText}
                    </text>
                  </g>
                );
              })}
            </svg>
          )}
        </div>
      </div>
    </div>
  );
}
