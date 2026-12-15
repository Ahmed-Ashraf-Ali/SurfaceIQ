import { createContext, useEffect, useLayoutEffect, useState } from "react";

export const ThemeContext = createContext(null);

const STORAGE_KEY = "surfaceiq-theme";

const VALID_THEMES = ["light", "dark", "system"];

function getSavedTheme() {
  try {
    const savedTheme = localStorage.getItem(STORAGE_KEY);

    return VALID_THEMES.includes(savedTheme) ? savedTheme : "system";
  } catch {
    return "system";
  }
}

function getSystemTheme() {
  return window.matchMedia("(prefers-color-scheme: dark)").matches
    ? "dark"
    : "light";
}

export function ThemeProvider({ children }) {
  const [theme, setTheme] = useState(getSavedTheme);

  const [systemTheme, setSystemTheme] = useState(getSystemTheme);

  const resolvedTheme = theme === "system" ? systemTheme : theme;

  useLayoutEffect(() => {
    const root = document.documentElement;

    root.dataset.theme = resolvedTheme;
    root.style.colorScheme = resolvedTheme;
  }, [resolvedTheme]);

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, theme);
    } catch {
      console.warn("Theme preference could not be saved.");
    }
  }, [theme]);

  useEffect(() => {
    const media = window.matchMedia("(prefers-color-scheme: dark)");

    function handleChange(event) {
      setSystemTheme(event.matches ? "dark" : "light");
    }

    media.addEventListener("change", handleChange);

    return () => {
      media.removeEventListener("change", handleChange);
    };
  }, []);

  function changeTheme(nextTheme) {
    if (VALID_THEMES.includes(nextTheme)) {
      setTheme(nextTheme);
    }
  }

  return (
    <ThemeContext.Provider
      value={{
        theme,
        resolvedTheme,
        changeTheme,
      }}
    >
      {children}
    </ThemeContext.Provider>
  );
}
