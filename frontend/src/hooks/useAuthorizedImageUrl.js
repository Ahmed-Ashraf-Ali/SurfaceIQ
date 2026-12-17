import { useEffect, useState } from "react";

import { fetchInspectionImageBlobUrl } from "../api/inspections";

export function useAuthorizedImageUrl(imagePath) {
  const [blobUrl, setBlobUrl] = useState("");
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (!imagePath) {
      setBlobUrl("");
      setFailed(false);
      return undefined;
    }

    let activeUrl = "";
    const controller = new AbortController();
    setFailed(false);

    fetchInspectionImageBlobUrl(imagePath, { signal: controller.signal })
      .then((url) => {
        activeUrl = url;
        setBlobUrl(url);
      })
      .catch((error) => {
        if (error?.name === "AbortError") {
          return;
        }
        setBlobUrl("");
        setFailed(true);
      });

    return () => {
      controller.abort();
      if (activeUrl) {
        URL.revokeObjectURL(activeUrl);
      }
    };
  }, [imagePath]);

  return { blobUrl, failed };
}
