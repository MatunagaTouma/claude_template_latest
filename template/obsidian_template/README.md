# obsidian
Obsidian Vault（外部記憶・ナレッジベース）のテンプレート

## 概要
このVaultは、Claude Codeと連携してプロジェクトの知識管理、設計判断の記録、セッションログを体系的に保存・整理します。

## フォルダ構造

```
<vault_path>/
├── 00_inbox/              # 一時メモ（後でClaude Codeが整理）
├── 01_knowledge/          # 知識ベース
│   ├── patterns/          # 実装パターン集
│   ├── decisions/         # 設計判断の記録
│   ├── troubleshooting/   # 問題解決の記録
│   └── references/        # 参考資料
├── 02_context/            # プロジェクトコンテキスト
│   ├── progress.md        # 進捗状況（Claude Codeが参照・更新）
│   ├── web_creation/      # プロジェクト固有情報
│   │   ├── INDEX.md       # トピック別クロスリファレンス
│   │   ├── vision_future.md      # プロジェクト全体のビジョンと要件定義
│   │   ├── file_structure.md  # ファイル構造の設計
│   │   └── features/      # 詳細仕様（00_overview〜11_package_structure）
│   └── sessions/          # セッションログ（人間の振り返り用）
├── 03_output/             # 成果物（技術記事、調査報告書等）
├── _templates/            # テンプレートファイル
│   ├── session-log-template.md
│   ├── decision-template.md
│   └── inbox-template.md
└── _meta/                 # メタ情報
    └── tag-list.md        # タグマスターリスト
```

## 必須プラグイン

### 1. Templater（テンプレート管理）
- ノート作成時の自動テンプレート適用
- 変数置換（日付、タイトル等）

### 2. Dataview（データ集計）
- タグ検索
- ノート間の関連分析

### 3. Obsidian Git（バージョン管理）
- web_creationリポジトリと統合
- Claude Codeのコミットに含まれる

### 4. Web Clipper（情報収集）
- Webページの保存
- 00_inbox/への自動保存

## Claude Codeとの連携

### Slash Commands
- `/organize-inbox` - 00_inbox/の未処理ノートを整理し、適切なフォルダに分類

### MCP連携
- **Memory MCP**: 設計決定、エンティティ間の関係を構造化
- **Context7 MCP**: 最新技術ドキュメントの参照リンクを自動挿入
- **vision-docs-guide skill**: プロジェクトドキュメント（obsidian/02_context/web_creation/）の参照

### 自動記録
Claude Codeは以下の場合にObsidianへ自動的に記録：
- 設計決定（理由、代替案、影響範囲を含む）→ `01_knowledge/decisions/`
- 実装の学び（実装中に得た知見）→ `01_knowledge/patterns/`
- 問題解決（トラブルシューティングの過程）→ `01_knowledge/troubleshooting/`
- 参考資料（Context7 MCPで参照したドキュメント）→ `01_knowledge/references/`
- セッションログ（セッション終了時）→ `02_context/sessions/`

## タグ付けルール
`_meta/tag-list.md`のタグマスターリストに従ってタグを付与。

推奨される組み合わせ：
- **技術カテゴリ + コンテンツタイプ + ステータス**
  - 例: `#nextjs #pattern #completed`
- **ツール + ワークフロー + プロジェクト**
  - 例: `#obsidian #decision #web-creation`

## バージョン管理

Obsidianはweb_creationプロジェクトのメインリポジトリに統合されています。

### コミット
```bash
git add obsidian/
git commit -m "メッセージ"
git push
```

Claude Codeが自動的にコミット・プッシュを行います。

## セットアップ手順
詳細な手順はプロジェクトのセットアップガイドを参照してください。

## 参考記事
- [Obsidian × Claude Codeでつくる知的生産システム](https://qiita.com/zazen_inu/items/be6accceb5f808d52bc8)
- [Claude Code と Obsidian で生産性を爆上げする](https://tech.i3design.jp/obsidian-claudecode-1/)
- [Claude Code と Obsidian を連携させてナレッジマネジメント](https://www.ryoma.online/claude-code-obsidian-knowledge-management/)
