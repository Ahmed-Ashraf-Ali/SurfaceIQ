import { NavLink, Outlet } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { LogOut } from "lucide-react";

import Sidebar from "../components/layout/Sidebar";
import Header from "../components/layout/Header";

import { navigationItems } from "../config/navigation";
import { useSidebar } from "../hooks/useSidebar";
import { useAuth } from "../hooks/useAuth";

import "../styles/sidebar.css";
import "../styles/header.css";

export default function AppLayout() {
  const { t } = useTranslation();

  const { collapsed, toggleSidebar } = useSidebar();
  const { logout } = useAuth();

  return (
    <div className={`dashboard-layout ${collapsed ? "sidebar-collapsed" : ""}`}>
      <Sidebar collapsed={collapsed} onToggle={toggleSidebar} />

      <div className="dashboard-main">
        <nav
          className="mobile-routing-nav"
          aria-label={t("pages.mainNavigation")}
        >
          {navigationItems.map((item) => {
            const Icon = item.icon;

            return (
              <NavLink
                key={item.path}
                to={item.path}
                className={({ isActive }) =>
                  isActive ? "routing-link active" : "routing-link"
                }
              >
                <Icon size={18} aria-hidden="true" />

                {t(item.label)}
              </NavLink>
            );
          })}

          <button
            type="button"
            onClick={logout}
            className="routing-link cursor-pointer border-none bg-transparent text-[var(--danger)]"
          >
            <LogOut size={18} aria-hidden="true" />
            {t("navigation.logout")}
          </button>
        </nav>

        <Header />

        <main className="dashboard-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
