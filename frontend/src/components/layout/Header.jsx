import { useTranslation } from "react-i18next";

import { Globe, Sun, Moon, Monitor, ChevronDown } from "lucide-react";

import { useTheme } from "../../hooks/useTheme";

import { usePageTitle } from "../../hooks/usePageTitle";

const themeIcons = {
  light: Sun,
  dark: Moon,
  system: Monitor,
};

export default function Header() {
  const { t, i18n } = useTranslation();

  const { theme, changeTheme } = useTheme();

  const pageTitle = usePageTitle();

  const currentLanguage = i18n.resolvedLanguage || "en";

  const ThemeIcon = themeIcons[theme] || Monitor;

  async function handleLanguageChange(event) {
    const language = event.target.value;

    try {
      await i18n.changeLanguage(language);
    } catch (error) {
      console.error("Unable to change language.", error);
    }
  }

  function handleThemeChange(event) {
    changeTheme(event.target.value);
  }

  return (
    <header className="dashboard-header">
      <div className="header-title-area">
        <p className="header-page-title">{pageTitle}</p>
      </div>

      <div className="header-actions">
        {/* Language selector */}

        <div className="header-control">
          <Globe size={19} strokeWidth={1.8} aria-hidden="true" />

          <span className="header-control-label" dir="ltr" aria-hidden="true">
            {currentLanguage.toUpperCase()}
          </span>

          <ChevronDown size={15} aria-hidden="true" />

          <select
            className="header-native-select"
            aria-label={t("language.title")}
            title={t("language.title")}
            value={currentLanguage}
            onChange={handleLanguageChange}
          >
            <option value="en" lang="en">
              English
            </option>

            <option value="ar" lang="ar">
              العربية
            </option>
          </select>
        </div>

        <div className="header-divider" aria-hidden="true" />

        {/* Appearance selector */}

        <div className="header-control">
          <ThemeIcon size={21} strokeWidth={1.8} aria-hidden="true" />

          <ChevronDown size={15} aria-hidden="true" />

          <select
            className="header-native-select"
            aria-label={t("theme.title")}
            title={t("theme.title")}
            value={theme}
            onChange={handleThemeChange}
          >
            <option value="light">{t("theme.light")}</option>

            <option value="dark">{t("theme.dark")}</option>

            <option value="system">{t("theme.system")}</option>
          </select>
        </div>
      </div>
    </header>
  );
}
