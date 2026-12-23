// Copyright 2024 The Flutter team. All rights reserved.
// Use of this source code is governed by a BSD-style license that can be
// found in the LICENSE file.

import 'package:material_ui/material_ui.dart';

/// Shown in place of a photo that can't be loaded.
///
/// The colour comes from [seed], so the same place always looks the same.
class PhotoPlaceholder extends StatelessWidget {
  const PhotoPlaceholder({super.key, required this.seed, this.iconSize = 40});

  final String seed;
  final double iconSize;

  @override
  Widget build(BuildContext context) {
    final hue = seed.codeUnits.fold(0, (sum, unit) => sum * 31 + unit) % 360;
    Color shade(double lightness) =>
        HSLColor.fromAHSL(1, hue.toDouble(), 0.45, lightness).toColor();

    return DecoratedBox(
      decoration: BoxDecoration(
        gradient: LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [shade(0.6), shade(0.35)],
        ),
      ),
      child: Center(
        child: ExcludeSemantics(
          child: Icon(
            Icons.landscape_outlined,
            size: iconSize,
            color: Colors.white70,
          ),
        ),
      ),
    );
  }
}
