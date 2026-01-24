# Notification Hook 改善計画

## 目標
1. windows-toasts導入で通知機能を強化
2. 通知クリックでWeztermの正しいタブを前面にフォーカス

---

## 完了済み ✅

### 基本実装
- `launch_action` 方式で通知クリック時に `.bat` を起動
- `AttachThreadInput` + `SetForegroundWindow` でウィンドウフォーカス
- `uv run pythonw` でコンソールウィンドウ非表示

### 変更ファイル
- `hook_utils.py` - `show_windows_toast_v2()` 追加
- `noti_notification_v2.py` - 新通知スクリプト
- `focus_wezterm.bat` / `focus_wezterm.py` - フォーカス処理
- `notification_package.py` - v2 を使用するよう変更

---

## 完了: 正しいタブへのフォーカス ✅

### 問題
複数タブで Claude Code を起動している場合、どのタブに飛ぶかわからない

### 解決方法: 一時ファイル方式

```
【通知送信時】
project_dir を一時ファイルに書き込む
.claude/hooks/cache/notification_project_dir.txt

【クリック時】
一時ファイルから project_dir を読み込む
    ↓
wezterm cli list で CWD が一致するタブを探す
    ↓
wezterm cli activate-tab --tab-id <TAB_ID>
    ↓
ウィンドウをフォーカス
```

### 修正内容

1. **noti_notification_v2.py** - 通知前に project_dir (フルパス) を一時ファイルに書き込む
2. **focus_wezterm.py** - 以下の機能を追加:
   - 一時ファイルから project_dir を読み込む
   - `wezterm cli list --format json` でタブ一覧取得
   - CWD を `file:///C:/path/` から通常パスに正規化
   - `wezterm cli activate-tab --tab-id` でタブ切り替え
   - ウィンドウフォーカス

### 注意: CWD フォーマット

`wezterm cli list` の CWD は `file:///C:/path/` 形式。`normalize_wezterm_cwd()` で正規化。

### 検証結果 ✅
- `claude_template` タブへの切り替え: tab_id=0 で成功
- `past_exam_explanation` タブへの切り替え: tab_id=38 で成功

---

## 検証方法

### 関連ファイル
```
.claude/hooks/scripts/fundamental/notification/
├── noti_notification_v2.py    # 通知送信（project_dirをキャッシュに保存）
├── focus_wezterm.bat          # 通知クリック時に実行される
├── focus_wezterm.py           # タブ切り替え＆ウィンドウフォーカス
.claude/hooks/cache/
├── notification_project_dir.txt  # project_dirキャッシュ
.claude/hooks/logs/
├── focus_wezterm.log          # .batの実行ログ
.claude/hooks/jsons/
├── hook_toggle_config.json5   # notification: true で有効化
```

### 検証コマンド

**⚠️ 注意: 必ずプロジェクトルートから実行すること！**

`cd` でディレクトリを移動すると、間違った CWD がキャッシュされる。

```bash
# 1. 通知を有効化（初回のみ）
# hook_toggle_config.json5 で "notification": true に設定

# 2. 通知送信テスト（プロジェクトルートから実行）
uv run python .claude/hooks/scripts/fundamental/notification/noti_notification_v2.py

# 3. ログ確認
tail -20 .claude/hooks/logs/focus_wezterm.log

# 4. キャッシュ確認
cat .claude/hooks/cache/notification_project_dir.txt

# 5. .bat単体テスト（キャッシュを手動設定してから）
echo "<project_root_path>" > .claude/hooks/cache/notification_project_dir.txt
.claude/hooks/scripts/fundamental/notification/focus_wezterm.bat

# 6. wezterm タブ一覧確認
wezterm cli list --format json
```

### 複数ウィンドウの場合

- `wezterm cli list` の `window_id` で識別
- `window_title` でWin32のウィンドウを特定（タブ番号プレフィックス `[1/4]` が付く）
- Claude Code のマーカー（`⠂` `✳` など）がタイトルにあるウィンドウを優先

### 既知の問題

1. **WEZTERM_UNIX_SOCKET**: `.bat`から実行時に環境変数が継承されない
   → `focus_wezterm.bat` で `gui-sock-*` を探して設定済み

2. **cp932 エンコードエラー**: printで日本語/Unicode文字を出力するとエラー
   → 英語メッセージに変更済み

---

## TODO: 複数通知の積み上げ対応

### 現状の問題
複数の通知が来た場合、右下に積み上がらない可能性がある

### 解決方法
`show_windows_toast_v2()` で `toast.group` を設定する

```python
# hook_utils.py の show_windows_toast_v2() に追加
toast = Toast()
toast.text_fields = [title, message]
toast.group = "claude_code"  # これを追加
# tagはデフォルトでUUID生成されるのでそのまま
```

### 参考
- `group`: 通知のカテゴリを指定（同じgroupの通知がまとめられる）
- `tag`: 個別の通知を識別（デフォルトでUUID自動生成）
- 同じ `group` で異なる `tag` → 積み上がる
- 同じ `group` と `tag` → 置き換え

### 修正ファイル
- `.claude/hooks/scripts/fundamental/hook_utils.py` - `show_windows_toast_v2()`
