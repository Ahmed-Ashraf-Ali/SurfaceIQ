import { NavLink } from "react-router-dom";
import { useTranslation } from "react-i18next";

import { ChevronsLeft, ChevronsRight } from "lucide-react";

import { navigationItems } from "../../config/navigation";

export default function Sidebar({ collapsed, onToggle }) {
  const { t, i18n } = useTranslation();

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
    </aside>
  );
}
