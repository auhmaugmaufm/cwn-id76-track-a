import path from 'node:path';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  resolve: { alias: { '@': path.resolve(__dirname) } },
  test: {
    include: ['tests/**/*.test.ts'],
    environment: 'node',
    // ค่าทดสอบเท่านั้น (ไม่ใช่ความลับจริง) · เทสกรณีไม่มีค่าอยู่ใน tests/session-secret.test.ts
    env: { SESSION_SECRET: 'vitest-only-session-secret-not-for-production' },
  },
});
