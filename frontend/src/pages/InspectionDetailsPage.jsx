import { useTranslation } from "react-i18next";
import { useParams } from "react-router-dom";
import { ScanLine } from "lucide-react";

import NotFoundPage from "./NotFoundPage";

export default function InspectionDetailsPage() {
  const { t } = useTranslation();

  const { inspectionId } = useParams();

  const isValidId =
    /^[1-9]\d*$/.test(inspectionId ?? "") &&
    Number.isSafeInteger(Number(inspectionId));

  if (!isValidId) {
    return <NotFoundPage />;
  }

  return (
    <section className="route-page">
      <ScanLine size={48} className="route-icon" aria-hidden="true" />

      <h1>{t("pages.inspectionDetails")}</h1>

      <p>
        {t("inspection.inspectionId")} <bdi dir="ltr">#{inspectionId}</bdi>
      </p>

      <p>{t("pages.underDevelopment")}</p>
    </section>
  );
}
