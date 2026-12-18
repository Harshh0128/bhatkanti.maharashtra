/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        forest: {
          50: "#EEF5F1",
          100: "#D5E6DC",
          200: "#ADCDBE",
          400: "#4E886F",
          600: "#2B624D",
          700: "#214E3D",
          800: "#1B3F31",
          900: "#20362E",
          950: "#12211C",
        },
        sage: {
          100: "#EDF4EA",
          200: "#D3E4CD",
          400: "#A9C5A0",
          500: "#8AAF7F",
          700: "#547949",
        },
        saffron: {
          50: "#FDF3EC",
          100: "#FAE1CE",
          400: "#EE9F6E",
          500: "#E68549",
          600: "#C96A30",
        },
        ivory: {
          50: "#FCFBF8",
          100: "#F5F3EB",
          200: "#EAE6D7",
          300: "#DBD4BF",
        },
      },
      fontFamily: {
        sans: ["Inter", "'Noto Sans Devanagari'", "system-ui", "sans-serif"],
        display: ["Poppins", "Inter", "'Noto Sans Devanagari'", "system-ui", "sans-serif"],
      },
      boxShadow: {
        soft: "0 6px 24px -6px rgba(32, 54, 46, 0.08)",
        card: "0 10px 30px -10px rgba(33, 78, 61, 0.14)",
      },
    },
  },
  plugins: [],
};
