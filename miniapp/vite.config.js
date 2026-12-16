import { defineConfig } from 'vite'
import uni from '@dcloudio/vite-plugin-uni'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [
    uni(),
  ],
  server: {
    port: 5173,
    proxy: {
      // H5 开发时：/api/xxx -> http://127.0.0.1:8000/api/xxx
      // 浏览器看到的是同源请求，不会触发跨域限制
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
      // Agent 服务在 8001：/agent-api/xxx -> http://127.0.0.1:8001/api/xxx
      '/agent-api': {
        target: 'http://127.0.0.1:8001',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/agent-api/, '/api'),
      },
    },
  },
})
