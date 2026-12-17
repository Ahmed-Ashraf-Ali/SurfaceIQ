import { useEffect, useState } from "react";

const SIDEBAR_STORAGE_KEY = "surfaceiq-sidebar-collapsed";

function getInitialSidebarState() {
  try {
    return localStorage.getItem(SIDEBAR_STORAGE_KEY) === "true";
  } catch {
    console.warn("Unable to read sidebar preference.");

    return false;
  }
}

export function useSidebar() {
  const [collapsed, setCollapsed] = useState(getInitialSidebarState);

  useEffect(() => {
    try {
      localStorage.setItem(SIDEBAR_STORAGE_KEY, String(collapsed));
    } catch {
      console.warn("Unable to save sidebar preference.");
    }
  }, [collapsed]);

  function toggleSidebar() {
    setCollapsed((previous) => !previous);
  }

  return {
    collapsed,
    toggleSidebar,
  };
}
