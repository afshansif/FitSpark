import 'package:flutter/material.dart';

import 'api.dart';
import 'widgets.dart';

class PredictPage extends StatefulWidget {
  const PredictPage({super.key, required this.api, required this.fields});
  final Api api;
  final Json fields;

  @override
  State<PredictPage> createState() => _PredictPageState();
}

class _PredictPageState extends State<PredictPage> {
  final _form = GlobalKey<FormState>();
  final _numbers = <String, TextEditingController>{};
  final _choices = <String, String>{};
  bool _workout = false, _busy = false;
  String? _error;
  Json? _result;

  Json get _numberFields => widget.fields['numbers'] as Json;
  Json get _choiceFields => widget.fields['choices'] as Json;
  List<String> get _needed => (widget.fields[_workout ? 'workout' : 'calories'] as List).cast<String>();

  @override
  void initState() {
    super.initState();
    _numberFields.forEach((k, v) => _numbers[k] = TextEditingController(text: '${v['default']}'));
    _choiceFields.forEach((k, v) => _choices[k] = (v as List).first as String);
  }

  @override
  void dispose() {
    for (final c in _numbers.values) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _predict() async {
    if (!_form.currentState!.validate()) return;
    setState(() {
      _busy = true;
      _error = null;
      _result = null;
    });
    final values = <String, dynamic>{
      for (final n in _needed) n: _choices[n] ?? double.parse(_numbers[n]!.text.trim()),
    };
    try {
      final r = _workout ? await widget.api.predictWorkout(values) : await widget.api.predictCalories(values);
      if (mounted) setState(() => _result = r);
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Widget _input(String name) {
    if (_choices.containsKey(name)) {
      final label = name.replaceAll('_', ' ');
      return DropdownButtonFormField<String>(
        key: ValueKey(name),
        initialValue: _choices[name],
        decoration: InputDecoration(labelText: label[0].toUpperCase() + label.substring(1)),
        items: [
          for (final o in (_choiceFields[name] as List).cast<String>()) DropdownMenuItem(value: o, child: Text(o)),
        ],
        onChanged: (v) => _choices[name] = v!,
      );
    }
    final f = _numberFields[name] as Json;
    final low = f['min'] as num, high = f['max'] as num;
    return TextFormField(
      key: ValueKey(name),
      controller: _numbers[name],
      keyboardType: const TextInputType.numberWithOptions(decimal: true),
      decoration: InputDecoration(labelText: f['label'] as String, helperText: '$low to $high'),
      validator: (t) {
        final v = double.tryParse((t ?? '').trim());
        if (v == null) return 'Enter a number';
        return v < low || v > high || v.isNaN ? 'Must be $low to $high' : null;
      },
    );
  }

  Widget _resultPanel(BuildContext context) {
    final text = Theme.of(context).textTheme;
    if (_error != null) {
      return Panel(title: 'No prediction', child: Text(_error!, style: TextStyle(color: Theme.of(context).colorScheme.error)));
    }
    final r = _result!;
    if (r.containsKey('calories')) {
      return Panel(
        title: 'Predicted calories burned',
        note: 'An estimate from linear regression, not medical advice',
        child: Text('${whole(r['calories'] as num)} kcal', style: text.displaySmall),
      );
    }
    final probs = (r['probabilities'] as Json).map((k, v) => MapEntry(k, (v as num).toDouble()));
    return Panel(
      title: 'Predicted workout type: ${r['workout_type']}',
      note: 'Probability from logistic regression. It works only because the source data computes calories from the type.',
      child: BarList(values: probs, max: 1, format: (v) => '${(v * 100).toStringAsFixed(1)}%'),
    );
  }

  @override
  Widget build(BuildContext context) {
    return PageBody(
      title: 'Predict',
      subtitle: 'Describe one session and let the trained Spark models answer',
      children: [
        SegmentedButton<bool>(
          segments: const [
            ButtonSegment(value: false, label: Text('Calories burned')),
            ButtonSegment(value: true, label: Text('Workout type')),
          ],
          selected: {_workout},
          onSelectionChanged: _busy
              ? null
              : (s) => setState(() {
                    _workout = s.first;
                    _result = _error = null;
                  }),
        ),
        const SizedBox(height: 16),
        Panel(
          title: 'Session details',
          child: Form(
            key: _form,
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Columns(minWidth: 220, children: [for (final n in _needed) _input(n)]),
              const SizedBox(height: 20),
              FilledButton(onPressed: _busy ? null : _predict, child: Text(_busy ? 'Predicting…' : 'Predict')),
            ]),
          ),
        ),
        const SizedBox(height: 16),
        if (_error != null || _result != null) _resultPanel(context),
      ],
    );
  }
}
