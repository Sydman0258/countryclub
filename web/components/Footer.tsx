import { LogoMark } from "./Logo";
import Link from "next/link";

export function Footer() {
  return (
    <footer className="ftr">
      <div className="wrap ftr__in">
        <div className="ftr__brand">
          <LogoMark size={52} />
          <p className="ftr__name">Country Club</p>
          <p className="ftr__line">Private villas on a working estate of orchard, ridge and fairway.</p>
        </div>
        <nav aria-label="Footer" className="ftr__col">
          <p className="ftr__h">Stay</p>
          <Link href="/villas">All villas</Link>
          <Link href="/stays">My stays</Link>
          <Link href="/signin">Sign in</Link>
        </nav>
        <nav aria-label="Estate" className="ftr__col">
          <p className="ftr__h">The estate</p>
          <Link href="/experiences">Golf, spa, table, trails</Link>
          <Link href="/#guests">Guest reviews</Link>
        </nav>
        <div className="ftr__col">
          <p className="ftr__h">Reservations</p>
          <a href="mailto:stay@countryclub.example">stay@countryclub.example</a>
          <a href="tel:+10000000000">+1 (000) 000 0000</a>
          <p className="ftr__small">Open daily, 8am to 8pm</p>
        </div>
      </div>
      <div className="wrap ftr__base">
        <p>© 2026 Country Club. All rights reserved.</p>
      </div>
    </footer>
  );
}
