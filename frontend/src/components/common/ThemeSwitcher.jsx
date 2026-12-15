import { useTranslation } from "react-i18next";
import { useTheme } from "../../hooks/useTheme";

const options = ["light", "dark", "system"];

export default function ThemeSwitcher() {
  const { t } = useTranslation();
  const { theme, changeTheme } = useTheme();

  return (
    <div
      role="group"
      aria-label={t("theme.title")}
      className="
        inline-flex gap-1 rounded-xl
        border border-[var(--border)]
        bg-[var(--background)]
        p-1
      "
    >
      {options.map((option) => {
        const isActive = theme === option;

        return (
          <button
            key={option}
            type="button"
            aria-pressed={isActive}
            onClick={() => changeTheme(option)}
            className={`
              min-h-11
              cursor-pointer rounded-lg
              px-3 sm:px-4 py-2
              text-sm font-medium
              transition-colors duration-200
              focus-visible:outline-2
              focus-visible:outline-blue-500
              ${
                isActive
                  ? "bg-blue-600 text-white shadow-sm"
                  : "text-[var(--muted)] hover:bg-[var(--surface)]"
              }
            `}
          >
            {t(`theme.${option}`)}
          </button>
        );
      })}
    </div>
  );
}
