/** @type {import('next').NextConfig} */
const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const nextConfig = {
  output: "standalone",
  async rewrites() {
    return [
      { source: "/health", destination: `${API}/health` },
      { source: "/characters/:path*", destination: `${API}/characters/:path*` },
      { source: "/events/:path*", destination: `${API}/events/:path*` },
      { source: "/graph/:path*", destination: `${API}/graph/:path*` },
      { source: "/world/:path*", destination: `${API}/world/:path*` },
      { source: "/chat/:path*", destination: `${API}/chat/:path*` },
      { source: "/memory/:path*", destination: `${API}/memory/:path*` },
      { source: "/onboarding/:path*", destination: `${API}/onboarding/:path*` },
      { source: "/universe/:path*", destination: `${API}/universe/:path*` },
      { source: "/analytics/:path*", destination: `${API}/analytics/:path*` },
      { source: "/usage/:path*", destination: `${API}/usage/:path*` },
      { source: "/engagement/:path*", destination: `${API}/engagement/:path*` },
      { source: "/plans/:path*", destination: `${API}/plans/:path*` },
    ];
  },
};

module.exports = nextConfig;
