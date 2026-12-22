import { VillaCardSkeleton } from "@/components/VillaCard";

/** Shown at once while a villa loads, so the page never feels stalled (Doherty Threshold). */
export default function Loading() {
  return (
    <main id="main" className="page" aria-busy="true">
      <div className="vhero vhero--loading" />
      <div className="wrap vbody">
        <div className="vmain">
          <div className="sk sk--w60" />
          <div className="sk" />
          <div className="sk" />
          <div className="sk sk--w40" />
        </div>
        <aside className="vside" aria-hidden="true">
          <VillaCardSkeleton />
        </aside>
      </div>
    </main>
  );
}
