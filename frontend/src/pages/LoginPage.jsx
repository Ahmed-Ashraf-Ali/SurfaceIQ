import { useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { AlertCircle, LogIn, Loader2, ShieldCheck } from "lucide-react";

import { useAuth } from "../hooks/useAuth";
import { InspectionApiError } from "../api/inspections";
import LanguageSwitcher from "../components/common/LanguageSwitcher";
import ThemeSwitcher from "../components/common/ThemeSwitcher";

const DEMO_ACCOUNTS = [
  { username: "inspector1", roleKey: "auth.inspector", scopeKey: "auth.scopeInspector" },
  { username: "inspector2", roleKey: "auth.inspector", scopeKey: "auth.scopeInspector" },
  { username: "supervisor1", roleKey: "auth.supervisor", scopeKey: "auth.scopeSupervisor" },
];

export default function LoginPage() {
  const { t } = useTranslation();
  const { authStatus, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorKey, setErrorKey] = useState("");

  if (authStatus === "authenticated") {
    const redirectTo = location.state?.from || "/inspect";
    return <Navigate to={redirectTo} replace />;
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (!username.trim() || !password || isSubmitting) {
      return;
    }

    setIsSubmitting(true);
    setErrorKey("");

    try {
      await login(username.trim(), password);
      const redirectTo = location.state?.from || "/inspect";
      navigate(redirectTo, { replace: true });
    } catch (error) {
      if (error instanceof InspectionApiError) {
        setErrorKey(error.errorKey);
      } else {
        setErrorKey("errors.serverUnavailable");
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-dvh flex-col items-center justify-center bg-[var(--background)] px-4 py-8 text-[var(--text)]">
      <div className="w-full max-w-md rounded-2xl border border-[var(--border)] bg-[var(--surface)] p-6 shadow-sm sm:p-8">
        <div className="mb-6 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3" dir="ltr">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#2563eb] text-lg font-bold text-white">
              S
            </div>
            <span className="text-xl font-bold tracking-tight">
              Surface<span className="text-[var(--primary)]">IQ</span>
            </span>
          </div>
          <LanguageSwitcher />
        </div>

        <h1 className="text-2xl font-bold tracking-normal text-[var(--text)]">
          {t("auth.title")}
        </h1>
        <p className="mt-1.5 text-sm text-[var(--muted)]">
          {t("auth.subtitle")}
        </p>

        {errorKey && (
          <div
            role="alert"
            className="mt-4 flex items-center gap-2.5 rounded-xl border px-3.5 py-2.5 text-sm font-medium"
            style={{
              borderColor: "var(--danger)",
              backgroundColor: "var(--danger-background)",
              color: "var(--danger)",
            }}
          >
            <AlertCircle size={17} className="shrink-0" aria-hidden="true" />
            <span>{t(errorKey)}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-5 flex flex-col gap-4">
          <label className="flex flex-col gap-1.5 text-sm font-medium text-[var(--text)]">
            <span>{t("auth.username")}</span>
            <input
              type="text"
              autoComplete="username"
              required
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              className="min-h-11 rounded-xl border border-[var(--border)] bg-[var(--background)] px-3.5 text-sm text-[var(--text)] outline-none focus:border-[var(--primary)]"
              dir="ltr"
            />
          </label>

          <label className="flex flex-col gap-1.5 text-sm font-medium text-[var(--text)]">
            <span>{t("auth.password")}</span>
            <input
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              className="min-h-11 rounded-xl border border-[var(--border)] bg-[var(--background)] px-3.5 text-sm text-[var(--text)] outline-none focus:border-[var(--primary)]"
              dir="ltr"
            />
          </label>

          <button
            type="submit"
            disabled={isSubmitting}
            className="mt-1 inline-flex min-h-11 cursor-pointer items-center justify-center gap-2 rounded-xl bg-[#2563eb] px-5 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#1d4ed8] disabled:opacity-60"
          >
            {isSubmitting ? (
              <Loader2 size={16} className="animate-spin" aria-hidden="true" />
            ) : (
              <LogIn size={16} aria-hidden="true" />
            )}
            {isSubmitting ? t("auth.signingIn") : t("auth.login")}
          </button>
        </form>

        <div className="mt-6 rounded-xl border border-[var(--border)] bg-[var(--background)] p-3.5">
          <div className="mb-2 flex items-center gap-2 text-xs font-semibold text-[var(--muted)]">
            <ShieldCheck size={15} aria-hidden="true" />
            <span>{t("auth.demoAccounts")}</span>
          </div>
          <div className="flex flex-col gap-1.5">
            {DEMO_ACCOUNTS.map((account) => (
              <button
                key={account.username}
                type="button"
                onClick={() => {
                  setUsername(account.username);
                  setPassword(
                    account.username.startsWith("supervisor")
                      ? "supervisor123"
                      : "inspector123",
                  );
                  setErrorKey("");
                }}
                className="flex cursor-pointer items-center justify-between rounded-lg px-2.5 py-1.5 text-start text-xs transition-colors hover:bg-[var(--surface)]"
              >
                <span className="font-semibold text-[var(--text)]" dir="ltr">
                  {account.username}
                </span>
                <span className="text-[var(--muted)]">
                  {t(account.roleKey)} · {t(account.scopeKey)}
                </span>
              </button>
            ))}
          </div>
        </div>

        <div className="mt-5 flex justify-center">
          <ThemeSwitcher />
        </div>
      </div>
    </div>
  );
}
