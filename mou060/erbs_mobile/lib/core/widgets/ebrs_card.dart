import 'package:flutter/material.dart';

import '../../app/theme/app_theme.dart';

class EbrsCard extends StatelessWidget {
  const EbrsCard({
    required this.child,
    this.padding = const EdgeInsets.all(EbrsSpacing.lg),
    super.key,
  });

  final Widget child;
  final EdgeInsetsGeometry padding;

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Padding(padding: padding, child: child),
    );
  }
}
