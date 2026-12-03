import type { NextConfig } from "next";

const API_URL = process.env.HEALTHLENS_API_URL ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  // Cho phép build riêng (ví dụ E2E) mà không ghi đè .next của dev/production.
  distDir: process.env.NEXT_DIST_DIR ?? ".next",
  // Proxy mặc định cắt sau 30 s, ngắn hơn ngân sách thời gian Gemini của API (50 s) -> "socket hang up".
  experimental: { proxyTimeout: 70_000 },
  // Proxy /api/v1/* -> FastAPI để frontend và API cùng origin (không cần lộ địa chỉ backend).
  async rewrites() {
    return [{ source: "/api/v1/:path*", destination: `${API_URL}/v1/:path*` }];
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "no-referrer" },
          { key: "X-Frame-Options", value: "DENY" },
          // Camera cho quét; microphone chỉ cho đọc chính tả khi người dùng bấm 🎤.
          { key: "Permissions-Policy", value: "camera=(self), microphone=(self), geolocation=()" },
        ],
      },
    ];
  },
};

export default nextConfig;
