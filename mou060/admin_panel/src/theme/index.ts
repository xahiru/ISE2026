// ERBS Admin Dashboard - Theme Exports
export * from './colors';
export * from './spacing';

// CSS Variables for global use
export const cssVariables = `
  :root {
    /* Colors - Primary */
    --color-primary-pink: #E84478;
    --color-primary-pink-hover: #d63d6c;
    --color-primary-pink-light: #fce8ef;
    --color-primary-pink-dark: #c43a64;

    --color-coral-red: #E84454;
    --color-coral-red-hover: #d63d4d;
    --color-coral-red-light: #fce8e9;

    --color-primary-purple: #5252F4;
    --color-primary-purple-hover: #4747e0;
    --color-primary-purple-light: #e8e8fc;
    --color-primary-purple-dark: #4343c8;

    --color-deep-purple: #6A3CF3;
    --color-deep-purple-hover: #5a33d9;
    --color-deep-purple-light: #f0eaff;

    /* Colors - Background */
    --color-soft-pink-bg: #FDF1F3;
    --color-card-bg: #F4F4F4;
    --color-white: #FFFFFF;
    --color-page-bg: #FAFAFA;

    /* Colors - Text */
    --color-primary-text: #181818;
    --color-secondary-text: #969696;
    --color-tertiary-text: #BDBDBD;
    --color-inverse-text: #FFFFFF;
    --color-disabled-text: #CACACA;

    /* Colors - Border */
    --color-border: #E8E8E8;
    --color-border-light: #F0F0F0;
    --color-border-dark: #DCDCDC;

    /* Colors - Status */
    --color-success: #10B981;
    --color-success-light: #ECFDF5;
    --color-warning: #F59E0B;
    --color-warning-light: #FFFBE6;
    --color-error: #EF4444;
    --color-error-light: #FEF2F2;
    --color-info: #3B82F6;
    --color-info-light: #EFF6FF;

    /* Colors - Navigation */
    --color-inactive-nav: #BDBDBD;
    --color-active-nav-bg: #FDF1F3;
    --color-active-nav-text: #E84478;

    /* Bicycle Status Colors */
    --color-status-available: #10B981;
    --color-status-rented: #3B82F6;
    --color-status-maintenance: #F59E0B;
    --color-status-retired: #9CA3AF;

    /* Payment Status Colors */
    --color-payment-pending: #F59E0B;
    --color-payment-paid: #10B981;
    --color-payment-failed: #EF4444;
    --color-payment-cancelled: #9CA3AF;

    /* Rental Status Colors */
    --color-rental-active: #3B82F6;
    --color-rental-completed: #10B981;
    --color-rental-cancelled: #EF4444;

    /* Spacing */
    --spacing-xs: 0.25rem;
    --spacing-sm: 0.5rem;
    --spacing-md: 1rem;
    --spacing-lg: 1.5rem;
    --spacing-xl: 2rem;
    --spacing-2xl: 3rem;
    --spacing-3xl: 4rem;

    /* Border Radius */
    --radius-sm: 0.375rem;
    --radius-md: 0.5rem;
    --radius-lg: 0.75rem;
    --radius-xl: 1rem;
    --radius-full: 9999px;

    /* Typography */
    --font-family-sans: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    --font-family-mono: "JetBrains Mono", "Fira Code", monospace;

    --font-size-xs: 0.75rem;
    --font-size-sm: 0.875rem;
    --font-size-base: 1rem;
    --font-size-lg: 1.125rem;
    --font-size-xl: 1.25rem;
    --font-size-2xl: 1.5rem;
    --font-size-3xl: 1.875rem;
    --font-size-4xl: 2.25rem;

    --font-weight-normal: 400;
    --font-weight-medium: 500;
    --font-weight-semibold: 600;
    --font-weight-bold: 700;

    --line-height-tight: 1.25;
    --line-height-normal: 1.5;
    --line-height-relaxed: 1.75;

    /* Shadows */
    --shadow-sm: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
    --shadow-md: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
    --shadow-lg: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
    --shadow-xl: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04);

    /* Transitions */
    --transition-fast: 150ms ease;
    --transition-normal: 200ms ease;
    --transition-slow: 300ms ease;

    /* Z-Index */
    --z-dropdown: 100;
    --z-sticky: 200;
    --z-modal: 300;
    --z-popover: 400;
    --z-tooltip: 500;
    --z-toast: 600;
  }
`;

// Utility function to get CSS variable value
export const getCssVar = (name: string): string => {
  return `var(--${name})`;
};

// Component style helpers
export const componentStyles = {
  // Button variants
  button: {
    base: `
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: var(--spacing-sm);
      font-family: var(--font-family-sans);
      font-size: var(--font-size-sm);
      font-weight: var(--font-weight-medium);
      border-radius: var(--radius-md);
      padding: var(--spacing-sm) var(--spacing-md);
      transition: all var(--transition-fast);
      cursor: pointer;
      border: none;
      outline: none;
    `,
    primary: `
      background-color: var(--color-primary-pink);
      color: var(--color-inverse-text);
    `,
    primaryHover: `
      background-color: var(--color-primary-pink-hover);
    `,
    secondary: `
      background-color: var(--color-primary-purple);
      color: var(--color-inverse-text);
    `,
    secondaryHover: `
      background-color: var(--color-primary-purple-hover);
    `,
    outline: `
      background-color: transparent;
      color: var(--color-primary-pink);
      border: 1px solid var(--color-primary-pink);
    `,
    outlineHover: `
      background-color: var(--color-primary-pink-light);
    `,
    ghost: `
      background-color: transparent;
      color: var(--color-primary-text);
    `,
    ghostHover: `
      background-color: var(--color-card-bg);
    `,
    danger: `
      background-color: var(--color-coral-red);
      color: var(--color-inverse-text);
    `,
    dangerHover: `
      background-color: var(--color-coral-red-hover);
    `,
    disabled: `
      opacity: 0.5;
      cursor: not-allowed;
    `,
    sizes: {
      sm: 'padding: var(--spacing-xs) var(--spacing-sm); font-size: var(--font-size-xs);',
      md: 'padding: var(--spacing-sm) var(--spacing-md); font-size: var(--font-size-sm);',
      lg: 'padding: var(--spacing-md) var(--spacing-lg); font-size: var(--font-size-base);',
    },
  },

  // Input variants
  input: {
    base: `
      width: 100%;
      font-family: var(--font-family-sans);
      font-size: var(--font-size-sm);
      color: var(--color-primary-text);
      background-color: var(--color-white);
      border: 1px solid var(--color-border);
      border-radius: var(--radius-md);
      padding: var(--spacing-sm) var(--spacing-md);
      transition: all var(--transition-fast);
      outline: none;
    `,
    focus: `
      border-color: var(--color-primary-pink);
      box-shadow: 0 0 0 3px var(--color-primary-pink-light);
    `,
    error: `
      border-color: var(--color-error);
    `,
    errorFocus: `
      border-color: var(--color-error);
      box-shadow: 0 0 0 3px var(--color-error-light);
    `,
    disabled: `
      background-color: var(--color-card-bg);
      color: var(--color-disabled-text);
      cursor: not-allowed;
    `,
  },

  // Card variants
  card: {
    base: `
      background-color: var(--color-white);
      border: 1px solid var(--color-border);
      border-radius: var(--radius-lg);
      box-shadow: var(--shadow-sm);
    `,
    hover: `
      box-shadow: var(--shadow-md);
    `,
    padding: {
      sm: 'padding: var(--spacing-md);',
      md: 'padding: var(--spacing-lg);',
      lg: 'padding: var(--spacing-xl);',
    },
  },

  // Table variants
  table: {
    container: `
      width: 100%;
      overflow-x: auto;
      border-radius: var(--radius-lg);
      border: 1px solid var(--color-border);
    `,
    table: `
      width: 100%;
      border-collapse: collapse;
      font-size: var(--font-size-sm);
    `,
    th: `
      text-align: left;
      padding: var(--spacing-md);
      font-weight: var(--font-weight-semibold);
      color: var(--color-secondary-text);
      background-color: var(--color-card-bg);
      border-bottom: 1px solid var(--color-border);
      white-space: nowrap;
    `,
    td: `
      padding: var(--spacing-md);
      color: var(--color-primary-text);
      border-bottom: 1px solid var(--color-border-light);
      white-space: nowrap;
    `,
    trHover: `
      background-color: var(--color-page-bg);
    `,
  },

  // Badge variants
  badge: {
    base: `
      display: inline-flex;
      align-items: center;
      font-family: var(--font-family-sans);
      font-size: var(--font-size-xs);
      font-weight: var(--font-weight-medium);
      border-radius: var(--radius-full);
      padding: var(--spacing-xs) var(--spacing-sm);
    `,
    variants: {
      available: 'background-color: var(--color-success-light); color: var(--color-success);',
      rented: 'background-color: var(--color-info-light); color: var(--color-info);',
      maintenance: 'background-color: var(--color-warning-light); color: var(--color-warning);',
      retired: 'background-color: var(--color-card-bg); color: var(--color-tertiary-text);',
      pending: 'background-color: var(--color-warning-light); color: var(--color-warning);',
      paid: 'background-color: var(--color-success-light); color: var(--color-success);',
      failed: 'background-color: var(--color-error-light); color: var(--color-error);',
      cancelled: 'background-color: var(--color-card-bg); color: var(--color-tertiary-text);',
      active: 'background-color: var(--color-info-light); color: var(--color-info);',
      completed: 'background-color: var(--color-success-light); color: var(--color-success);',
      default: 'background-color: var(--color-card-bg); color: var(--color-secondary-text);',
    },
  },

  // Modal variants
  modal: {
    overlay: `
      position: fixed;
      inset: 0;
      background-color: rgba(0, 0, 0, 0.5);
      display: flex;
      align-items: center;
      justify-content: center;
      padding: var(--spacing-md);
      z-index: var(--z-modal);
      animation: fadeIn var(--transition-fast);
    `,
    content: `
      background-color: var(--color-white);
      border-radius: var(--radius-xl);
      box-shadow: var(--shadow-xl);
      max-width: 100%;
      max-height: 90vh;
      overflow: hidden;
      display: flex;
      flex-direction: column;
      animation: slideUp var(--transition-normal);
    `,
    header: `
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: var(--spacing-lg);
      border-bottom: 1px solid var(--color-border);
    `,
    body: `
      padding: var(--spacing-lg);
      overflow-y: auto;
      flex: 1;
    `,
    footer: `
      display: flex;
      align-items: center;
      justify-content: flex-end;
      gap: var(--spacing-sm);
      padding: var(--spacing-lg);
      border-top: 1px solid var(--color-border);
    `,
  },

  // Toast variants
  toast: {
    base: `
      display: flex;
      align-items: flex-start;
      gap: var(--spacing-sm);
      padding: var(--spacing-md);
      border-radius: var(--radius-md);
      box-shadow: var(--shadow-lg);
      font-family: var(--font-family-sans);
      font-size: var(--font-size-sm);
      min-width: 300px;
      max-width: 450px;
      animation: slideInRight var(--transition-normal);
    `,
    success: 'background-color: var(--color-success-light); color: var(--color-success); border-left: 4px solid var(--color-success);',
    error: 'background-color: var(--color-error-light); color: var(--color-error); border-left: 4px solid var(--color-error);',
    warning: 'background-color: var(--color-warning-light); color: var(--color-warning); border-left: 4px solid var(--color-warning);',
    info: 'background-color: var(--color-info-light); color: var(--color-info); border-left: 4px solid var(--color-info);',
  },
} as const;