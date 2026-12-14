# movie-phrases

映画の名場面に登場する「日常会話でそのまま使い回せる実用フレーズ」を作品ごとに厳選した、**1作品＝約25分（80フレーズ・2部構成）**の聞き流しWebアプリ＆動画制作リポジトリです。

## 特徴
- **1作品・厳選80フレーズ（8チャプター × 10フレーズ）**
  - **Part 1（約15分）**：日英聞き流し本編（原語 → 日本語訳 → 原語×2）
  - **Part 2（約10分）**：原語のみ復習・シャドーイング
- **シネマティックWebプレイヤー**
  - ブラウザの音声合成（Web Speech API）による即座の聞き流し再生＆Part 1 / Part 2 モード切替
  - 将来のMP3直結再生にも対応
- **多言語拡張設計（Tier 1 → Tier 2 → Tier 3）**
  - 英語・韓国語をはじめ、映画文化が豊かな言語圏へ順次拡張可能なJSONスキーマ

## 関連ドキュメント（自動同期）
- 全体設計書：`/Users/arasuke/Sync/AntigravityProjects/movie-phrases/docs/blueprint.md`
- 週末重タスクキュー（オマージュサムネ生成予約）：`/Users/arasuke/Sync/Obsidian/00_Keep/📊AIエージェントに週末なげるタスクリスト.md`

## ローカルプレビュー
```bash
cd /Users/arasuke/AntigravityProjects/01_プロジェクト/movie-phrases
python3 -m http.server 8787
```

## 音声・Full HD動画・サムネ自動生成
```bash
python3 scripts/generate_movie_media.py --lang en --slug the-shawshank-redemption
```
