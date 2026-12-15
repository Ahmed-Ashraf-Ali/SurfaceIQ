import { useTranslation } from "react-i18next";

import ThemeSwitcher from "./components/common/ThemeSwitcher";
import LanguageSwitcher from "./components/common/LanguageSwitcher";

import { useTheme } from "./hooks/useTheme";

function App() {
  const { t } = useTranslation();

  const { resolvedTheme } = useTheme();

  return (
    <main className="app">
      <section className="welcome-card" aria-labelledby="app-title">
        <div
          aria-hidden="true"
          className="
            mx-auto mb-6
            flex h-16 w-16
            items-center justify-center
            rounded-2xl
            bg-blue-600
            text-3xl font-bold text-white
            shadow-lg shadow-blue-500/25
            transition-transform duration-300
            hover:scale-110
            motion-reduce:transition-none
          "
        >
          S
        </div>

        <h1 id="app-title" dir="ltr">
          Surface<span>IQ</span>
        </h1>

        <p className="subtitle">{t("app.subtitle")}</p>

        <div className="status">
          <span className="status-dot" aria-hidden="true" />

          {t("app.initialized")}
        </div>

        {/* Appearance settings */}

        <div
          className="
            mt-8 border-t
            border-[var(--border)]
            pt-6
          "
        >
          <p
            className="
              mb-4 text-sm font-medium
              text-[var(--muted)]
            "
          >
            {t("theme.title")}
          </p>

          <ThemeSwitcher />

          <p
            className="
              mt-4 text-xs
              text-[var(--muted)]
            "
          >
            {t("theme.active")}
            {" — "}
            {t(`theme.${resolvedTheme}`)}
          </p>
        </div>

        {/* Language settings */}

        <div
          className="
            mt-6 border-t
            border-[var(--border)]
            pt-6
          "
        >
          <p
            className="
              mb-4 text-sm font-medium
              text-[var(--muted)]
            "
          >
            {t("language.title")}
          </p>

          <LanguageSwitcher />
        </div>
      </section>
    </main>
  );
}

export default App;
