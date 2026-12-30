// ERBS Admin Dashboard - Theme Colors
// Matching the Flutter mobile app design system

export const colors = {
  // Primary brand colors
  primaryPink: '#E84478',
  primaryPinkHover: '#d63d6c',
  primaryPinkLight: '#fce8ef',
  primaryPinkDark: '#c43a64',

  coralRed: '#E84454',
  coralRedHover: '#d63d4d',
  coralRedLight: '#fce8e9',

  primaryPurple: '#5252F4',
  primaryPurpleHover: '#4747e0',
  primaryPurpleLight: '#e8e8fc',
  primaryPurpleDark: '#4343c8',

  deepPurple: '#6A3CF3',
  deepPurpleHover: '#5a33d9',
  deepPurpleLight: '#f0eaff',

  // Background colors
  softPinkBackground: '#FDF1F3',
  cardBackground: '#F4F4F4',
  white: '#FFFFFF',
  pageBackground: '#FAFAFA',

  // Text colors
  primaryText: '#181818',
  secondaryText: '#969696',
  tertiaryText: '#BDBDBD',
  inverseText: '#FFFFFF',
  disabledText: '#CACACA',

  // Border colors
  border: '#E8E8E8',
  borderLight: '#F0F0F0',
  borderDark: '#DCDCDC',

  // Status colors
  success: '#10B981',
  successLight: '#ECFDF5',
  warning: '#F59E0B',
  warningLight: '#FFFBE6',
  error: '#EF4444',
  errorLight: '#FEF2F2',
  info: '#3B82F6',
  infoLight: '#EFF6FF',

  // Navigation
  inactiveNavigation: '#BDBDBD',
  activeNavigationBg: '#FDF1F3',
  activeNavigationText: '#E84478',

  // Shadows
  shadowSm: '0 1px 2px 0 rgba(0, 0, 0, 0.05)',
  shadowMd: '0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06)',
  shadowLg: '0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05)',
  shadowXl: '0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04)',

  // Bicycle status colors
  statusAvailable: '#10B981',
  statusRented: '#3B82F6',
  statusMaintenance: '#F59E0B',
  statusRetired: '#9CA3AF',

  // Payment status colors
  paymentPending: '#F59E0B',
  paymentPaid: '#10B981',
  paymentFailed: '#EF4444',
  paymentCancelled: '#9CA3AF',

  // Rental status colors
  rentalActive: '#3B82F6',
  rentalCompleted: '#10B981',
  rentalCancelled: '#EF4444',
} as const;

export type ColorKey = keyof typeof colors;