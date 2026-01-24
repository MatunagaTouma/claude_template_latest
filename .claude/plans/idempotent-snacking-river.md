# Codex委託機能の実装計画

## 概要
大きなファイル読み込み、context7 MCP、Web調査をCodexに委託する機能を実装する。

## 実装済みディレクトリ構成

```
.claude/
├── hooks/
│   ├── jsons/
│   │   ├── codex_config.json5          # Codex委託機能の設定
│   │   ├── hook_path_config.json5      # パス設定（codex_configキー追加済み）
│   │   └── ...
│   └── scripts/
│       └── fundamental/
│           ├── pre_tool_use/
│           │   └── pretu_large_file_check.py  # 大きなファイル検出hook
│           ├── pre_tool_use_package.py        # ツール別hook呼び出し（修正済み）
│           └── hook_utils.py
├── skills/
│   └── codex-execute/
│       ├── SKILL.md                    # Skill定義
│       ├── codex_execute.py            # Codex呼び出しスクリプト
│       ├── codex_output_validator.py   # 出力バリデーション
│       ├── file_read_output.json5      # ファイル読み込み出力フォーマット
│       ├── web_search_output.json5     # Web検索出力フォーマット
│       └── context7_output.json5       # context7出力フォーマット
└── plans/
    └── idempotent-snacking-river.md    # この計画ファイル
```

## 実装する機能

### 1. 統合Skill `/codex-execute`

**構成：**
```
.claude/skills/codex-execute/
├── SKILL.md                    # Skill定義（使い方説明）
├── codex_execute.py            # Codex呼び出し（用途別プロンプト生成）
├── codex_output_validator.py   # 出力バリデーション
├── file_read_output.json5      # ファイル読み込み出力フォーマット
├── web_search_output.json5     # Web検索出力フォーマット
└── context7_output.json5       # context7出力フォーマット
```

**使い方（SKILL.mdに記載）：**
```bash
# ファイル読み込み
uv run python codex_execute.py read "ファイルパス" "プロンプト"

# Web検索
uv run python codex_execute.py web "プロンプト"

# context7
uv run python codex_execute.py context7 "プロンプト"
```
※バリデーションはCodex側で実行するため、Claude Code側での検証は不要

**フロー：**
1. Claude Codeが `codex_execute.py` を実行
2. スクリプトが用途に応じたプロンプト（フォーマット指示込み）を生成
3. プロンプトに「出力前に自分でフォーマットをチェックし、不正なら修正してから出力」と指示
4. `codex exec` を実行（進捗表示あり）
5. Codex側でバリデーション済みの出力を受け取る

### 2. 大きなファイル読み込みの自動検出（hook）

**フロー：**
1. `pre_tool_use` hookでReadツールをインターセプト
2. ファイルの行数をチェック（閾値はJSONで設定可能）
3. 閾値超過 → hookがブロックし「`/codex-execute` Skillを使ってください」とメッセージ返却
4. Claude CodeがSkillを呼び出す

## 実装前の検証（Phase 0）

**Codexの出力形式を確認：**
1. `codex exec --full-auto --sandbox read-only "大きなファイルを読んで要約して"` を実行
2. 出力がどのような形式で返ってくるか確認
3. 「JSON5で返せ」と指示した場合の挙動を確認
4. 結果に応じてフォーマット戦略を決定

## コンテキスト節約の仕組み

**出力フォーマット（検証後に決定）：**
- 検証結果に応じて以下のいずれかを採用：
  - JSON5ブロック抽出（```json5 ... ```をパース）
  - シンプルな文字数制限のみ
  - Codex自己バリデーション

**JSON5出力例：**
```json5
{
  // ファイル読み込みの場合
  "summary": "ファイルの概要（1-2文）",
  "relevant_sections": [
    { "lines": "10-25", "description": "認証処理" },
    { "lines": "100-120", "description": "エラーハンドリング" }
  ],
}
```
Web検索やコンテクスト7に関しての出力のフォーマットは未定。


**バリデーション：**
- codex-execute.pyの共通プロンプトに「出力のフォーマットは○○_output.json5に従ってください」と入れておく。
- codex-execute.pyの共通プロンプトに「出力前にcodex-validation.py を実行してフォーマットを検証し、不正なら修正して出力」と入れておく
- Claude Code側でのバリデーションは不要
- 文字数制限チェック（例：summary 200文字以内）
- フォーマット不正時は再実行を要求

## 設定ファイル

### `.claude/hooks/jsons/codex_config.json5`
```json5
{
  "large_file_threshold": 1000,  // 行数閾値
  "codex_timeout": 300,          // タイムアウト秒数
  "enabled": true                // 機能ON/OFF
}
```

## 修正対象ファイル（実装済み）

1. **新規作成** ✅
   - `.claude/hooks/scripts/fundamental/pre_tool_use/pretu_large_file_check.py` - 行数チェックhook
   - `.claude/hooks/jsons/codex_config.json5` - 設定ファイル
   - `.claude/skills/codex-execute/SKILL.md` - 統合Skill定義
   - `.claude/skills/codex-execute/codex_execute.py` - Codex呼び出し（PowerShell経由で実行）
   - `.claude/skills/codex-execute/file_read_output.json5` - ファイル読み込みフォーマット
   - `.claude/skills/codex-execute/web_search_output.json5` - Web検索フォーマット
   - `.claude/skills/codex-execute/context7_output.json5` - context7フォーマット

2. **修正** ✅
   - `.claude/hooks/jsons/hook_path_config.json5` - `codex_config`キー追加
   - `.claude/hooks/scripts/fundamental/pre_tool_use_package.py` - ツール別hook呼び出し追加

## 検証方法

1. 大きなファイル（閾値超）をReadしようとしてhookがブロックするか確認
2. `/codex-execute` Skillでファイル内容が正しいフォーマットで返るか確認
3. Web検索、context7検索が正しいフォーマットで返るか確認
4. バリデーションが不正フォーマットを検出するか確認
