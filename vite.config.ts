import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';
export default defineConfig({base:process.env.VITE_BASE_PATH||'/',plugins:[vue()],server:{host:'0.0.0.0',allowedHosts:['terminal.local']},build:{rollupOptions:{output:{manualChunks:{vue:['vue','vue-router','pinia'],charts:['echarts'],storage:['dexie','zod']}}}}});
