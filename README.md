# Google Location History to GPX Converter

Google Location HistoryのJSONファイルをGPX形式に変換するスクリプトです。

## 機能

- Google Location HistoryのJSONファイルをGPX形式に変換
- 新旧両方のGoogle Takeout形式に対応
  - 旧形式: `locations`配列を含むJSON
  - 新形式: Timeline形式(visit/activityエントリを含む配列)
- 日付範囲でデータをフィルタリング
- 緯度・経度・タイムスタンプ・精度情報を保持
- 標準的なGPXフォーマットで出力(GPSデバイスやマッピングアプリで利用可能)

## 必要要件

- Python 3.6以上
- 標準ライブラリのみ使用(追加のインストール不要)

## 使い方

### 基本的な使い方

```bash
python location_history_to_gpx.py input.json output.gpx
```

### 日付範囲を指定

```bash
# 2024年1月1日から12月31日までのデータのみ変換
python location_history_to_gpx.py input.json output.gpx --start 2024-01-01 --end 2024-12-31

# 2024年6月1日以降のデータのみ変換
python location_history_to_gpx.py input.json output.gpx --start 2024-06-01

# 2024年12月31日までのデータのみ変換
python location_history_to_gpx.py input.json output.gpx --end 2024-12-31
```

### ヘルプを表示

```bash
python location_history_to_gpx.py --help
```

## 入力ファイル形式

Google TakeoutからエクスポートしたLocation History JSONファイルに対応しています。

### 新形式 (Timeline形式)

2024年以降のGoogle Takeoutで使用される形式:

```json
[
  {
    "startTime": "2024-01-01T12:00:00.000+09:00",
    "endTime": "2024-01-01T13:00:00.000+09:00",
    "visit": {
      "topCandidate": {
        "placeLocation": "geo:35.6812,139.7671"
      }
    }
  },
  {
    "startTime": "2024-01-01T13:00:00.000+09:00",
    "endTime": "2024-01-01T14:00:00.000+09:00",
    "activity": {
      "start": "geo:35.6812,139.7671",
      "end": "geo:35.6895,139.6917"
    }
  }
]
```

### 旧形式

従来のGoogle Takeout形式:

```json
{
  "locations": [
    {
      "timestampMs": "1234567890000",
      "latitudeE7": 123456789,
      "longitudeE7": 123456789,
      "accuracy": 20,
      "altitude": 100
    }
  ]
}
```

## 出力ファイル形式

標準的なGPX 1.1形式で出力されます。以下のアプリケーションで利用可能:

- Google Earth
- Garmin BaseCamp
- GPX Viewer
- 各種マッピングアプリ

## オプション

- `--start DATE`: 開始日(形式: YYYY-MM-DD)
- `--end DATE`: 終了日(形式: YYYY-MM-DD)
- `--version`: バージョン情報を表示
- `--help`: ヘルプメッセージを表示

## Google Location Historyのエクスポート方法

1. [Google Takeout](https://takeout.google.com/)にアクセス
2. 「選択を解除」をクリック
3. 「ロケーション履歴」(または「タイムライン」)を選択
4. 「次のステップ」→「エクスポートを作成」
5. ダウンロードしたZIPファイルを解凍
6. 以下のいずれかのファイルを使用:
   - 新形式: `location-history.json` または `Timeline.json`
   - 旧形式: `Location History.json`

## 注意事項

- 大きなJSONファイル(数百MB以上)の場合、処理に時間がかかることがあります
- 日付フィルタを使用することでファイルサイズを削減できます
- タイムスタンプは全てUTCで処理されます

## ライセンス

MIT License

## トラブルシューティング

### エラー: Invalid JSON file
- JSONファイルが破損している可能性があります
- ファイルが正しいGoogle Location History形式か確認してください

### エラー: No location data found
- JSONファイル内に`locations`配列が存在しない可能性があります
- ファイルの構造を確認してください

### 警告: No locations found within the specified date range
- 指定した日付範囲にデータが存在しません
- 日付範囲を広げるか、確認してください
