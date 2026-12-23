const P: Record<string, string> = {
  guests: "M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM2 21a7 7 0 0 1 14 0M16 4a4 4 0 0 1 0 7M18 14a7 7 0 0 1 4 7",
  bed: "M3 19V5M3 15h18v4M21 15v-3a3 3 0 0 0-3-3h-7v6M7 12a2 2 0 1 0 0-.1",
  bath: "M3 12h18v3a5 5 0 0 1-5 5H8a5 5 0 0 1-5-5ZM6 12V5a2 2 0 0 1 4 0M7 20l-1 2M17 20l1 2",
  home: "M3 11 12 3l9 8M5 10v11h14V10M10 21v-6h4v6",
  pin: "M12 22s7-7 7-12a7 7 0 0 0-14 0c0 5 7 12 7 12ZM12 12.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5Z",
  fire: "M12 3c1 4 6 6 6 11a6 6 0 0 1-12 0c0-2 1-4 3-5 0 2 1 3 2 3 1-3 0-6 1-9Z",
  water: "M2 8c3-3 4 3 7 0s4 3 7 0 3-1 6 0M2 14c3-3 4 3 7 0s4 3 7 0 3-1 6 0M2 20c3-3 4 3 7 0s4 3 7 0 3-1 6 0",
  food: "M6 2v8M3 2v5a3 3 0 0 0 6 0V2M6 10v12M18 22V2c-3 2-4 6-4 11h4",
  tree: "M12 2 6 10h3l-5 7h16l-5-7h3ZM12 17v5",
  service: "M3 18h18M5 18a7 7 0 0 1 14 0M12 11V8M10 8h4",
  cart: "M3 16V6h12l4 6h2v4H3M7 19a2 2 0 1 0 0-.1M17 19a2 2 0 1 0 0-.1",
  flag: "M5 22V3M5 4h13l-3 4 3 4H5",
  music: "M9 18V5l11-2v13M6 21a3 3 0 1 0 0-6 3 3 0 0 0 0 6ZM17 19a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z",
  book: "M12 6C9 3 4 4 3 5v14c2-1 6-2 9 1 3-3 7-2 9-1V5c-1-1-6-2-9 1ZM12 6v14",
  star: "m12 3 3 6 6 1-4.5 4 1 7-5.500-3-5.500 3 1-7L3 10l6-1Z",
  check: "M4 12l5 5L20 6",
};

const MATCH: [RegExp, string][] = [
  [/fire|stove/i, "fire"],
  [/pool|tub|shower|spa|creek/i, "water"],
  [/chef|kitchen|breakfast|basket|table/i, "food"],
  [/cart/i, "cart"],
  [/fairway|golf|tee/i, "flag"],
  [/record|music|games/i, "music"],
  [/library|book/i, "book"],
  [/garden|trail|meadow|terrace|porch|hammock/i, "tree"],
  [/host|housekeeping|concierge/i, "service"],
  [/telescope/i, "star"],
  [/room|barn|loft/i, "home"],
];

/** The host's icon id wins; otherwise the name decides. */
export const iconFor = (name: string, icon = "") => (P[icon] ? icon : MATCH.find(([r]) => r.test(name))?.[1] ?? "check");

export function Icon({ name, size = 22 }: { name: string; size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={P[name] ?? P.check} />
    </svg>
  );
}
