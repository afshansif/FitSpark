import 'package:flutter/material.dart';

import 'api.dart';
import 'widgets.dart';

class ModelsPage extends StatelessWidget {
  const ModelsPage({super.key, required this.summary});
  final Json summary;

  Widget _table(List<String> head, List<List<String>> rows) => SingleChildScrollView(
        scrollDirection: Axis.horizontal,
        child: DataTable(
          columns: [for (final h in head) DataColumn(label: Text(h))],
          rows: [for (final r in rows) DataRow(cells: [for (final c in r) DataCell(Text(c))])],
        ),
      );

  @override
  Widget build(BuildContext context) {
    final models = summary['models'] as Json;
    final reg = models['regression'] as Json, cls = models['classification'] as Json;
    List<String> regRow(String name, Json m) =>
        [name, (m['rmse'] as num).toStringAsFixed(1), (m['mae'] as num).toStringAsFixed(1), (m['r2'] as num).toStringAsFixed(3)];
    String pct(Object? v) => '${((v as num) * 100).toStringAsFixed(1)}%';
    List<String> clsRow(String name, Json m) =>
        [name, pct(m['train']['accuracy']), pct(m['test']['accuracy']), pct(m['test']['f1'])];
    return PageBody(
      title: 'Models',
      subtitle: 'How good the predictions are, on sessions the models had not seen',
      children: [
        Panel(
          title: 'Calories burned: linear regression',
          note: 'RMSE and MAE are in kcal, lower is better. R² is best at 1.',
          child: _table(['Model', 'RMSE', 'MAE', 'R²'], [
            regRow('Before tuning', reg['before'] as Json),
            regRow('After tuning', reg['after'] as Json),
          ]),
        ),
        const SizedBox(height: 16),
        Panel(
          title: 'Workout type: classification',
          note: 'Guessing would be right about 25% of the time. The source data computes calories from the workout type, '
              'so a model that sees calories only decodes that formula. Without calories it is no better than guessing.',
          child: _table(['Model', 'Training accuracy', 'Test accuracy', 'Test F1'], [
            clsRow('Logistic regression', cls['logistic'] as Json),
            clsRow('Random forest', cls['forest'] as Json),
            clsRow('Logistic regression, no calories', cls['without_calories']['logistic'] as Json),
            clsRow('Random forest, no calories', cls['without_calories']['forest'] as Json),
          ]),
        ),
        const SizedBox(height: 16),
        const Panel(
          title: 'Limits',
          child: Text(
            'The public dataset was itself created rather than measured in gyms, so these results may not hold for real people. '
            'City, date, price and review columns were simulated for this project and are never used by the models. '
            'Nothing here is medical advice.',
          ),
        ),
      ],
    );
  }
}
