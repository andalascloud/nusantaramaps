# SDK quick starts

Semua contoh membaca `GET /api/v1/metrics/summary`. Atur `BASE_URL` ke host API Anda dan simpan key sebagai secret di aplikasi/server; jangan tanam API key privat ke binary mobile/browser karena dapat diekstrak. Untuk aplikasi mobile publik, gunakan token pengguna atau backend perantara dengan scope dan rotasi key.

## Kotlin (Android, OkHttp)

Dependency Gradle: `implementation("com.squareup.okhttp3:okhttp:4.12.0")`.

```kotlin
import okhttp3.OkHttpClient
import okhttp3.Request
import org.json.JSONObject

class GeoNusantara(private val baseUrl: String, private val apiKey: String) {
    private val client = OkHttpClient()
    fun summary(): JSONObject {
        val request = Request.Builder()
            .url("$baseUrl/api/v1/metrics/summary")
            .header("X-API-Key", apiKey).get().build()
        client.newCall(request).execute().use { response ->
            if (!response.isSuccessful) error("GeoNusantara HTTP ${response.code}")
            return JSONObject(response.body?.string() ?: error("Empty response"))
        }
    }
}
```

## Swift (URLSession)

```swift
import Foundation
struct GeoSummary: Decodable { let database: String; let postgis: String; let osm_tables: Int; let status: String }
struct GeoNusantara {
    let baseURL: URL; let apiKey: String
    func summary() async throws -> GeoSummary {
        let url = baseURL.appending(path: "api/v1/metrics/summary")
        var request = URLRequest(url: url); request.setValue(apiKey, forHTTPHeaderField: "X-API-Key")
        let (data, response) = try await URLSession.shared.data(for: request)
        guard let http = response as? HTTPURLResponse, (200..<300).contains(http.statusCode) else { throw URLError(.badServerResponse) }
        return try JSONDecoder().decode(GeoSummary.self, from: data)
    }
}
```

## Flutter / Dart (`http`)

Add `http: ^1.3.0` to `pubspec.yaml`.

```dart
import 'dart:convert';
import 'package:http/http.dart' as http;
class GeoNusantara {
  GeoNusantara(this.baseUrl, this.apiKey);
  final String baseUrl, apiKey;
  Future<Map<String, dynamic>> summary() async {
    final uri = Uri.parse('$baseUrl/api/v1/metrics/summary');
    final r = await http.get(uri, headers: {'X-API-Key': apiKey}).timeout(const Duration(seconds: 10));
    if (r.statusCode != 200) throw Exception('GeoNusantara HTTP ${r.statusCode}: ${r.body}');
    return jsonDecode(r.body) as Map<String, dynamic>;
  }
}
```

## Go (standard library)

```go
package geonusa
import (
  "context"
  "encoding/json"
  "fmt"
  "net/http"
  "time"
)
type Client struct { BaseURL, APIKey string; HTTP *http.Client }
type Summary struct { Database string `json:"database"`; PostGIS string `json:"postgis"`; OSMTables int `json:"osm_tables"`; Status string `json:"status"` }
func (c Client) Summary(ctx context.Context) (Summary, error) {
  client := c.HTTP; if client == nil { client = &http.Client{Timeout: 10*time.Second} }
  req, err := http.NewRequestWithContext(ctx, http.MethodGet, c.BaseURL+"/api/v1/metrics/summary", nil); if err != nil { return Summary{}, err }
  req.Header.Set("X-API-Key", c.APIKey)
  res, err := client.Do(req); if err != nil { return Summary{}, err }; defer res.Body.Close()
  if res.StatusCode != http.StatusOK { return Summary{}, fmt.Errorf("GeoNusantara HTTP %d", res.StatusCode) }
  var out Summary; err = json.NewDecoder(res.Body).Decode(&out); return out, err
}
```

## Python (`requests`)

```python
import os, requests
class GeoNusantara:
    def __init__(self, base_url: str, api_key: str):
        self.base_url, self.session = base_url.rstrip('/'), requests.Session()
        self.session.headers.update({'X-API-Key': api_key})
    def summary(self) -> dict:
        r = self.session.get(f'{self.base_url}/api/v1/metrics/summary', timeout=(3, 10))
        r.raise_for_status()
        return r.json()
client = GeoNusantara(os.environ['GEONUSA_URL'], os.environ['GEONUSA_API_KEY'])
print(client.summary())
```

Install with `python -m pip install requests`.

## Node.js (built-in fetch, Node 18+)

```js
export class GeoNusantara {
  constructor(baseUrl, apiKey) { this.baseUrl = baseUrl.replace(/\/$/, ''); this.apiKey = apiKey; }
  async summary() {
    const response = await fetch(`${this.baseUrl}/api/v1/metrics/summary`, {
      headers: { 'X-API-Key': this.apiKey }, signal: AbortSignal.timeout(10_000)
    });
    if (!response.ok) throw new Error(`GeoNusantara HTTP ${response.status}`);
    return response.json();
  }
}
```

Konfigurasi tile, MapLibre style dan atribusi dijelaskan di [API](API.md) dan [Deployment](DEPLOYMENT.md). Contoh bersifat sync/read-only; terapkan retry terbatas, timeout dan penanganan pembatalan sesuai pola aplikasi Anda.
