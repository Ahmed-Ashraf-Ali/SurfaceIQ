import { ScanLine, History, Settings } from "lucide-react";

export const navigationItems = [
  {
    path: "/inspect",
    label: "navigation.newInspection",
    icon: ScanLine,
  },
  {
    path: "/history",
    label: "navigation.history",
    icon: History,
  },
  {
    path: "/settings",
    label: "navigation.settings",
    icon: Settings,
  },
];
