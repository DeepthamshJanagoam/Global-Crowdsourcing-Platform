/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./src/**/*.{js,jsx,ts,tsx}", "./public/index.html"],
  theme: {
    extend: {
      colors: {
        textile: {
          cream: "#f6f2ea",
          paper: "#fffaf2",
          clay: "#8b1e3f",
          teal: "#0f4c5c",
          leaf: "#1f7a5c",
          saffron: "#e2a928",
        },
      },
    },
  },
  plugins: [],
};
