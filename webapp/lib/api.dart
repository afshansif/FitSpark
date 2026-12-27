import 'dart:convert';

import 'package:http/http.dart' as http;

typedef Json = Map<String, dynamic>;

/// An error whose message can be shown to the user as it is.
class ApiException implements Exception {
  ApiException(this.message);
  final String message;
  @override
  String toString() => message;
}

/// Talks to apps/api.py. By default the API serves this app, so both share one address.
class Api {
  Api({http.Client? client, this.base = const String.fromEnvironment('API_URL')})
      : _client = client ?? http.Client();

  final http.Client _client;
  final String base;

  Future<Json> summary() => _send(() => _client.get(_uri('/api/summary')));
  Future<Json> fields() => _send(() => _client.get(_uri('/api/fields')));

  Future<Json> predictCalories(Json values) => _post('/api/predict/calories', values);
  Future<Json> predictWorkout(Json values) => _post('/api/predict/workout?model=logistic', values);

  Uri _uri(String path) => base.isEmpty ? Uri.base.resolve(path) : Uri.parse('$base$path');

  Future<Json> _post(String path, Json body) => _send(() => _client.post(_uri(path),
      headers: {'Content-Type': 'application/json'}, body: jsonEncode(body)));

  Future<Json> _send(Future<http.Response> Function() request) async {
    final http.Response r;
    try {
      r = await request().timeout(const Duration(seconds: 30));
    } catch (_) {
      throw ApiException('The FitSpark server cannot be reached. Start it with: python apps/api.py');
    }
    Object? data;
    try {
      data = jsonDecode(utf8.decode(r.bodyBytes));
    } on FormatException {
      data = null;
    }
    if (r.statusCode == 200 && data is Json) return data;
    final detail = data is Json ? data['detail'] : null;
    throw ApiException(detail is String ? detail : 'The server answered with an error (${r.statusCode}).');
  }
}
