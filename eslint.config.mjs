// SPDX-License-Identifier: GPL-3.0-or-later
import js from '@eslint/js';

export default [
    js.configs.recommended,
    {
        files: ['extension/**/*.js', 'tests/extension/**/*.mjs'],
        languageOptions: {
            ecmaVersion: 2024,
            sourceType: 'module',
            globals: {
                global: 'readonly',
                TextDecoder: 'readonly',
            },
        },
        rules: {
            'no-unused-vars': ['error', {argsIgnorePattern: '^_'}],
            'no-console': 'error',
            'eqeqeq': ['error', 'always'],
            'prefer-const': 'error',
            'no-var': 'error',
        },
    },
];
