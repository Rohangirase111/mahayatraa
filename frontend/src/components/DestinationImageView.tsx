
import React, { useState } from 'react';

const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ?? ''
).replace(/\/+$/, '');

const resolveImageUrl = (url: string): string => {
  if (url.startsWith('/api/')) {
    return `${API_BASE_URL}${url}`;
  }

  return url;
};

interface DestinationImageViewProps {
  src?: string | null;
  alt: string;
  destinationId: string;
  categoryId: string;
  className?: string;
}

export const DestinationImageView: React.FC<DestinationImageViewProps> = ({
  src,
  alt,
  destinationId,
  categoryId,
  className = 'w-full h-full object-cover',
}) => {
  const destSvg = resolveImageUrl(
    `/api/gallery/destination/${destinationId}.svg`
  );

  const primarySrc = resolveImageUrl(src || destSvg);

  const fallbackSrc = resolveImageUrl(
    `/api/gallery/fallback/${categoryId}.svg`
  );

  const [imgSrc, setImgSrc] = useState(primarySrc);
  const [loaded, setLoaded] = useState(false);

  return (
    <div className="relative w-full h-full bg-slate-100 overflow-hidden">
      {!loaded && (
        <div className="absolute inset-0 animate-pulse bg-gradient-to-br from-slate-200 to-slate-100 flex items-center justify-center">
          <span className="text-[11px] font-medium text-slate-400">
            Loading image...
          </span>
        </div>
      )}

      <img
        src={imgSrc}
        alt={alt}
        className={`${className} transition-opacity duration-200 ${
          loaded ? 'opacity-100' : 'opacity-0'
        }`}
        loading="lazy"
        onLoad={() => setLoaded(true)}
        onError={() => {
          if (imgSrc !== destSvg && imgSrc !== fallbackSrc) {
            setImgSrc(destSvg);
          } else if (imgSrc !== fallbackSrc) {
            setImgSrc(fallbackSrc);
          } else {
            setLoaded(true);
          }
        }}
      />
    </div>
  );
};
