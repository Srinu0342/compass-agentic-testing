import 'package:compass_app/config/dependencies.dart';
import 'package:compass_app/main.dart';
import 'package:compass_app/ui/activities/widgets/activities_screen.dart';
import 'package:compass_app/ui/booking/widgets/booking_screen.dart';
import 'package:compass_app/ui/core/ui/custom_checkbox.dart';
import 'package:compass_app/ui/core/ui/home_button.dart';
import 'package:compass_app/ui/home/widgets/home_screen.dart';
import 'package:compass_app/ui/results/widgets/result_card.dart';
import 'package:compass_app/ui/results/widgets/results_screen.dart';
import 'package:compass_app/ui/search_form/widgets/search_form_guests.dart';
import 'package:compass_app/ui/search_form/widgets/search_form_screen.dart';
import 'package:compass_app/ui/search_form/widgets/search_form_submit.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:provider/provider.dart';

import 'pick_dates.dart';

/// This Integration Test launches the Compass-App with the local configuration.
/// The app uses data from the assets folder to create a booking.
void main() {
  IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  group('end-to-end test with local data', () {
    testWidgets('should load app', (tester) async {
      // Load app widget.
      await tester.pumpWidget(
        MultiProvider(providers: providersLocal, child: const MainApp()),
      );
    });

    testWidgets('Open a booking', (tester) async {
      // Load app widget with local configuration
      await tester.pumpWidget(
        MultiProvider(providers: providersLocal, child: const MainApp()),
      );

      await tester.pumpAndSettle();

      // Home screen
      expect(find.byType(HomeScreen), findsOneWidget);
      await tester.pumpAndSettle();

      // Should show user name
      expect(find.text('Sofie\'s Trips'), findsOneWidget);

      // Tap on booking (Alaska is created by default)
      await tester.tap(find.text('Alaska, North America'));
      await tester.pumpAndSettle();

      // Should be at booking screen
      expect(find.byType(BookingScreen), findsOneWidget);
      expect(find.text('Alaska'), findsOneWidget);
    });

    testWidgets('Undo brings back a deleted trip', (tester) async {
      await tester.pumpWidget(
        MultiProvider(providers: providersLocal, child: const MainApp()),
      );
      await tester.pumpAndSettle();

      // Swipe the trip away
      await tester.drag(
        find.text('Alaska, North America'),
        const Offset(-1000, 0),
      );
      await tester.pumpAndSettle();
      expect(find.text('Alaska, North America'), findsNothing);
      expect(find.text('Booking deleted'), findsOneWidget);

      // Change my mind
      await tester.tap(find.text('Undo'));
      await tester.pumpAndSettle();

      // The trip is back, with its dates
      expect(find.text('Alaska, North America'), findsOneWidget);
      expect(find.text('1 Jan - 1 Feb'), findsOneWidget);

      // It still has its details
      await tester.tap(find.text('Alaska, North America'));
      await tester.pumpAndSettle();
      expect(find.byType(BookingScreen), findsOneWidget);
      expect(find.text('Alaska'), findsOneWidget);
      expect(find.text('Glacier Trekking and Ice Climbing'), findsOneWidget);
    });

    testWidgets('A deleted trip stays deleted without Undo', (tester) async {
      await tester.pumpWidget(
        MultiProvider(providers: providersLocal, child: const MainApp()),
      );
      await tester.pumpAndSettle();

      await tester.drag(
        find.text('Alaska, North America'),
        const Offset(-1000, 0),
      );
      await tester.pumpAndSettle();
      expect(find.text('Undo'), findsOneWidget);

      // Let the message go away by itself
      await tester.pump(const Duration(seconds: 9));
      await tester.pumpAndSettle();
      expect(find.text('Undo'), findsNothing);
      expect(find.text('Alaska, North America'), findsNothing);
    });

    testWidgets('Create booking', (tester) async {
      // Load app widget with local configuration
      await tester.pumpWidget(
        MultiProvider(providers: providersLocal, child: const MainApp()),
      );
      await tester.pumpAndSettle();

      // Home screen
      expect(find.byType(HomeScreen), findsOneWidget);
      await tester.pumpAndSettle();

      // Select create new booking
      await tester.tap(find.byKey(const ValueKey(bookingButtonKey)));
      await tester.pumpAndSettle();

      // Search destinations screen
      expect(find.byType(SearchFormScreen), findsOneWidget);

      // Select Europe because it is always the first result
      await tester.tap(find.text('Europe'), warnIfMissed: false);

      // Select dates
      await tester.tap(find.text('Add Dates'));
      await tester.pumpAndSettle();
      final today = DateTime.now();
      await pickDates(
        tester,
        start: today.add(const Duration(days: 1)),
        end: today.add(const Duration(days: 2)),
      );

      // Select guests
      await tester.tap(
        find.byKey(const ValueKey(addGuestsKey)),
        warnIfMissed: false,
      );

      // Refresh screen state
      await tester.pumpAndSettle();

      // Perform search and navigate to next screen
      await tester.tap(find.byKey(const ValueKey(searchFormSubmitButtonKey)));
      await tester.pumpAndSettle();

      // Results Screen
      expect(find.byType(ResultsScreen), findsOneWidget);

      // Amalfi Coast should be the first result for Europe
      // Tap and navigate to activities screen
      await tester.tap(find.byType(ResultCard).first);
      await tester.pumpAndSettle();

      // Activities Screen
      expect(find.byType(ActivitiesScreen), findsOneWidget);

      // Select one activity
      await tester.tap(find.byType(CustomCheckbox).first);
      await tester.pumpAndSettle();
      expect(find.text('1 selected'), findsOneWidget);

      // Submit selection
      await tester.tap(find.byKey(const ValueKey(confirmButtonKey)));
      await tester.pumpAndSettle();

      // Should be at booking screen
      expect(find.byType(BookingScreen), findsOneWidget);
      expect(find.text('Amalfi Coast'), findsOneWidget);

      // Navigate back home
      await tester.tap(find.byType(HomeButton));
      await tester.pumpAndSettle();

      // Home screen
      expect(find.byType(HomeScreen), findsOneWidget);
    });
  });
}
