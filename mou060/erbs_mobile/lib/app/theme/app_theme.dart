import 'package:flutter/material.dart';

abstract final class EbrsColors {
  static const primaryPink = Color(0xFFE84478);
  static const coralRed = Color(0xFFE84454);
  static const primaryPurple = Color(0xFF5252F4);
  static const deepPurple = Color(0xFF6A3CF3);
  static const softPink = Color(0xFFFDF1F3);
  static const cardBackground = Color(0xFFF4F4F4);
  static const white = Color(0xFFFFFFFF);
  static const primaryText = Color(0xFF181818);
  static const secondaryText = Color(0xFF595959);
  static const placeholder = Color(0xFF969696);
  static const border = Color(0xFFE8E8E8);
  static const inactiveNavigation = Color(0xFFBDBDBD);
  static const successBackground = Color(0xFFEBF9F0);
  static const successText = Color(0xFF146C38);
  static const warningBackground = Color(0xFFFFF5E5);
  static const warningText = Color(0xFF8A4B00);
  static const errorBackground = Color(0xFFFDECEC);
  static const errorText = Color(0xFFB71D2D);
  static const purpleTint = Color(0xFFF1F1FE);
}

abstract final class EbrsSpacing {
  static const xs = 4.0;
  static const sm = 8.0;
  static const md = 12.0;
  static const lg = 16.0;
  static const page = 20.0;
  static const xl = 24.0;
  static const xxl = 32.0;
}

abstract final class EbrsRadius {
  static const small = 12.0;
  static const medium = 14.0;
  static const large = 20.0;
  static const extraLarge = 24.0;
}

abstract final class EbrsTheme {
  static ThemeData get light {
    final colorScheme = ColorScheme.light(
      primary: EbrsColors.primaryPink,
      onPrimary: EbrsColors.white,
      secondary: EbrsColors.primaryPurple,
      onSecondary: EbrsColors.white,
      surface: EbrsColors.white,
      onSurface: EbrsColors.primaryText,
      error: EbrsColors.errorText,
      onError: EbrsColors.white,
    );

    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.light,
      colorScheme: colorScheme,
      scaffoldBackgroundColor: EbrsColors.softPink,
      fontFamily: 'Roboto',
      textTheme: const TextTheme(
        displayLarge: TextStyle(
          fontSize: 32,
          fontWeight: FontWeight.w700,
          height: 1.25,
          letterSpacing: -0.25,
          color: EbrsColors.primaryText,
        ),
        headlineLarge: TextStyle(
          fontSize: 28,
          fontWeight: FontWeight.w700,
          height: 1.21,
          letterSpacing: -0.3,
          color: EbrsColors.primaryText,
        ),
        headlineMedium: TextStyle(
          fontSize: 20,
          fontWeight: FontWeight.w600,
          height: 1.4,
          letterSpacing: -0.2,
          color: EbrsColors.primaryText,
        ),
        titleLarge: TextStyle(
          fontSize: 17,
          fontWeight: FontWeight.w600,
          height: 1.41,
          letterSpacing: -0.1,
          color: EbrsColors.primaryText,
        ),
        labelLarge: TextStyle(
          fontSize: 15,
          fontWeight: FontWeight.w600,
          height: 1.33,
          color: EbrsColors.primaryText,
        ),
        bodyLarge: TextStyle(
          fontSize: 15,
          fontWeight: FontWeight.w400,
          height: 1.47,
          color: EbrsColors.primaryText,
        ),
        bodyMedium: TextStyle(
          fontSize: 13,
          fontWeight: FontWeight.w400,
          height: 1.38,
          color: EbrsColors.secondaryText,
        ),
        labelMedium: TextStyle(
          fontSize: 12,
          fontWeight: FontWeight.w500,
          height: 1.33,
          color: EbrsColors.secondaryText,
        ),
      ),
      appBarTheme: const AppBarTheme(
        backgroundColor: EbrsColors.softPink,
        foregroundColor: EbrsColors.primaryText,
        elevation: 0,
        centerTitle: false,
        scrolledUnderElevation: 0,
      ),
      cardTheme: CardThemeData(
        color: EbrsColors.white,
        elevation: 0,
        margin: EdgeInsets.zero,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(EbrsRadius.large),
          side: const BorderSide(color: EbrsColors.border),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: EbrsColors.white,
        contentPadding: const EdgeInsets.symmetric(
          horizontal: EbrsSpacing.lg,
          vertical: EbrsSpacing.md,
        ),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(EbrsRadius.medium),
          borderSide: const BorderSide(color: EbrsColors.border),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(EbrsRadius.medium),
          borderSide: const BorderSide(color: EbrsColors.border),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(EbrsRadius.medium),
          borderSide: const BorderSide(
            color: EbrsColors.primaryPink,
            width: 1.5,
          ),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: const Size.fromHeight(48),
          backgroundColor: EbrsColors.primaryPink,
          foregroundColor: EbrsColors.white,
          textStyle: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(EbrsRadius.medium),
          ),
        ),
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: EbrsColors.white,
        indicatorColor: EbrsColors.softPink,
        elevation: 0,
        labelTextStyle: WidgetStateProperty.resolveWith((states) {
          final color = states.contains(WidgetState.selected)
              ? EbrsColors.primaryPink
              : EbrsColors.secondaryText;
          return TextStyle(
            color: color,
            fontSize: 12,
            fontWeight: FontWeight.w500,
          );
        }),
        iconTheme: WidgetStateProperty.resolveWith((states) {
          final color = states.contains(WidgetState.selected)
              ? EbrsColors.primaryPink
              : EbrsColors.inactiveNavigation;
          return IconThemeData(color: color);
        }),
      ),
    );
  }
}
