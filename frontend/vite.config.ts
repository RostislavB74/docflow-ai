import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': 'http://192.168.16.5:8003',
      '/admin': 'http://192.168.16.5:8003',
      '/media': 'http://192.168.16.5:8003',
      '/static': 'http://192.168.16.5:8003'
    }
  }
});
