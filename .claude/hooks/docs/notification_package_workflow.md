# Notification Package Workflow

このドキュメントは `.claude/hooks/scripts/fundamental/notification_package.py` と、その呼び出し先モジュール群の実行ワークフローをまとめたものです。

## 関連ディレクトリ構成

```text
.claude/
└─ hooks/
   ├─ docs/
   │  └─ notification_package_workflow.md
   ├─ jsons/
   │  ├─ hook_path_config.json5
   │  └─ hook_toggle_config.json5
   ├─ cache/
   │  └─ notification_project_dir.txt
   ├─ logs/
   │  ├─ hook_executions.log
   │  ├─ hook_debug.log
   │  ├─ hook_errors.log
   │  └─ focus_wezterm.log
   └─ scripts/
      └─ fundamental/
         ├─ hook_utils.py
         ├─ notification_package.py
         └─ notification/
            ├─ __init__.py
            ├─ noti_notification.py
            ├─ focus_wezterm.vbs
            ├─ focus_wezterm_inner.bat
            └─ focus_wezterm.py
```

## 対象ファイル

- `.claude/hooks/scripts/fundamental/notification_package.py`
- `.claude/hooks/scripts/fundamental/hook_utils.py`
- `.claude/hooks/scripts/fundamental/notification/noti_notification.py`
- `.claude/hooks/scripts/fundamental/notification/focus_wezterm.vbs`
- `.claude/hooks/scripts/fundamental/notification/focus_wezterm_inner.bat`
- `.claude/hooks/scripts/fundamental/notification/focus_wezterm.py`
- `.claude/hooks/jsons/hook_path_config.json5`
- `.claude/hooks/jsons/hook_toggle_config.json5`

## 全体像

Notification hook 発火時に `notification_package.py` が起動し、stdin の通知データを読み取って必要なら処理をスキップした上で、`notification/noti_notification.py` を実行します。`noti_notification.py` はトースト通知と TTS 読み上げを行い、通知クリック時のアクションとして `focus_wezterm.vbs` を登録します。クリックされると VBS がコンソール非表示で `focus_wezterm_inner.bat` を起動し、バッチ内で `focus_wezterm.py` を実行して WezTerm の対象タブをアクティブ化し、ウィンドウを前面にフォーカスします。

## ワークフロー詳細

### 1. notification_package.py の起動

- `sys.path` に `scripts/` を追加し、`hook_utils` を import。
- `log_hook_execution()` で実行ログを記録。
- `debug_log("started.")` を出力。
- stdin を読み取り、`notification_type` をデバッグ出力。
  - デコードは CP932 を優先し、失敗時は UTF-8 で代替。
- `notification_type == "idle_prompt"` の場合は Stop hook で処理済みとしてスキップ。
- `notification/noti_notification.py` を import して `main()` を実行。
- 例外発生時は `log_hook_error()` と `debug_log()` に記録して再送出。

### 2. noti_notification.py で通知処理（VBS指定）

- `hook_utils` から以下を利用:
  - `log_hook_execution`, `debug_log`, `notify_user`, `get_hook_toggle`, `log_hook_error`, `get_project_root`, `get_path_from_config`
- `get_hook_toggle("notification")` を確認し、無効なら終了。
- `get_project_root()` でプロジェクト名を取得。
- `get_path_from_config("notification_project_dir_cache")` にフルパスを保存。
- クリック時アクションとして `focus_wezterm.vbs` が存在すれば `on_click_script` に設定。
- `notify_user(on_click_script=...)` を呼び出し、クリック時に実行するスクリプトを渡す。

### 3. notify_user / show_windows_toast の処理

- `show_windows_toast()` を呼び出し、`on_click_script` が存在する場合は `Toast.launch_action` に設定。
- `speak=True` の場合は `speak_windows_tts()` で読み上げを行う。

### 4. focus_wezterm.vbs (通知クリック時)

- `.vbs` が `focus_wezterm_inner.bat` をウィンドウ非表示で起動。

### 5. focus_wezterm_inner.bat

- `WEZTERM_UNIX_SOCKET` を `gui-sock-*` から自動設定。
- `uv run python focus_wezterm.py` で実行（ログは `logs/focus_wezterm.log` に追記）。

### 6. focus_wezterm.py (WezTerm フォーカス)

- `notification_project_dir_cache` を読み、対象のプロジェクトディレクトリを取得。
- `wezterm cli list --format json` でタブ一覧を取得。
- CWD が一致するタブを探索し、Claude Code のタイトルマーカー優先で選択。
- `wezterm cli activate-tab` で対象タブをアクティブ化。
- `pywin32` を使って WezTerm ウィンドウを前面にフォーカス。
- フォーカス前後の状態を stdout にデバッグ出力。
- 失敗時は stdout にエラー出力し、終了コードで結果を返却。

## VBS の存在理由と統一しない理由

- `launch_action` に `.bat` を指定すると `cmd.exe` が前面を奪い、`SetForegroundWindow` が失敗しやすい。
- `.vbs` は `wscript.exe` 経由でコンソール非表示起動ができ、フォアグラウンド競合を避けられる。
- `.vbs` に全処理を統一しない理由は、環境変数設定・ログ追記・コマンド実行などを `bat` の方が簡潔に書けて保守しやすいため。
- 現状は「VBS=非表示で起動する入口」「BAT=環境準備と実行本体」「PY=実処理」の役割分担。

## 主要なデータとファイル

- 通知プロジェクトキャッシュの作成フロー
  - 作成タイミング: `noti_notification.py` 実行時に `get_project_root()` で取得したプロジェクトルートを保存。
  - 保存先: `hook_path_config.json5` の `notification_project_dir_cache` で定義されたパス。
  - 保存形式: 単純なテキストでフルパスを1行書き込み（UTF-8）。
  - 目的: 通知クリック後に別プロセスで起動される `focus_wezterm.py` が、当該プロジェクトを確実に特定できるようにする。

- 通知対象のプロジェクトパス
  - 保存: `.claude/hooks/cache/notification_project_dir.txt`
  - 設定キー: `hook_path_config.json5` の `notification_project_dir_cache`
- ログ類
  - 実行ログ: `.claude/hooks/logs/hook_executions.log`
  - デバッグログ: `.claude/hooks/logs/hook_debug.log`
  - エラーログ: `.claude/hooks/logs/hook_errors.log`
  - フォーカス処理ログ: `.claude/hooks/logs/focus_wezterm.log`
- トグル設定
  - `.claude/hooks/jsons/hook_toggle_config.json5` の `notification` キー

## 依存関係と前提条件

- OS: Windows 前提（トースト通知・TTS・ウィンドウフォーカス処理）
- Python パッケージ:
  - `windows-toasts` (トースト通知)
  - `pywin32` (ウィンドウフォーカス)
- 外部コマンド:
  - `wezterm` CLI が利用可能であること
- 実行ランタイム:
  - `uv run python` が利用可能であること

## エラーハンドリング

- `notification_package.py` / `noti_notification.py` は import 失敗時に標準エラーへ詳細を出力。
- `hook_utils.log_hook_error()` がエラーログへ書き込み。
- `focus_wezterm.py` は失敗時に stdout へエラーを出力し、終了コードで結果を返却。

## 実行フローの簡易図

```text
Notification hook
  -> notification_package.py
    -> hook_utils.log_hook_execution
    -> stdin から notification_type 読み取り
    -> (idle_prompt はスキップ)
  -> notification/noti_notification.py
      -> hook_utils.get_hook_toggle("notification")
      -> hook_utils.get_project_root
      -> hook_utils.get_path_from_config("notification_project_dir_cache")
      -> hook_utils.notify_user(on_click_script=focus_wezterm.vbs)
        -> hook_utils.show_windows_toast(launch_action=focus_wezterm.vbs)
        -> hook_utils.speak_windows_tts(任意)
        -> (クリック) focus_wezterm.vbs
          -> focus_wezterm_inner.bat
            -> uv run python focus_wezterm.py
              -> wezterm cli list / activate-tab
              -> pywin32 でウィンドウを前面化
```

## show_windows_toast の内部処理（詳細）

- Windows 以外の環境では通知をスキップして return。
- `windows_toasts` が import できなければデバッグログを出して return。
- `WindowsToaster(app_id)` と `Toast()` を生成。
- `toast.text_fields = [title, message]` を設定。
- `toast.launch_action` に`on_click_script`を絶対パスで設定。
- `toaster.show_toast(toast)` を呼び出し、成功/失敗をデバッグログに記録。

## クラス/オブジェクト観点の整理
`toaster= WindowsToaster(app_id)`について
- `WindowsToaster` は通知を送信するためのクラスで、`WindowsToaster(app_id)` はそのインスタンスを生成する。
内部的にはWindowsToaster.__init__(app_id)をしている。
- つまり`toaster` 変数は `WindowsToaster`クラスのインスタンスである。また、`WindowsToaster`クラスは`show_toast()` メソッドを持つ。

`toast = Toast()`について
- `Toast` は通知の内容とクリック動作を保持するクラスで、`Toast()` はそのインスタンスを生成する。同様に`Toast.__init__()`をしている。
- `Toast`クラスは`text_fields` と `launch_action`というデータ属性を保持する。
- `on_click_script` は `toast.launch_action` に流し込まれる値で、通知クリック時に OS が起動する対象パスになる。
