import 'package:flutter/material.dart';

import 'api.dart';
import 'widgets.dart';

Map<String, double> _pick(Json summary, String table, String key, String value) => {
      for (final row in summary[table] as List)
        '${row[key]}': (row[value] as num).toDouble(),
    };

class DashboardPage extends StatelessWidget {
  const DashboardPage({super.key, required this.summary});
  final Json summary;

  @override
  Widget build(BuildContext context) {
    final totals = summary['totals'] as Json;
    final levels = _pick(summary, 'by_level', 'experience_level', 'avg_kcal');
    return PageBody(
      title: 'Dashboard',
      subtitle: 'What the workout sessions show, summarised by Spark',
      children: [
        Columns(minWidth: 200, children: [
          StatTile(label: 'Sessions', value: whole(totals['sessions'] as num)),
          StatTile(label: 'Average calories burned', value: '${whole(totals['avg_kcal'] as num)} kcal'),
          StatTile(label: 'Average duration', value: '${(totals['avg_hours'] as num).toStringAsFixed(2)} h'),
          StatTile(label: 'Average heart rate', value: '${whole(totals['avg_bpm'] as num)} bpm'),
        ]),
        const SizedBox(height: 16),
        Columns(children: [
          Panel(
            title: 'Calories by workout type',
            note: 'Average kcal per session',
            child: BarList(values: _pick(summary, 'by_workout', 'workout_type', 'avg_kcal'), format: whole),
          ),
          Panel(
            title: 'Calories by experience level',
            note: 'Average kcal per session; 1 is beginner, 3 is expert',
            child: BarList(values: {for (final e in levels.entries) 'Level ${e.key}': e.value}, format: whole),
          ),
          Panel(
            title: 'Revenue by city',
            note: 'Million PKR',
            simulated: true,
            child: BarList(
              values: _pick(summary, 'by_city', 'sim_city', 'revenue'),
              format: (v) => (v / 1e6).toStringAsFixed(1),
            ),
          ),
          Panel(
            title: 'Sessions by month',
            note: 'Hover a column for its value',
            simulated: true,
            child: ColumnStrip(values: _pick(summary, 'by_month', 'month', 'sessions'), unit: 'sessions'),
          ),
        ]),
      ],
    );
  }
}
