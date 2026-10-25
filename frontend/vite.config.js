import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'
import path from 'path'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, path.resolve(__dirname, '..'), '')
  const backendTarget =
    process.env.VITE_API_URL ||
    env.VITE_API_URL ||
    (process.env.DOCKER_ENV ? 'http://backend:8000' : 'http://127.0.0.1:8000')

  const host =
    process.env.FRONTEND_HOST ||
    process.env.SERVER_HOST ||
    env.FRONTEND_HOST ||
    env.SERVER_HOST ||
    '0.0.0.0'

  const port = parseInt(
    process.env.FRONTEND_PORT ||
    env.FRONTEND_PORT ||
    '5173',
    10
  )

  return {
    plugins: [vue()],
    base: '/',
    envDir: path.resolve(__dirname, '..'),
    resolve: {
      alias: {
        '@': path.resolve(__dirname, './src'),
      },
    },
    server: {
      port,
      host,
      allowedHosts: true,
      hmr: false,
      historyApiFallback: true,
      proxy: {
        '/api': {
          target: backendTarget,
          changeOrigin: true,
        },
      },
    },
    preview: {
      port,
      host,
      allowedHosts: true,
      proxy: {
        '/api': {
          target: backendTarget,
          changeOrigin: true,
        },
      },
    },
  }
})
