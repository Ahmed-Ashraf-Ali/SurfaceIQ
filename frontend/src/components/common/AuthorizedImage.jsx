import { ImageOff } from "lucide-react";

import { useAuthorizedImageUrl } from "../../hooks/useAuthorizedImageUrl";

export default function AuthorizedImage({
  imagePath,
  alt,
  className = "",
}) {
  const { blobUrl, failed } = useAuthorizedImageUrl(imagePath);

  if (!imagePath || failed || !blobUrl) {
    return (
      <ImageOff
        size={22}
        className="text-[var(--muted)]"
        aria-hidden="true"
      />
    );
  }

  return <img src={blobUrl} alt={alt} className={className} />;
}
