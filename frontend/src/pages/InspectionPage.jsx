import { useTranslation } from "react-i18next";
import { ScanLine } from "lucide-react";

export default function InspectionPage() {
  const { t } = useTranslation();

  return (
    <section className="route-page">
      <ScanLine size={48} className="route-icon" aria-hidden="true" />

      <h1>{t("navigation.newInspection")}</h1>

      <p>{t("pages.underDevelopment")}</p>
    </section>
  );
}
