const basePath = process.env.NEXT_PUBLIC_BASE_PATH || "";
const configuredDevOrigins = (process.env.NEXT_ALLOWED_DEV_ORIGINS || "")
  .split(",")
  .map((origin) => origin.trim())
  .filter(Boolean);
const allowedDevOrigins = Array.from(
  new Set(
    [
      "localhost",
      "127.0.0.1",
      "192.168.3.173",
      "192.168.3.119",
      process.env.LAN_HOST,
      ...configuredDevOrigins,
    ].filter(Boolean),
  ),
);

const nextConfig = {
  allowedDevOrigins,
  assetPrefix: basePath || undefined,
  basePath,
  devIndicators: false,
  typescript: {
    ignoreBuildErrors: true,
  },
};

export default nextConfig;
