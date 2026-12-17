import { useTranslation } from "react-i18next";
import { Settings } from "lucide-react";

import ThemeSwitcher from "../components/common/ThemeSwitcher";
import LanguageSwitcher from "../components/common/LanguageSwitcher";

import { useTheme } from "../hooks/useTheme";

export default function SettingsPage() {
  const { t } = useTranslation();

  const { resolvedTheme } = useTheme();

  return (
    <section className="route-page">
      <Settings size={48} className="route-icon" aria-hidden="true" />

      <h1>{t("navigation.settings")}</h1>

      <div className="route-settings">
        <h2>{t("theme.title")}</h2>

        <ThemeSwitcher />

        <p>
          {t("theme.active")}
          {" — "}
          {t(`theme.${resolvedTheme}`)}
        </p>
      </div>

      <div className="route-settings">
        <h2>{t("language.title")}</h2>

        <LanguageSwitcher />
      </div>
    </section>
  );
}
