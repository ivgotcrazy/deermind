/** 管理端和学生端共用 Vite 构建，各自的 HTML 入口挂载独立应用。 */
import { fileURLToPath, URL } from 'node:url';
import tailwindcss from '@tailwindcss/vite';
import vue from '@vitejs/plugin-vue';
import { defineConfig, loadEnv } from 'vite';

// 开发时 HTTP 与 WebSocket 指向同一后端，M1_API_TARGET 可覆盖本机默认地址。
export default defineConfig(({ mode }) => {
  const api = loadEnv(mode, '.', 'M1_').M1_API_TARGET || 'http://127.0.0.1:8000';
  return {
    plugins: [vue(), tailwindcss()],
    resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
    server: {
      proxy: {
        '/api/m1': { target: api },
        '/ws': { target: api, ws: true },
      },
    },
    build: {
      rollupOptions: {
        input: {
          admin: 'admin/index.html',
          student: 'student/index.html',
        },
      },
    },
  };
});
