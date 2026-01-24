# Claude Code プロジェクトテンプレート

このディレクトリは、Claude Codeプロジェクトの設定（`.claude/` と `obsidian/`）を新しいプロジェクトに適用するためのテンプレートです。

## ディレクトリ構成

```
claude_template/
├── template/                    # テンプレートディレクトリ
│   ├── .claude/                # Claude Code設定
│   │   ├── commands/           # カスタムコマンド
│   │   ├── hooks/              # Hooks設定とスクリプト
│   │   └── skills/             # Skills設定
│   └── obsidian_template/      # Obsidian vaultのテンプレート
├── copy_template_cli.py        # CLI版コピースクリプト
├── copy_template_gui.py        # GUI版コピースクリプト
└── README.md                   # このファイル
```

## 使い方

### 方法1: CLI版（コマンドライン）

```bash
python copy_template_cli.py
```

1. コピー先のディレクトリパスを入力
2. Obsidian vaultのディレクトリ名を入力（例: `my_project_obsidian`）
3. テンプレートが指定ディレクトリにコピーされます

### 方法2: GUI版（グラフィカル）

```bash
python copy_template_gui.py
```

1. GUIウィンドウが開きます
2. 「参照...」ボタンでコピー先ディレクトリを選択
3. Obsidian vault名を入力
4. 「コピー実行」ボタンをクリック

## 自動で行われる処理

### A. コピー時（copy_template_*.py）

1. `template/` ディレクトリを指定ディレクトリにコピー
2. `obsidian_template/` を指定したvault名にリネーム
3. `.claude/.vault_name` ファイルにvault名を保存

### B. プロジェクト初回起動時（session_start hook）

Claude Codeで新しいプロジェクトを開いた際、自動的に以下が実行されます：

1. `session_start` hookが `apply_paths.py` を呼び出し
2. `.claude/.vault_name` からvault名を読み取り
3. `hook_path_replace.json` の設定に基づいてパスを置換
   - `.claude/commands/obsidian_knowledge.md` 内のパス
   - `.claude/hooks/jsons/hook_path_config.json` 内の `vault_path`
4. `.claude/.initialized` マーカーファイルを作成（2回目以降は実行されない）

## パス置換の仕組み

### Before/After パターンマッチング

`hook_path_replace.json` で定義されたルールに従って置換します：

```json
{
  "before": "`",
  "after": "/01_knowledge/references/",
  "insert": "{obsidian.vault_path}"
}
```

**変換例:**
- 元: `` `/01_knowledge/references/` ``
- 後: `` `my_project_obsidian/01_knowledge/references/` ``

プレースホルダーではなく、前後のパターンで挟まれた部分に挿入する方式のため、開発中にファイル内容が変更されても影響を受けにくい設計です。

## テンプレートのカスタマイズ

### 1. コマンドの追加

`template/.claude/commands/` に `.md` ファイルを追加してください。

### 2. Hooks の追加

`template/.claude/hooks/scripts/` にスクリプトを追加し、`.claude/settings.json` で設定してください。

### 3. Obsidian 構造の変更

`template/obsidian_template/` 内のディレクトリ構造やファイルを編集してください。

### 4. パス置換ルールの追加

`template/.claude/hooks/jsons/hook_path_replace.json` にルールを追加：

```json
{
  "target_file": "{project_root}/.claude/commands/new_command.md",
  "rules": [
    {
      "before": "文字列の前",
      "after": "文字列の後",
      "insert": "{obsidian.vault_path}"
    }
  ]
}
```

## トラブルシューティング

### vault名が正しく置換されない

1. `.claude/.vault_name` ファイルが存在するか確認
2. `.claude/.initialized` を削除して Claude Code を再起動

### パスが正しく設定されない

1. `hook_path_replace.json` のルールを確認
2. `.claude/hooks/logs/hook_debug.log` でエラーを確認

### 初期化を再実行したい

```bash
rm .claude/.initialized
```

次回 Claude Code 起動時に再度 `apply_paths.py` が実行されます。

## 開発フロー

1. **テンプレート準備**: このディレクトリでテンプレートを編集
2. **新規プロジェクト作成**: `copy_template_*.py` でテンプレートをコピー
3. **Claude Code起動**: 自動的にパスが設定される
4. **開発開始**: すぐに開発を開始できます！

## 注意事項

- テンプレートは定期的に更新して、最新の設定を保つようにしてください
- vault名には半角英数字とアンダースコア、ハイフンを推奨します
- コピー先ディレクトリが既に存在する場合、上書き確認が表示されます
