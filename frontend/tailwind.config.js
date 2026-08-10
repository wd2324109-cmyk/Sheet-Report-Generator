/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        navy: {
          50: "#EEF2F8",
          100: "#DCE6F1",
          200: "#B7C3D0",
          400: "#3A5A8C",
          600: "#2C4A78",
          700: "#1F3864",
          800: "#182C4F",
          900: "#101D35",
        },
        gold: {
          400: "#DDBB4E",
          500: "#C9A227",
          600: "#A9861D",
        },
        paper: "#F7F8FA",
        ink: "#20242C",
        slate: {
          450: "#5B6470",
        },
      },
      fontFamily: {
        display: ["Fraunces", "serif"],
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"],
      },
      boxShadow: {
        card: "0 1px 2px rgba(16, 29, 53, 0.06), 0 8px 24px -8px rgba(16, 29, 53, 0.12)",
      },
    },
  },
  plugins: [],
};
