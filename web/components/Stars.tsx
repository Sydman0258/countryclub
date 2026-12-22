export function Star({ filled = true }: { filled?: boolean }) {
  return (
    <svg viewBox="0 0 20 20" width="14" height="14" aria-hidden="true" className={filled ? "star" : "star star--off"}>
      <path d="M10 1.8l2.4 5.2 5.7.6-4.3 3.8 1.2 5.6L10 14l-5 3 1.2-5.6L1.9 7.6l5.7-.6z" fill="currentColor" />
    </svg>
  );
}

export function Rating({ value, count }: { value: number | null; count?: number }) {
  if (value == null || !count) return <span className="rating rating--new">New this season</span>;
  return (
    <span className="rating" aria-label={`Rated ${value.toFixed(1)} out of 5 from ${count} reviews`}>
      <Star /> <strong>{value.toFixed(1)}</strong>
      <span className="rating__n">({count})</span>
    </span>
  );
}

export function StarRow({ value }: { value: number }) {
  return (
    <span className="starrow" role="img" aria-label={`${value} out of 5 stars`}>
      {[1, 2, 3, 4, 5].map((i) => (
        <Star key={i} filled={i <= value} />
      ))}
    </span>
  );
}
