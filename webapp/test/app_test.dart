import 'dart:convert';

import 'package:fitspark_web/api.dart';
import 'package:fitspark_web/main.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

const _metrics = {'rmse': 1, 'mae': 1, 'r2': 0.5};
const _acc = {
  'train': {'accuracy': 0.8, 'f1': 0.8},
  'test': {'accuracy': 0.7, 'f1': 0.7},
};
const _summary = {
  'totals': {'sessions': 20000, 'avg_kcal': 1280.1, 'avg_hours': 1.26, 'avg_bpm': 143.7},
  'by_workout': [{'workout_type': 'Yoga', 'avg_kcal': 897.1}],
  'by_level': [{'experience_level': 1, 'avg_kcal': 900}],
  'by_month': [{'month': '2023-01', 'sessions': 500}],
  'by_city': [{'sim_city': 'Lahore', 'revenue': 5000000}],
  'models': {
    'regression': {'before': _metrics, 'after': _metrics},
    'classification': {
      'logistic': _acc,
      'forest': _acc,
      'without_calories': {'logistic': _acc, 'forest': _acc},
    },
  },
};
const _fields = {
  'numbers': {'age': {'label': 'Age', 'min': 18, 'max': 60, 'default': 30}},
  'choices': {'gender': ['Female', 'Male']},
  'calories': ['gender', 'age'],
  'workout': ['age'],
};

Api _api({int status = 200, Object reply = const {'calories': 1234.5}}) => Api(
      base: 'http://test',
      client: MockClient((r) async {
        final (code, body) = switch (r.url.path) {
          '/api/summary' => (200, _summary),
          '/api/fields' => (200, _fields),
          _ => (status, reply),
        };
        return http.Response(jsonEncode(body), code);
      }),
    );

void main() {
  Future<void> openPredict(WidgetTester t, Api api) async {
    await t.pumpWidget(FitSparkApp(api: api));
    await t.pumpAndSettle();
    await t.tap(find.text('Predict').first);
    await t.pumpAndSettle();
  }

  Finder button() => find.widgetWithText(FilledButton, 'Predict');

  testWidgets('dashboard shows figures and marks simulated ones', (t) async {
    await t.pumpWidget(FitSparkApp(api: _api()));
    await t.pumpAndSettle();
    expect(find.text('20,000'), findsOneWidget);
    expect(find.text('Simulated'), findsNWidgets(2));
  });

  testWidgets('predicts calories', (t) async {
    await openPredict(t, _api());
    await t.tap(button());
    await t.pumpAndSettle();
    expect(find.text('1,235 kcal'), findsOneWidget);
  });

  testWidgets('refuses a value outside the range', (t) async {
    await openPredict(t, _api());
    await t.enterText(find.byType(TextFormField), '500');
    await t.tap(button());
    await t.pumpAndSettle();
    expect(find.text('Must be 18 to 60'), findsOneWidget);
    expect(find.text('1,235 kcal'), findsNothing);
  });

  testWidgets('shows the message of a server error', (t) async {
    await openPredict(t, _api(status: 422, reply: {'detail': 'Age is wrong'}));
    await t.tap(button());
    await t.pumpAndSettle();
    expect(find.text('Age is wrong'), findsOneWidget);
  });

  testWidgets('works on a phone-sized screen', (t) async {
    t.view.physicalSize = const Size(375, 700);
    t.view.devicePixelRatio = 1;
    addTearDown(t.view.reset);
    await openPredict(t, _api());
    expect(find.byType(NavigationBar), findsOneWidget);
    expect(t.takeException(), isNull);
  });
}
