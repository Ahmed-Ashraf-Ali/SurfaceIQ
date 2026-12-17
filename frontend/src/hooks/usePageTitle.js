import { useEffect } from "react";

import { matchPath, useLocation } from "react-router-dom";

import { useTranslation } from "react-i18next";

import { navigationItems } from "../config/navigation";

function getPageTitleKey(pathname) {
  const navigationItem = navigationItems.find((item) =>
    matchPath(
      {
        path: item.path,
        end: true,
      },
      pathname,
    ),
  );

  if (navigationItem) {
    return navigationItem.label;
  }

  const inspectionDetails = matchPath("/history/:inspectionId", pathname);

  if (inspectionDetails) {
    const inspectionId = inspectionDetails.params.inspectionId;

    const isValidId =
      /^[1-9]\d*$/.test(inspectionId ?? "") &&
      Number.isSafeInteger(Number(inspectionId));

    if (isValidId) {
      return "pages.inspectionDetails";
    }
  }

  if (pathname === "/login") {
    return "auth.login";
  }

  if (pathname === "/") {
    return "navigation.newInspection";
  }

  return "pages.notFound";
}

export function usePageTitle() {
  const { pathname } = useLocation();

  const { t } = useTranslation();

  const titleKey = getPageTitleKey(pathname);

  const pageTitle = t(titleKey);

  useEffect(() => {
    document.title = `${pageTitle} | SurfaceIQ`;
  }, [pageTitle]);

  return pageTitle;
}
