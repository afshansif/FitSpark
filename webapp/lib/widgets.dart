import 'package:flutter/material.dart';

/// 12345.6 -> "12,346"
String whole(num n) =>
    n.round().toString().replaceAllMapped(RegExp(r'(\d)(?=(\d{3})+$)'), (m) => '${m[1]},');

/// Centred, scrollable page with a title.
class PageBody extends StatelessWidget {
  const PageBody({super.key, required this.title, required this.subtitle, required this.children});
  final String title, subtitle;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    return SingleChildScrollView(
      padding: const EdgeInsets.all(24),
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 1080),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(title, style: text.headlineMedium),
            const SizedBox(height: 4),
            Text(subtitle, style: text.bodyLarge),
            const SizedBox(height: 24),
            ...children,
          ]),
        ),
      ),
    );
  }
}

/// Places children in equal columns, or in fewer columns on a narrow screen.
class Columns extends StatelessWidget {
  const Columns({super.key, required this.children, this.minWidth = 420});
  final List<Widget> children;
  final double minWidth;

  @override
  Widget build(BuildContext context) => LayoutBuilder(builder: (context, box) {
        const gap = 16.0;
        final n = ((box.maxWidth + gap) / (minWidth + gap)).floor().clamp(1, children.length);
        final width = (box.maxWidth - gap * (n - 1)) / n;
        return Wrap(
          spacing: gap,
          runSpacing: gap,
          children: [for (final c in children) SizedBox(width: width.floorToDouble(), child: c)],
        );
      });
}

class Panel extends StatelessWidget {
  const Panel({super.key, required this.title, required this.child, this.note, this.simulated = false});
  final String title;
  final String? note;
  final bool simulated;
  final Widget child;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Expanded(child: Text(title, style: theme.textTheme.titleMedium)),
            if (simulated)
              const Tooltip(
                message: 'Made up for this project; not real gym data',
                child: Chip(label: Text('Simulated'), visualDensity: VisualDensity.compact),
              ),
          ]),
          if (note != null) Text(note!, style: theme.textTheme.bodySmall),
          const SizedBox(height: 16),
          child,
        ]),
      ),
    );
  }
}

class StatTile extends StatelessWidget {
  const StatTile({super.key, required this.label, required this.value});
  final String label, value;

  @override
  Widget build(BuildContext context) {
    final text = Theme.of(context).textTheme;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(label, style: text.bodyMedium),
          const SizedBox(height: 4),
          Text(value, style: text.headlineSmall),
        ]),
      ),
    );
  }
}

/// Horizontal bars from zero, each labelled with its value.
class BarList extends StatelessWidget {
  const BarList({super.key, required this.values, required this.format, this.max});
  final Map<String, double> values;
  final String Function(double) format;
  final double? max;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final top = max ?? values.values.fold<double>(0, (a, b) => a > b ? a : b);
    return Column(children: [
      for (final e in values.entries)
        Tooltip(
          message: '${e.key}: ${format(e.value)}',
          child: Padding(
            padding: const EdgeInsets.symmetric(vertical: 6),
            child: Row(children: [
              SizedBox(width: 96, child: Text(e.key, style: theme.textTheme.bodyMedium)),
              Expanded(
                child: Align(
                  alignment: Alignment.centerLeft,
                  child: FractionallySizedBox(
                    widthFactor: top == 0 ? 0 : (e.value / top).clamp(0.0, 1.0),
                    child: Container(
                      height: 14,
                      decoration: BoxDecoration(
                        color: theme.colorScheme.primary,
                        borderRadius: const BorderRadius.horizontal(right: Radius.circular(4)),
                      ),
                    ),
                  ),
                ),
              ),
              SizedBox(width: 72, child: Text(format(e.value), textAlign: TextAlign.right, style: theme.textTheme.bodyMedium)),
            ]),
          ),
        ),
    ]);
  }
}

/// One thin column for each period. Hover a column to see its value.
class ColumnStrip extends StatelessWidget {
  const ColumnStrip({super.key, required this.values, required this.unit});
  final Map<String, double> values;
  final String unit;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final keys = values.keys.toList();
    final top = values.values.fold<double>(1, (a, b) => a > b ? a : b);
    return Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
      Text('Highest: ${whole(top)} $unit', style: theme.textTheme.bodySmall),
      const SizedBox(height: 8),
      SizedBox(
        height: 150,
        child: Row(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          for (final k in keys)
            Expanded(
              child: Tooltip(
                message: '$k: ${whole(values[k]!)} $unit',
                child: Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 1),
                  child: Align(
                    alignment: Alignment.bottomCenter,
                    child: FractionallySizedBox(
                      heightFactor: values[k]! / top,
                      child: Container(
                        decoration: BoxDecoration(
                          color: theme.colorScheme.primary,
                          borderRadius: const BorderRadius.vertical(top: Radius.circular(3)),
                        ),
                      ),
                    ),
                  ),
                ),
              ),
            ),
        ]),
      ),
      const Divider(height: 1),
      const SizedBox(height: 4),
      if (keys.isNotEmpty)
        Row(mainAxisAlignment: MainAxisAlignment.spaceBetween, children: [
          Text(keys.first, style: theme.textTheme.bodySmall),
          Text(keys.last, style: theme.textTheme.bodySmall),
        ]),
    ]);
  }
}
