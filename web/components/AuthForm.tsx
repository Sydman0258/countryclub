"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ApiError } from "@/lib/api";
import { useAuth } from "./AuthProvider";

const IDS = { firstName: "fn", lastName: "ln", email: "em", password: "pw" } as const;

/** Only ever redirect to a path on this site. A prefix check is not enough: browsers read "/\\host"
 *  and "/<tab>/host" as another site, so parse the value the way the browser will. */
const safeNext = (n: string | null) => {
  if (!n?.startsWith("/")) return "/stays";
  const u = new URL(n, "http://local.invalid");
  if (u.origin !== "http://local.invalid" || u.pathname.startsWith("//")) return "/stays";
  return u.pathname + u.search + u.hash;
};

export function AuthForm({ mode }: { mode: "signin" | "register" }) {
  const router = useRouter();
  const params = useSearchParams();
  const { user, ready, signIn, signUp } = useAuth();
  const next = params.get("next");
  const isRegister = mode === "register";

  const [f, setF] = useState({ firstName: "", lastName: "", email: "", password: "" });
  const [show, setShow] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [errs, setErrs] = useState<Partial<Record<keyof typeof f, string>>>({});

  // Someone who is already signed in has no reason to see this form (Tesler's Law).
  useEffect(() => {
    if (ready && user && !busy) router.replace(safeNext(next));
  }, [ready, user, busy, next, router]);

  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement>) => setF({ ...f, [k]: e.target.value });

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    setErrs({});
    try {
      if (isRegister) await signUp(f);
      else await signIn(f.email, f.password);
      router.push(safeNext(next));
    } catch (err) {
      // Show each problem beside the field it belongs to; anything else goes in the summary.
      const server = err instanceof ApiError ? err.fields : {};
      const mapped: typeof errs = {
        firstName: server.first_name,
        lastName: server.last_name,
        email: server.email,
        password: server.password ?? server.confirm_password,
      };
      const first = (["firstName", "lastName", "email", "password"] as const).find((k) => mapped[k]);
      if (first) {
        setErrs(mapped);
        document.getElementById(IDS[first])?.focus();
      } else {
        setError(
          err instanceof ApiError && err.status === 429
            ? "Too many attempts. Please wait a few minutes and try again."
            : err instanceof Error
              ? err.message
              : "Something went wrong. Please try again.",
        );
      }
      setBusy(false);
    }
  };

  const other = `${isRegister ? "/signin" : "/register"}${next ? `?next=${encodeURIComponent(next)}` : ""}`;

  return (
    <main id="main" className={isRegister ? "auth" : "auth auth--scene"}>
      <div className="auth__art" aria-hidden="true">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          className="auth__img"
          src={isRegister ? "/images/1.jpeg" : "/images/login_image.jpeg"}
          alt=""
        />
        {isRegister && <p className="auth__quote">Your porch light is already on.</p>}
      </div>

      <div className="auth__panel">
        <form className="form" onSubmit={submit}>
          <h1 className="h2">{isRegister ? "Create your account" : "Welcome back"}</h1>
          <p className="muted">
            {isRegister ? "Reserve villas and manage your stays in one place." : "Sign in to reserve and manage your stays."}
          </p>

          {isRegister && (
            <div className="form__row">
              <label className="fld fld--block" htmlFor="fn">
                <span className="fld__l">First name</span>
                <input id="fn" autoComplete="given-name" required value={f.firstName} onChange={set("firstName")} aria-invalid={!!errs.firstName} aria-describedby={errs.firstName ? "fn-err" : undefined} />
                {errs.firstName && <span id="fn-err" className="fld__error" role="alert">{errs.firstName}</span>}
              </label>
              <label className="fld fld--block" htmlFor="ln">
                <span className="fld__l">Last name</span>
                <input id="ln" autoComplete="family-name" required value={f.lastName} onChange={set("lastName")} aria-invalid={!!errs.lastName} aria-describedby={errs.lastName ? "ln-err" : undefined} />
                {errs.lastName && <span id="ln-err" className="fld__error" role="alert">{errs.lastName}</span>}
              </label>
            </div>
          )}

          <label className="fld fld--block" htmlFor="em">
            <span className="fld__l">Email</span>
            <input id="em" type="email" inputMode="email" autoComplete="email" autoCapitalize="none" spellCheck={false} required value={f.email} onChange={set("email")} aria-invalid={!!errs.email} aria-describedby={errs.email ? "em-err" : undefined} />
            {errs.email && <span id="em-err" className="fld__error" role="alert">{errs.email}</span>}
          </label>

          <label className="fld fld--block" htmlFor="pw">
            <span className="fld__l">Password</span>
            <span className="pw">
              <input
                id="pw"
                type={show ? "text" : "password"}
                autoComplete={isRegister ? "new-password" : "current-password"}
                required
                minLength={isRegister ? 10 : undefined}
                value={f.password}
                onChange={set("password")}
                aria-invalid={!!errs.password}
                aria-describedby={errs.password ? "pw-err" : isRegister ? "pw-help" : undefined}
              />
              <button type="button" className="pw__toggle" onClick={() => setShow((s) => !s)} aria-pressed={show}>
                {show ? "Hide" : "Show"}
              </button>
            </span>
            {errs.password && <span id="pw-err" className="fld__error" role="alert">{errs.password}</span>}
            {isRegister && !errs.password && <span id="pw-help" className="fld__help">At least 10 characters, and not a common password.</span>}
          </label>

          {error && (
            <p className="form__error" role="alert">
              {error}
            </p>
          )}

          <button className="btn btn--primary btn--block btn--lg" disabled={busy}>
            {busy ? (isRegister ? "Creating account…" : "Signing in…") : isRegister ? "Create account" : "Sign in"}
          </button>

          <p className="form__alt">
            {isRegister ? "Already have an account?" : "New here?"} <Link href={other}>{isRegister ? "Sign in" : "Create an account"}</Link>
          </p>
        </form>
      </div>
    </main>
  );
}
