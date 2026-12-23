/** Country Club crest. Gold artwork, so it does not inherit the text colour. */
export function LogoMark({ size = 36 }: { size?: number }) {
  return <img src="/crest.svg" width={size} height={size} alt="" aria-hidden="true" />;
}
