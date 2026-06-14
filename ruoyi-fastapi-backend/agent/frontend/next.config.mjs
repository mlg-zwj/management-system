const basePath = process.env.NEXT_PUBLIC_BASE_PATH || "";

const nextConfig = {
  // ERP 本地入口常用 127.0.0.1 嵌入 Agent，需允许 dev HMR 正常接管页面。
  allowedDevOrigins: ["127.0.0.1", "localhost", "192.168.3.173"],
  assetPrefix: basePath || undefined,
  basePath,
  devIndicators: false,
};

export default nextConfig;
