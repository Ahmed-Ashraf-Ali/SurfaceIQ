import { useTranslation } from "react-i18next";

const LANGUAGES = [
  {
    code: "en",
    label: "English",
    direction: "ltr",
  },
  {
    code: "ar",
    label: "العربية",
    direction: "rtl",
  },
];

function LanguageSwitcher() {
  const { t, i18n } = useTranslation();

  const currentLanguage = i18n.resolvedLanguage;

  async function handleLanguageChange(language) {
    if (language === currentLanguage) {
      return;
    }

    try {
      await i18n.changeLanguage(language);
    } catch (error) {
      console.error("Unable to change language.", error);
    }
  }

  return (
    <div
      className="language-switcher"
      role="group"
      aria-label={t("language.title")}
    >
      {LANGUAGES.map((language) => {
        const isActive = currentLanguage === language.code;

        return (
          <button
            key={language.code}
            type="button"
            lang={language.code}
            dir={language.direction}
            aria-pressed={isActive}
            className={isActive ? "language-option active" : "language-option"}
            onClick={() => handleLanguageChange(language.code)}
          >
            {language.label}
          </button>
        );
      })}
    </div>
  );
}

export default LanguageSwitcher;
