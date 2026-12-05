import pluginVue from "eslint-plugin-vue";
import tsParser from "@typescript-eslint/parser";

export default [
  ...pluginVue.configs["flat/recommended"],
  {
    files: ["**/*.ts"],
    languageOptions: { parser: tsParser, ecmaVersion: "latest", sourceType: "module" },
  },
  {
    files: ["**/*.vue"],
    languageOptions: { parserOptions: { parser: tsParser, ecmaVersion: "latest", sourceType: "module" } },
  },
  {
    rules: {
      "vue/multi-word-component-names": "off",
      "vue/no-undef-components": "off",
      "vue/max-attributes-per-line": "off",
      "vue/singleline-html-element-content-newline": "off",
      "vue/html-self-closing": "off",
      "vue/html-indent": "off",
      "vue/attributes-order": "off",
      "vue/first-attribute-linebreak": "off",
      "vue/html-closing-bracket-newline": "off",
      "@typescript-eslint/no-explicit-any": "off",
    },
  },
  { ignores: ["dist", "node_modules", "coverage"] },
];
