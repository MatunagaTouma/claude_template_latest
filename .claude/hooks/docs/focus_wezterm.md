# Focus Wezterm (通知クリック時のウィンドウフォーカス)

Windows Toast通知をクリックした際にWeztermウィンドウを前面にフォーカスする機能のドキュメント。

## 概要

通知クリック時に `launch_action` で指定したスクリプトを実行し、Weztermウィンドウを前面に持ってくる。

## ファイル構成

```
.claude/hooks/scripts/fundamental/notification/
├── focus_wezterm.vbs        # エントリーポイント（コンソール非表示で実行）
├── focus_wezterm_inner.bat  # 環境設定とPython実行
├── focus_wezterm.py         # 実際のフォーカス処理
└── focus_wezterm.bat        # 旧エントリーポイント（非推奨）
```

## 問題と解決策

### 問題: 通知クリック後にWeztermが前面に出てこない

**症状**: 通知をクリックするとコンソールが一瞬表示され、Weztermが一瞬前面に出るがすぐに消える。

**原因**:
- `launch_action` に `.bat` ファイルを指定すると、Windowsは `cmd.exe` でコンソールウィンドウを開いて実行する
- このコンソールウィンドウがフォアグラウンドを持つ
- Windowsの制限で、`SetForegroundWindow` はフォアグラウンドを持つプロセスからしか成功しない
- Pythonスクリプトから `SetForegroundWindow` を呼んでも、cmd.exeがフォアグラウンドを持っているためブロックされる

**デバッグログの例**:
```
DEBUG: Before focus - hwnd=67896810, class='CASCADIA_HOSTING_WINDOW_CLASS', title='C:\WINDOWS\system32\cmd.exe'
DEBUG: After focus - hwnd=67896810, class='CASCADIA_HOSTING_WINDOW_CLASS', title='C:\WINDOWS\system32\cmd.exe'
DEBUG: Target was hwnd=14943326, success=False
```

### 解決策: VBScriptで非表示実行

**仕組み**:
```
通知クリック
    ↓
wscript.exe focus_wezterm.vbs  ← コンソールウィンドウなし
    ↓
focus_wezterm_inner.bat        ← WshShell.Run で非表示実行（第2引数=0）
    ↓
uv run python focus_wezterm.py ← フォアグラウンド競合なし
```

**VBScript (focus_wezterm.vbs)**:
```vbs
Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
' 第2引数=0: 非表示, 第3引数=True: 完了を待つ
WshShell.Run """" & scriptDir & "\focus_wezterm_inner.bat""", 0, True
```

## Windows SetForegroundWindow の制限

Windows はフォアグラウンドウィンドウの変更に制限を設けている：

1. フォアグラウンドを持つプロセスのみが `SetForegroundWindow` を成功させられる
2. それ以外のプロセスからの呼び出しはタスクバーの点滅に留まる

回避策として `AttachThreadInput` でスレッドを一時的に結合する方法があるが、呼び出し元がフォアグラウンドを持っていない場合は効果がない。

## 既知の問題

### 問題: focus_wezterm.py がハングしてプロセスが残る

**症状**:
- 通知クリック後、フォーカス処理が完了せずPythonプロセスがハングする
- セッション開始時に `focus_wezterm.log` がクリアできない（PermissionError）
- `hook_debug.log` や `focus_wezterm.log` に Exit code が記録されない

### 根本原因（2026-01-31 特定）

**`subprocess.PIPE` がVBS経由環境でブロックする**

VBS → BAT → uv run python という経路で起動された場合、`subprocess.Popen(..., stdout=subprocess.PIPE, stderr=subprocess.PIPE)` を使うと、パイプのバッファリングまたはコンソール関連の問題でブロックが発生する。

**詳細**:
- `echo test` などの単純なコマンドは正常に動作する
- `wezterm cli list` のようなソケット接続を行うコマンドで発生
- `timeout=5` を設定しても効かない（Windowsでの制限の可能性）
- 手動で `Popen` + `poll()` ループを実装しても、最初のループに入る前にブロックする

**解決策**:
```python
# NG: PIPEを使うとブロック
proc = subprocess.Popen(
    ["wezterm", "cli", "list", "--format", "json"],
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE
)

# OK: 一時ファイルに出力
import tempfile
stdout_file = tempfile.NamedTemporaryFile(mode='w+', delete=False, suffix='_stdout.txt')
stderr_file = tempfile.NamedTemporaryFile(mode='w+', delete=False, suffix='_stderr.txt')
proc = subprocess.Popen(
    ["wezterm", "cli", "list", "--format", "json"],
    stdout=stdout_file,
    stderr=stderr_file,
    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
)
```

## デバッグ用コマンド集

### ハングしているプロセスの確認
```powershell
# Pythonプロセス一覧（起動時刻付き）
Get-Process python* | Select-Object Id, ProcessName, StartTime

# 5分以上前に起動したプロセス（ハングの可能性）
Get-Process python* | Where-Object { $_.StartTime -lt (Get-Date).AddMinutes(-5) } | Select-Object Id, ProcessName, StartTime
```

### ハングしたプロセスの強制終了
```powershell
# 特定のPIDを終了
Stop-Process -Id <PID1>,<PID2> -Force

# 5分以上前に起動したPythonプロセスをすべて終了
Get-Process python* | Where-Object { $_.StartTime -lt (Get-Date).AddMinutes(-5) } | Stop-Process -Force
```

### ログの確認
```powershell
# hook_debug.logの最新部分を確認
Get-Content .claude\hooks\logs\hook_debug.log -Tail 50

# focus_wezterm.logの確認
Get-Content .claude\hooks\logs\focus_wezterm.log

# focus_wezterm関連のログのみ抽出
Select-String -Path .claude\hooks\logs\hook_debug.log -Pattern "focus_wezterm" | Select-Object -Last 30
```

### wezterm cli の動作確認
```bash
# 正常動作するか確認
wezterm cli list --format json

# 環境変数の確認
echo $WEZTERM_UNIX_SOCKET
```

### ファイルロックの確認
```powershell
# ファイルが書き込み可能か確認
try { [IO.File]::OpenWrite(".claude\hooks\logs\focus_wezterm.log").Close(); "OK" } catch { $_.Exception.Message }
```

## 現在の実装方針（2026-01-31）

### キャッシュ方式の採用

通知送信時（`noti_notification.py`）に情報をキャッシュし、通知クリック時（`focus_wezterm.py`）で利用する。

**キャッシュファイル**: `.claude/hooks/cache/notification_project_dir.txt`

**キャッシュ形式（JSON）**:
```json
{
  "project_dir": "C:\\Users\\tnkko\\dev\\claude_template",
  "hwnd": 263324
}
```

### キャッシュに含まれる情報

| フィールド | 説明 | 取得タイミング |
|-----------|------|---------------|
| `project_dir` | プロジェクトのフルパス | 通知送信時 |
| `hwnd` | Weztermウィンドウのハンドル | 通知送信時にWin32 APIで取得 |

### 処理フロー

```
[通知送信時: noti_notification.py]
1. wezterm cli list でCWDが一致するタブのwindow_idを取得
2. Win32 EnumWindowsでWeztermウィンドウを列挙
3. hwndをキャッシュに保存

[通知クリック時: focus_wezterm.py]
1. キャッシュからhwndを読み込む
2. hwndが有効（Weztermウィンドウとして存在）なら直接フォーカス
3. 無効ならフォールバック処理
```

## 既知の問題と制約

### 問題1: 正しいウィンドウの特定が困難

**根本原因**: 複数のWeztermウィンドウがある場合、どれがClaude Codeのウィンドウか特定する信頼性の高い方法がない

**詳細**:
- `wezterm cli list` は通知送信時（Claude Codeセッション内）では動作するが、VBS経由（通知クリック時）では失敗
- Win32 `GetWindowText` はアクティブなタブのタイトルのみ返すため、マーカー検出が不安定
- 通知送信時点でユーザーは既に別タブを見ている可能性が高い

**ログ例**（全ウィンドウでマーカーなし）:
```
window[0]: hwnd=21500546, has_marker=False, title='ty.exe'
window[1]: hwnd=329090, has_marker=False, title='zsh.exe'
window[2]: hwnd=5246784, has_marker=False, title='ty.exe'
window[3]: hwnd=197082, has_marker=False, title='[2/2] zsh.exe'
window[4]: hwnd=263324, has_marker=False, title='[9/9] zsh.exe'
```

### 問題2: wezterm cli がVBS経由で失敗

VBS → BAT → Python 経由で実行すると、`WEZTERM_UNIX_SOCKET` 環境変数が古いソケットを指すため `wezterm cli list` が失敗する。

**対策**: 通知送信時（Claude Codeセッション内）で `wezterm cli list` を実行し、結果をキャッシュする

### 問題3: subprocess.PIPE のブロック

VBS経由環境では `subprocess.PIPE` がブロックする問題がある。一時ファイル方式で回避済み。

## 今後の検証事項

検証時は `AskUserQuestion` ツールを使って通知を発生させ、実際にクリックしてテストすること。

### 1. 一時ファイル方式の安定性検証
- [x] ハングが再発しないか確認 → 2026-01-31 一時ファイル方式で解決
- [ ] 一時ファイルの削除が正しく行われるか確認（Tempフォルダの肥大化）

### 2. wezterm cli list を通知送信時に実行
- [ ] noti_notification.py 内で `wezterm cli list` を実行し、CWDで正しいタブを特定
- [ ] 特定したwindow_idに対応するhwndを探す方法の検討

### 3. hwndキャッシュの有効性
- [x] キャッシュ自体は正常に動作
- [ ] 正しいhwndを取得する方法の改善が必要

### 4. SetForegroundWindow の動作検証（2026-01-31 検証完了）

**検証結果**: SetForegroundWindow自体は正常に動作している

```
Step 6d - SetForegroundWindow result=1, GetLastError=0
Step 6e - after_hwnd=21500546, success=True
Step 6f - later_hwnd=21500546, success=True
```

- `result=1, GetLastError=0` は成功を示す
- **問題はフォーカス処理ではなく、対象ウィンドウの特定**

## デバッグログの見方

### noti_notification.py（通知送信時）

```
noti_notification: found N wezterm windows          # Win32で列挙されたウィンドウ数
noti_notification: window[N]: hwnd=X, ...           # 各ウィンドウの詳細
noti_notification: wezterm cli found N tabs         # wezterm cli listの結果
noti_notification: selected by marker hwnd=X       # マーカーで選択された場合
noti_notification: using first wezterm window      # フォールバックで最初のウィンドウを使用
noti_notification: saved cache: {...}               # キャッシュに保存された内容
```

### focus_wezterm.py（通知クリック時）

```
Step 1  - get_cache_data()              # キャッシュからproject_dir + hwnd取得
Step 1a - checking cached hwnd validity # hwndが有効か確認
         cached hwnd=X is valid         # 有効 → focus_hwnd()で直接フォーカス
         cached hwnd=X is invalid       # 無効 → フォールバック処理へ
Step 2  - find_and_activate_tab()       # wezterm cli でタブ検索（VBS経由で失敗しやすい）
Step 5  - EnumWindows()                 # Win32ウィンドウ列挙
Step 6  - focusing hwnd                 # フォーカス実行
```

### focus_hwnd()（hwnd直接フォーカス時）

```
focus_hwnd: focusing hwnd=X             # 対象hwnd
focus_hwnd: Step 1 - GetForegroundWindow()
focus_hwnd: Step 2 - checking IsIconic  # 最小化チェック
focus_hwnd: Step 3 - AttachThreadInput
focus_hwnd: Step 4 - BringWindowToTop + SetForegroundWindow
focus_hwnd: Step 5 - verifying focus
focus_hwnd: after_hwnd=X, success=True/False
```

### 確認すべきポイント

1. **noti_notification.py のログ**: 正しいhwndがキャッシュされているか
2. **Step 1a**: キャッシュされたhwndが有効と判定されているか
3. **focus_hwnd の success**: フォーカス自体は成功しているか
4. 成功なのに間違ったウィンドウが開く → **キャッシュ時点で間違ったhwndが保存されている**

## 参考リンク

- [Windows-Toasts Documentation](https://windows-toasts.readthedocs.io/)
- [SetForegroundWindow function](https://docs.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setforegroundwindow)
- [subprocess.PIPE blocking issue](https://docs.python.org/3/library/subprocess.html#subprocess.Popen.communicate)
