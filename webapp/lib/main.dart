import 'package:flutter/material.dart';

import 'api.dart';
import 'dashboard_page.dart';
import 'models_page.dart';
import 'predict_page.dart';

void main() => runApp(FitSparkApp(api: Api()));

ThemeData _theme(Brightness b) => ThemeData(
      colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF2A7F8E), brightness: b),
      inputDecorationTheme: const InputDecorationTheme(border: OutlineInputBorder()),
      cardTheme: const CardThemeData(margin: EdgeInsets.zero),
    );

class FitSparkApp extends StatelessWidget {
  const FitSparkApp({super.key, required this.api});
  final Api api;

  @override
  Widget build(BuildContext context) => MaterialApp(
        title: 'FitSpark',
        debugShowCheckedModeBanner: false,
        theme: _theme(Brightness.light),
        darkTheme: _theme(Brightness.dark),
        home: Shell(api: api),
      );
}

class Shell extends StatefulWidget {
  const Shell({super.key, required this.api});
  final Api api;

  @override
  State<Shell> createState() => _ShellState();
}

class _ShellState extends State<Shell> {
  static const _pages = [
    (Icons.bar_chart, 'Dashboard'),
    (Icons.calculate_outlined, 'Predict'),
    (Icons.fact_check_outlined, 'Models'),
  ];
  int _page = 0;
  late Future<List<Json>> _data = _load();

  Future<List<Json>> _load() => Future.wait([widget.api.summary(), widget.api.fields()]);

  @override
  Widget build(BuildContext context) {
    final wide = MediaQuery.sizeOf(context).width >= 720;
    void go(int i) => setState(() => _page = i);
    final content = FutureBuilder(
      future: _data,
      builder: (context, snap) {
        if (snap.hasError && snap.connectionState == ConnectionState.done) {
          return Center(
            child: Column(mainAxisSize: MainAxisSize.min, children: [
              Text('${snap.error}', textAlign: TextAlign.center),
              const SizedBox(height: 16),
              FilledButton(
                onPressed: () => setState(() {
                  _data = _load();
                }),
                child: const Text('Try again'),
              ),
            ]),
          );
        }
        if (!snap.hasData) return const Center(child: CircularProgressIndicator());
        final [summary, fields] = snap.data!;
        // IndexedStack keeps the form as it was when the user changes page.
        return IndexedStack(index: _page, children: [
          DashboardPage(summary: summary),
          PredictPage(api: widget.api, fields: fields),
          ModelsPage(summary: summary),
        ]);
      },
    );
    return Scaffold(
      appBar: AppBar(title: const Text('FitSpark')),
      body: wide
          ? Row(children: [
              NavigationRail(
                selectedIndex: _page,
                onDestinationSelected: go,
                labelType: NavigationRailLabelType.all,
                destinations: [for (final (icon, label) in _pages) NavigationRailDestination(icon: Icon(icon), label: Text(label))],
              ),
              const VerticalDivider(width: 1),
              Expanded(child: content),
            ])
          : content,
      bottomNavigationBar: wide
          ? null
          : NavigationBar(
              selectedIndex: _page,
              onDestinationSelected: go,
              destinations: [for (final (icon, label) in _pages) NavigationDestination(icon: Icon(icon), label: label)],
            ),
    );
  }
}
