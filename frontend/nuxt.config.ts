import tailwindcss from "@tailwindcss/vite";

export default defineNuxtConfig({
  compatibilityDate: "2026-11-29",
  ssr: false,
  telemetry: false,
  devtools: { enabled: false },
  css: ["~/assets/css/main.css"],
  modules: ["shadcn-nuxt"],
  shadcn: { prefix: "", componentDir: "./app/components/ui" },
  vite: { plugins: [tailwindcss()] },
  routeRules: {
    "/api/**": { proxy: "http://127.0.0.1:8001/api/**" },
    "/media/**": { proxy: "http://127.0.0.1:8001/media/**" },
  },
  app: { head: { title: "Baby Buddy", htmlAttrs: { lang: "pt-BR" } } },
});
