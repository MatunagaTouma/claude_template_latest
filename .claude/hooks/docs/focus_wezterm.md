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

## 参考リンク

- [Windows-Toasts Documentation](https://windows-toasts.readthedocs.io/)
- [SetForegroundWindow function](https://docs.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setforegroundwindow)
