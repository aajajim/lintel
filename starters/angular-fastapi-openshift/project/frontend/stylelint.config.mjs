// A component style names a colour, a space or a type size; src/app/theme gives them a value.
export default {
  plugins: ['stylelint-declaration-strict-value'],
  rules: {
    'scale-unlimited/declaration-strict-value': [
      [
        '/color$/',
        'background',
        'fill',
        'stroke',
        'font',
        'font-size',
        '/^(margin|padding)/',
        'gap',
        'border-radius',
      ],
      {
        ignoreValues: [
          '0',
          'auto',
          'inherit',
          'transparent',
          'currentColor',
          '/^(var\\(--[a-z0-9-]+\\)|0|auto)( (var\\(--[a-z0-9-]+\\)|0|auto))*$/',
        ],
        disableFix: true,
      },
    ],
    'color-no-hex': true,
    'color-named': 'never',
  },
};
