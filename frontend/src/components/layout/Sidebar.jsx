import { NavLink } from "react-router-dom";
import { useTranslation } from "react-i18next";

import { ChevronsLeft, ChevronsRight, LogOut, UserCheck } from "lucide-react";

import { navigationItems } from "../../config/navigation";
import { useAuth } from "../../hooks/useAuth";

export default function Sidebar({ collapsed, onToggle }) {
  const { t, i18n } = useTranslation();
  const { user, logout } = useAuth();

  const isRTL = i18n.dir() === "rtl";

  const CollapseIcon = isRTL ? ChevronsRight : ChevronsLeft;

  const ExpandIcon = isRTL ? ChevronsLeft : ChevronsRight;

  const ToggleIcon = collapsed ? ExpandIcon : CollapseIcon;

  const toggleLabel = collapsed ? t("sidebar.expand") : t("sidebar.collapse");

  return (
    <aside className={`sidebar ${collapsed ? "is-collapsed" : ""}`}>
      <div className="sidebar-header">
        <div className="sidebar-brand" dir="ltr">
          <div className="sidebar-logo" aria-hidden="true">
            S
          </div>

          <span className="sidebar-brand-name">
            Surface<span>IQ</span>
          </span>
        </div>

        <button
          type="button"
          className="sidebar-toggle"
          onClick={onToggle}
          aria-label={toggleLabel}
          aria-expanded={!collapsed}
          aria-controls="desktop-navigation"
          title={toggleLabel}
        >
          <ToggleIcon size={20} aria-hidden="true" />
        </button>
      </div>

      <nav
        id="desktop-navigation"
        className="sidebar-navigation"
        aria-label={t("pages.mainNavigation")}
      >
        {navigationItems.map((item) => {
          const Icon = item.icon;

          const label = t(item.label);

          return (
            <NavLink
              key={item.path}
              to={item.path}
              aria-label={label}
              title={collapsed ? label : undefined}
              className={({ isActive }) =>
                isActive ? "sidebar-link active" : "sidebar-link"
              }
            >
              <Icon size={21} strokeWidth={1.8} aria-hidden="true" />

              <span className="sidebar-link-label">{label}</span>
            </NavLink>
          );
        })}
      </nav>

      {user && (
        <div className="mt-auto border-t border-[var(--border)] p-3">
          {!collapsed && (
            <div className="mb-2 flex items-center gap-2.5 rounded-xl bg-[var(--background)] px-3 py-2.5">
              <UserCheck size={18} className="shrink-0 text-[var(--primary)]" aria-hidden="true" />
              <div className="min-w-0">
                <p className="truncate text-sm font-semibold text-[var(--text)]" dir="ltr">
                  {user.username}
                </p>
                <p className="text-xs text-[var(--muted)]">
                  {t(`auth.${user.role}`)}
                </p>
              </div>
            </div>
          )}

          <button
            type="button"
            onClick={logout}
            aria-label={t("navigation.logout")}
            title={collapsed ? t("navigation.logout") : undefined}
            className={`flex w-full min-h-11 cursor-pointer items-center rounded-xl text-sm font-medium text-[var(--danger)] transition-colors hover:bg-[var(--danger-background)] ${
              collapsed ? "justify-center px-0" : "gap-3 px-4"
            }`}
          >
            <LogOut size={19} aria-hidden="true" />
            {!collapsed && <span>{t("navigation.logout")}</span>}
          </button>
        </div>
      )}
    </aside>
  );
}
