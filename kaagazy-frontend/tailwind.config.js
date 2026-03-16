/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./public/index.html",
    "./src/**/*.{js,jsx,ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          DEFAULT: "#1C64F2",
          dark: "#1A4BB8",
          light: "#E5EDFF",
        },
        surface: {
          DEFAULT: "#FFFFFF",
          muted: "#F5F5F7",
        },
        border: {
          DEFAULT: "#E2E4EA",
        },
        text: {
          DEFAULT: "#111827",
          muted: "#6B7280",
        },
        danger: {
          DEFAULT: "#DC2626",
          light: "#FEE2E2",
        },
      },
      boxShadow: {
        card: "0 10px 30px rgba(15, 23, 42, 0.08)",
      },
      borderRadius: {
        "2xl": "1rem",
      },
      keyframes: {
        fadeIn: { from: { opacity: "0", transform: "translateY(-8px) translateX(-50%)" }, to: { opacity: "1", transform: "translateY(0) translateX(-50%)" } },
      },
      animation: {
        fadeIn: "fadeIn 0.2s ease",
      },
    },
  },
  plugins: [],
};
