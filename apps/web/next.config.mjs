/** @type {import('next').NextConfig} */
const apiBase = process.env.FAULTLENS_API_URL ?? "http://localhost:8000";

const nextConfig = {
  reactStrictMode: true,
  // Type-safety is enforced via `tsc --noEmit`; a proper ESLint flat config is
  // wired in the testing/CI milestone (M5), so don't fail builds on lint yet.
  eslint: { ignoreDuringBuilds: true },
  // Proxy API calls to the FastAPI backend in development so the browser sees a
  // single origin (no CORS friction) and the API URL is configurable per env.
  async rewrites() {
    return [
      { source: "/api/:path*", destination: `${apiBase}/api/:path*` },
    ];
  },
};

export default nextConfig;
