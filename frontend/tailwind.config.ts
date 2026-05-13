import type { Config } from "tailwindcss";
import animate from "tailwindcss-animate";

const config: Config = {
  darkMode: ["class"],
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        background: "#0d0d0d",
        surface: "#111318",
        card: "#161b22",
        border: "#21262d",
        primary: "#00e5b0",
        danger: "#f85149",
        warning: "#e3b341",
        success: "#238636",
        foreground: "#e6edf3",
        secondary: "#8b949e",
      },
      borderRadius: {
        sm: "4px",
        md: "6px",
        lg: "12px",
        xl: "14px",
      },
    },
  },
  plugins: [animate],
};

export default config;
