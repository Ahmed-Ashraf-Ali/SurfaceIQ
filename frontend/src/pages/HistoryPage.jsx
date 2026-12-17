import { useTranslation } from "react-i18next";
import { History } from "lucide-react";

export default function HistoryPage() {
  const { t } = useTranslation();

  return (
    <section className="route-page">
      <History size={48} className="route-icon" aria-hidden="true" />

      <h1>{t("navigation.history")}</h1>

      <p>{t("pages.underDevelopment")}</p>
    </section>
  );
}
