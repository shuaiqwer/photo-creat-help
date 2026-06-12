/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./pages/**/*.{js,ts,jsx,tsx}", "./components/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#111827",
        clay: "#a16207",
        mist: "#f4f1ea",
        pine: "#0f766e"
      },
      boxShadow: {
        soft: "0 20px 60px rgba(17, 24, 39, 0.12)"
      }
    },
  },
  plugins: [],
}
