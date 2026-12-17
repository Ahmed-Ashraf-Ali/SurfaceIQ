import { useTranslation } from "react-i18next";
import { Link } from "react-router-dom";
import { TriangleAlert } from "lucide-react";

export default function NotFoundPage() {
  const { t } = useTranslation();

  return (
    <section className="route-page">
      <TriangleAlert
        size={48}
        className="route-error-icon"
        aria-hidden="true"
      />

      <h1>404</h1>

      <h2>{t("pages.notFound")}</h2>

      <p>{t("pages.notFoundDescription")}</p>

      <Link to="/inspect" className="route-home-link">
        {t("pages.returnHome")}
      </Link>
    </section>
  );
}
