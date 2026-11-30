// 同时检查 Vue 两端的模块边界、控件使用和浏览器验收脚本。
import js from '@eslint/js';
import prettier from 'eslint-config-prettier';
import vue from 'eslint-plugin-vue';
import globals from 'globals';
import ts from 'typescript-eslint';

const clientControlRule = {
  selector: 'VElement[rawName=/^(button|select|input|textarea|dialog|details)$/]',
  message: '使用当前端的标准控件，共享页面从客户端注入展示组件。',
};

export default [
  { ignores: ['**/node_modules/**', '**/generated/**', '**/dist/**', '.artifacts/**'] },
  js.configs.recommended,
  ...ts.configs.recommended,
  ...vue.configs['flat/recommended'],
  {
    files: ['**/*.{ts,vue}'],
    languageOptions: {
      globals: globals.browser,
      parserOptions: { parser: ts.parser, extraFileExtensions: ['.vue'] },
    },
    rules: {
      '@typescript-eslint/no-explicit-any': 'error',
      '@typescript-eslint/consistent-type-imports': 'error',
    },
  },
  {
    files: ['**/*.mjs'],
    languageOptions: { globals: globals.node },
  },
  {
    files: ['tests/browser/**/*.cjs'],
    // Playwright 的用例在 Node 中运行，传给 page.evaluate 的回调在页面中运行。
    languageOptions: {
      sourceType: 'commonjs',
      globals: {
        ...globals.node,
        window: 'readonly',
        document: 'readonly',
        getComputedStyle: 'readonly',
        innerWidth: 'readonly',
      },
    },
    rules: { '@typescript-eslint/no-require-imports': 'off' },
  },
  {
    files: ['clients/shared/**/*.{ts,vue}', '**/shared/**/*.{ts,vue}'],
    rules: {
      'no-restricted-imports': [
        'error',
        {
          patterns: [
            { regex: '(^|/)(admin|student)(/|$)', message: 'shared不能依赖两端业务实现。' },
          ],
        },
      ],
    },
  },
  {
    files: ['**/clients/src/{admin,student,shared}/**/*.vue'],
    ignores: ['**/student/components/ui/**'],
    rules: {
      'vue/no-restricted-syntax': ['error', clientControlRule],
      'no-restricted-globals': ['error', 'confirm', 'alert', 'prompt'],
      'no-restricted-properties': [
        'error',
        ...['confirm', 'alert', 'prompt'].map((property) => ({
          object: 'window',
          property,
          message: '使用当前端的确认弹窗。',
        })),
      ],
    },
  },
  {
    files: ['**/clients/src/admin/**/*.vue'],
    rules: {
      'vue/no-restricted-syntax': [
        'error',
        clientControlRule,
        {
          selector: "VElement[rawName='table']",
          message: '后台控件统一使用 Element Plus。',
        },
      ],
    },
  },
  prettier,
];
