import { spawn, spawnSync } from "node:child_process";

const port = process.env.PLAYWRIGHT_FRONTEND_PORT ?? "19181";
const env = {
  ...process.env,
  NEXT_PUBLIC_API_PORT: process.env.PLAYWRIGHT_API_PORT ?? "19180",
  NEXT_TELEMETRY_DISABLED: "1",
};

if (process.env.PLAYWRIGHT_SKIP_BUILD !== "1") {
  const build = spawnSync(process.execPath, ["node_modules/next/dist/bin/next", "build"], {
    env,
    stdio: "inherit",
  });
  if (build.status !== 0) {
    process.exit(build.status ?? 1);
  }
}

const child = spawn(
  process.execPath,
  ["node_modules/next/dist/bin/next", "start", "--hostname", "127.0.0.1", "--port", port],
  {
    env,
    stdio: "inherit",
  },
);

function shutdown(signal) {
  if (!child.killed) {
    child.kill(signal);
  }
}

process.on("SIGINT", () => shutdown("SIGINT"));
process.on("SIGTERM", () => shutdown("SIGTERM"));
child.on("exit", (code, signal) => {
  if (signal) {
    process.kill(process.pid, signal);
    return;
  }
  process.exit(code ?? 0);
});
