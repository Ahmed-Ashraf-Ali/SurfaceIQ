import i18n from "i18next";
import { initReactI18next } from "react-i18next";

import en from "./locales/en.json";
import ar from "./locales/ar.json";

const LANGUAGE_STORAGE_KEY = "surfaceiq-language";

const DEFAULT_LANGUAGE = "en";

const SUPPORTED_LANGUAGES = ["en", "ar"];

function getInitialLanguage() {
  try {
    const savedLanguage = localStorage.getItem(LANGUAGE_STORAGE_KEY);

    if (SUPPORTED_LANGUAGES.includes(savedLanguage)) {
      return savedLanguage;
    }
  } catch {
    console.warn("Unable to read language preference.");
  }

  return DEFAULT_LANGUAGE;
}

function applyLanguage(language) {
  const selectedLanguage = SUPPORTED_LANGUAGES.includes(language)
    ? language
    : DEFAULT_LANGUAGE;

  document.documentElement.lang = selectedLanguage;

  document.documentElement.dir = i18n.dir(selectedLanguage);

  try {
    localStorage.setItem(LANGUAGE_STORAGE_KEY, selectedLanguage);
  } catch {
    console.warn("Unable to save language preference.");
  }
}

i18n.on("languageChanged", applyLanguage);

i18n.use(initReactI18next).init({
  resources: {
    en: {
      translation: en,
    },
    ar: {
      translation: ar,
    },
  },

  lng: getInitialLanguage(),

  fallbackLng: DEFAULT_LANGUAGE,

  supportedLngs: SUPPORTED_LANGUAGES,

  interpolation: {
    escapeValue: false,
  },
});

export default i18n;
