---
created: 2025-10-24
tags: [meta, reference]
---

# タグマスターリスト

このファイルはObsidian Vaultで使用する標準化されたタグの定義です。
Claude Codeはこのリストを参照してコンテンツの自動分類を行います。

## 技術カテゴリ

### AI・機械学習
- `#ai-development` - AI開発全般
- `#ai-tools` - AI開発ツール（Claude Code、ChatGPT等）
- `#prompt-engineering` - プロンプトエンジニアリング
- `#mcp` - Model Context Protocol関連

### Web開発
- `#web-dev` - Web開発全般
- `#frontend` - フロントエンド開発
- `#backend` - バックエンド開発
- `#fullstack` - フルスタック開発

### フレームワーク・ライブラリ
- `#nextjs` - Next.js
- `#react` - React
- `#typescript` - TypeScript
- `#javascript` - JavaScript
- `#prisma` - Prisma ORM
- `#tailwindcss` - TailwindCSS
- `#nodejs` - Node.js

### データベース
- `#postgresql` - PostgreSQL
- `#database` - データベース全般
- `#orm` - ORM全般

### インフラ・DevOps
- `#cloudflare` - Cloudflare（Workers、Pages等）
- `#vercel` - Vercel
- `#docker` - Docker
- `#ci-cd` - CI/CD

## ツール

### 開発環境
- `#vscode` - Visual Studio Code
- `#git` - Git
- `#github` - GitHub

### ナレッジ管理
- `#obsidian` - Obsidian
- `#knowledge-management` - ナレッジ管理全般

### テスト・品質管理
- `#testing` - テスト全般
- `#e2e` - E2Eテスト
- `#eslint` - ESLint
- `#code-quality` - コード品質

## コンテンツタイプ

### 情報源の種類
- `#tutorial` - チュートリアル
- `#documentation` - 公式ドキュメント
- `#case-study` - 事例研究
- `#article` - 記事
- `#video` - 動画コンテンツ
- `#book` - 書籍
- `#reference` - リファレンス資料

### 学習・理解
- `#learning` - 学習中の内容
- `#concept` - 概念・理論
- `#best-practice` - ベストプラクティス
- `#pattern` - デザインパターン
- `#troubleshooting` - トラブルシューティング

## ワークフロー

### ステータス
- `#inbox` - 未処理（00_inbox/）
- `#unprocessed` - 未分類
- `#pending` - 保留中
- `#in-progress` - 進行中
- `#completed` - 完了
- `#archived` - アーカイブ済み

### 作業タイプ
- `#daily` - 日次作業記録
- `#weekly` - 週次レビュー
- `#work-log` - 作業ログ
- `#research` - 調査・リサーチ
- `#investigation` - 深掘り調査
- `#planning` - 計画・設計
- `#review` - レビュー

### プロジェクト
- `#web-creation` - web_creationプロジェクト
- `#personal-project` - 個人プロジェクト

## 問題・課題

### イシュータイプ
- `#bug` - バグ
- `#issue` - 課題
- `#question` - 質問
- `#idea` - アイデア
- `#improvement` - 改善提案

### 優先度
- `#high-priority` - 高優先度
- `#medium-priority` - 中優先度
- `#low-priority` - 低優先度

## 特殊タグ

### メタ情報
- `#meta` - メタ情報（このファイル等）
- `#template` - テンプレートファイル
- `#index` - インデックスファイル

### Claude Code連携
- `#auto-generated` - Claude Codeが自動生成
- `#context7` - Context7 MCPで参照
- `#memory` - Memory MCPに記録
- `#vision-docs` - obsidian/02_context/web_creation/関連

## タグ使用ガイドライン

### 1. 複数タグの組み合わせ
各ノートには複数のタグを付与できます。以下の組み合わせを推奨：
- **技術カテゴリ + コンテンツタイプ + ステータス**
  例: `#nextjs #tutorial #in-progress`
- **ツール + ワークフロー + プロジェクト**
  例: `#obsidian #research #web-creation`

### 2. 階層的な分類
より具体的なタグを優先しますが、必要に応じて上位カテゴリも併記：
- `#nextjs` → `#frontend` → `#web-dev`
- `#prisma` → `#orm` → `#database`

### 3. ステータスタグの更新
ノートの進捗に応じてステータスタグを更新：
- `#inbox` → `#in-progress` → `#completed`
- `#pending` → `#in-progress` → `#archived`

### 4. Claude Codeによる自動タグ付け
Claude Codeは以下の場合に自動的にタグを提案・付与します：
- inbox-template.mdから新規ノート作成時
- daily-template.mdでの作業記録時
- research-template.mdでの調査依頼時
- 00_inbox/の自動整理時

### 5. 新しいタグの追加
新しいタグが必要な場合：
1. このtag-list.mdに追加
2. 適切なカテゴリに分類
3. 使用ガイドラインを更新（必要に応じて）

## 参考情報

### タグ命名規則
- すべて小文字
- 単語の区切りはハイフン `-`
- 日本語は使用しない（検索性のため）
- 略語は一般的なもののみ（例: `#ci-cd`, `#orm`）

### 関連ファイル
- [daily-template.md](../_templates/daily-template.md)
- [inbox-template.md](../_templates/inbox-template.md)
- [weekly-template.md](../_templates/weekly-template.md)
- [research-template.md](../_templates/research-template.md)
