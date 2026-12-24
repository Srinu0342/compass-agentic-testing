import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

/// Picks a start and end date in the open date picker, then saves.
///
/// Finds each day by its full date, because the picker shows several months
/// and a day number alone could match the wrong one.
Future<void> pickDates(
  WidgetTester tester, {
  required DateTime start,
  required DateTime end,
}) async {
  final semantics = tester.ensureSemantics();
  await tester.pumpAndSettle();
  final localizations = MaterialLocalizations.of(
    tester.element(find.text('Save')),
  );
  for (final date in [start, end]) {
    final day = find.bySemanticsLabel(
      RegExp(RegExp.escape(localizations.formatFullDate(date))),
    );
    await tester.ensureVisible(day);
    await tester.pumpAndSettle();
    await tester.tap(day);
    await tester.pumpAndSettle();
  }
  semantics.dispose();
  await tester.tap(find.text('Save'));
  await tester.pumpAndSettle();
}
