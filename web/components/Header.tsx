"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { LogoMark } from "./Logo";
import { useAuth } from "./AuthProvider";

const LINKS = [
  { href: "/villas", label: "Villas" },
  { href: "/experiences", label: "Experiences" },
  { href: "/#about", label: "About" },
];

export function Header() {
  const pathname = usePathname();
  const { user, ready, signOut } = useAuth();
  const [scrolled, setScrolled] = useState(false);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    const on = () => setScrolled(window.scrollY > 24);
    on();
    window.addEventListener("scroll", on, { passive: true });
    return () => window.removeEventListener("scroll", on);
  }, []);

  useEffect(() => setOpen(false), [pathname]);
  useEffect(() => {
    document.body.style.overflow = open ? "hidden" : "";
    const esc = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, [open]);

  const clear = pathname === "/" && !scrolled && !open;
  // Tell people where they are, in the nav and to screen readers (Jakob's Law: nav shows the current page).
  const here = (href: string) => (href.startsWith("/#") ? undefined : pathname === href || pathname.startsWith(`${href}/`) ? ("page" as const) : undefined);

  return (
    <header className={`hdr ${clear ? "hdr--clear" : "hdr--solid"}`}>
      <a className="skip" href="#main">
        Skip to content
      </a>
      <div className="hdr__in">
        <Link href="/" className="brand" aria-label="Country Club villas, home">
          <LogoMark />
          Country Club
          <span className="brand__sub">Villas</span>
        </Link>

        <nav id="site-nav" className="hdr__nav" data-open={open} aria-label="Main">
          {LINKS.map((l) => (
            <Link key={l.href} href={l.href} className="hdr__link" aria-current={here(l.href)}>
              {l.label}
            </Link>
          ))}
          <div className="hdr__account">
            {ready && user ? (
              <>
                <Link href="/stays" className="hdr__link" aria-current={here("/stays")}>
                  My stays
                </Link>
                <Link href="/account" className="hdr__link hdr__me" aria-current={here("/account")}>
                  {user.photo && <img src={user.photo} alt="" />}
                  Account
                </Link>
                <button type="button" className="hdr__link hdr__btn" onClick={() => signOut()}>
                  Sign out
                </button>
              </>
            ) : (
              <Link href="/signin" className="hdr__link" aria-current={here("/signin")}>
                Sign in
              </Link>
            )}
          </div>
        </nav>

        <div className="hdr__end">
          {/* On the home hero the search bar is the one primary action; the header CTA appears once it scrolls away (Von Restorff). */}
          {!(pathname === "/" && clear) && (
            <Link href="/villas" className="btn btn--primary btn--sm">
              Check availability
            </Link>
          )}
          <button
            type="button"
            className="hdr__toggle"
            aria-expanded={open}
            aria-controls="site-nav"
            onClick={() => setOpen((o) => !o)}
          >
            {open ? "Close" : "Menu"}
          </button>
        </div>
      </div>
    </header>
  );
}
