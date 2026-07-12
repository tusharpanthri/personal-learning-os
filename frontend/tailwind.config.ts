import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "media",
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        paper: "#EDE6D6",
        surface: "#FFFDF8",
        ink: "#111111",
        yellow: "#FFD639",
        coral: "#FF5A36",
      },
      fontFamily: {
        display: ["var(--font-display)", "sans-serif"],
        sans: ["var(--font-body)", "sans-serif"],
      },
      boxShadow: {
        "brutal-sm": "3px 3px 0 0 #111111",
        brutal: "5px 5px 0 0 #111111",
        "brutal-lg": "8px 8px 0 0 #111111",
      },
      borderRadius: {
        DEFAULT: "4px",
      },
    },
  },
  plugins: [],
};

export default config;
