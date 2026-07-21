import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    environment: "jsdom",
    include: ["tests/unit/**/*.test.js"],
    coverage: {
      provider: "v8",
      include: ["fuel/static/fuel/**/*.js"],
      reporter: ["text", "json-summary", "lcov"],
      reportsDirectory: "coverage/unit",
      thresholds: {
        lines: 90,
        branches: 80,
        functions: 100,
        statements: 90,
      },
    },
  },
});
