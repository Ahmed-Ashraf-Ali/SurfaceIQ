import ThemeSwitcher from "./components/common/ThemeSwitcher";
import { useTheme } from "./hooks/useTheme";

const messages = {
  en: {
    subtitle: "AI-Powered Visual Quality Inspection",
    status: "Frontend initialized successfully",
    theme: "Appearance",
    light: "Light",
    dark: "Dark",
    system: "System",
    activeTheme: "Active theme",
  },

  ar: {
    subtitle: "الفحص البصري للجودة بالذكاء الاصطناعي",
    status: "تم تشغيل الواجهة بنجاح",
    theme: "المظهر",
    light: "فاتح",
    dark: "داكن",
    system: "النظام",
    activeTheme: "المظهر الحالي",
  },
};

function App() {
  const language = "en";
  const t = messages[language];
  const { resolvedTheme } = useTheme();

  return (
    <main className="app">
      <section className="welcome-card">
        <div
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
            "
        >
          S
        </div>

        <h1>
          Surface<span>IQ</span>
        </h1>

        <p className="subtitle">{t.subtitle}</p>

        <div className="status">
          <span className="status-dot"></span>
          {t.status}
        </div>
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
            {t.theme}
          </p>

          <ThemeSwitcher labels={t} />

          <p
            className="
      mt-4 text-xs
      text-[var(--muted)]
    "
          >
            {t.activeTheme} — {t[resolvedTheme]}
          </p>
        </div>
      </section>
    </main>
  );
}

export default App;
