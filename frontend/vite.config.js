import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// El frontend habla con la API FastAPI en localhost:8000 (ver src/api.js)
export default defineConfig({
  plugins: [react()],
  server: { port: 5173 },
});
