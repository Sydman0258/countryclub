/** Same-origin proxy to Django, as the backend README recommends:
 *  the browser only ever talks to this app, so session + CSRF cookies just work. */
const API_URL = process.env.API_URL || "http://127.0.0.1:8000";

/** @type {import('next').NextConfig} */
const nextConfig = {
  // Django's routes end in a slash (/api/accounts/login/). Without this, Next redirects them to the
  // slash-less form first, which Django then refuses for POST requests.
  skipTrailingSlashRedirect: true,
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
