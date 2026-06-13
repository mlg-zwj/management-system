const basePath = process.env.NEXT_PUBLIC_BASE_PATH || "";

const nextConfig = {
  allowedDevOrigins: ["192.168.3.173"],
  assetPrefix: basePath || undefined,
  basePath,
  devIndicators: false,
  typescript: {
    ignoreBuildErrors: true,
  },
};

export default nextConfig;
