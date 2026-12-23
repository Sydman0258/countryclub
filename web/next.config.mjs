/** Same-origin proxy to Django, as the backend README recommends:
 *  the browser only ever talks to this app, so session + CSRF cookies just work. */
const API_URL = process.env.API_URL || "http://127.0.0.1:8000";

const dev = process.env.NODE_ENV === "development";

// Pages are prerendered, so scripts cannot carry a per-request nonce: Next's inline bootstrap needs
// 'unsafe-inline'. The other directives still block outside scripts, data exfiltration and framing.
const csp = [
  "default-src 'self'",
  `script-src 'self' 'unsafe-inline'${dev ? " 'unsafe-eval'" : ""}`,
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data: blob:",
  "font-src 'self' data:",
  "media-src 'self'",
  `connect-src 'self'${dev ? " ws:" : ""}`,
  "object-src 'none'",
  "base-uri 'self'",
  "form-action 'self'",
  "frame-ancestors 'none'",
].join("; ");

const securityHeaders = [
  { key: "Content-Security-Policy", value: csp },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=(), payment=()" },
  { key: "Cross-Origin-Opener-Policy", value: "same-origin" },
  // Opt in once HTTPS works: browsers remember this.
  ...(process.env.HSTS === "true" ? [{ key: "Strict-Transport-Security", value: "max-age=31536000" }] : []),
];

/** @type {import('next').NextConfig} */
const nextConfig = {
  // Django's routes end in a slash (/api/accounts/login/). Without this, Next redirects them to the
  // slash-less form first, which Django then refuses for POST requests.
  skipTrailingSlashRedirect: true,
  poweredByHeader: false,
  async headers() {
    return [{ source: "/:path*", headers: securityHeaders }];
  },
  async rewrites() {
    return [
      // A bare "/api/:path*" drops the trailing slash on its way to Django, which then answers POSTs with an
      // error. This rule comes first so "/api/accounts/login/" arrives as "/api/accounts/login/".
      { source: "/api/:path*/", destination: `${API_URL}/api/:path*/` },
      { source: "/api/:path*", destination: `${API_URL}/api/:path*` },
      { source: "/media/:path*", destination: `${API_URL}/media/:path*` },
    ];
  },
};

export default nextConfig;
