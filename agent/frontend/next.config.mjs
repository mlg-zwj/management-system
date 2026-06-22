import os from "node:os";

const basePath = process.env.NEXT_PUBLIC_BASE_PATH || "";
const localNetworkOrigins = Object.values(os.networkInterfaces())
  .flat()
  .filter((entry) => entry && entry.family === "IPv4" && !entry.internal)
  .map((entry) => entry.address)
  .filter((address) => /^(10\.|192\.168\.|172\.(1[6-9]|2[0-9]|3[0-1])\.)/.test(address));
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
      ...localNetworkOrigins,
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
