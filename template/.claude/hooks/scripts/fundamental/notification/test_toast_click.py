#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_toast_click.py
通知クリック動作のテストスクリプト

テスト項目:
1. WindowsToaster vs InteractableWindowsToaster の違い
2. on_activated コールバックの動作
3. launch_action でのファイルパス起動

Usage:
    uv run python .claude/hooks/scripts/fundamental/notification/test_toast_click.py
"""
import sys
import time
from pathlib import Path

# focus_wezterm.pyの絶対パス
FOCUS_SCRIPT = Path(__file__).parent / "focus_wezterm.py"
FOCUS_BAT = Path(__file__).parent / "focus_wezterm.bat"


def test_1_basic_toast():
    """テスト1: 基本的なWindowsToaster（クリック処理なし）"""
    print("\n=== テスト1: WindowsToaster（基本） ===")
    from windows_toasts import Toast, WindowsToaster

    toaster = WindowsToaster("Test 1")
    toast = Toast(["テスト1: 基本通知", "クリックしても何も起きません"])
    toaster.show_toast(toast)
    print("通知を送信しました")


def test_2_interactable_with_callback():
    """テスト2: InteractableWindowsToaster + on_activated（スクリプト実行中のみ有効）"""
    print("\n=== テスト2: InteractableWindowsToaster + on_activated ===")
    from windows_toasts import InteractableWindowsToaster, Toast, ToastActivatedEventArgs

    toaster = InteractableWindowsToaster("Test 2")
    toast = Toast(["テスト2: コールバック付き", "5秒以内にクリックしてください"])

    def on_click(args: ToastActivatedEventArgs):
        print(f">>> クリックされました! arguments={args.arguments}")
        # ここでfocus_weztermを実行
        import subprocess
        subprocess.run(["python", str(FOCUS_SCRIPT)])

    toast.on_activated = on_click  # show_toastの前に設定
    toaster.show_toast(toast)

    print("5秒間待機中...（この間にクリックするとコールバックが発火）")
    time.sleep(5)
    print("待機終了")


def test_3_launch_action_url():
    """テスト3: launch_action でURL起動"""
    print("\n=== テスト3: launch_action（URL） ===")
    from windows_toasts import Toast, WindowsToaster

    toaster = WindowsToaster("Test 3")
    toast = Toast(["テスト3: URL起動", "クリックするとGoogleが開きます"])
    toast.launch_action = "https://www.google.com"
    toaster.show_toast(toast)
    print("通知を送信しました")


def test_4_launch_action_file():
    """テスト4: launch_action でファイルパス起動"""
    print("\n=== テスト4: launch_action（ファイルパス） ===")
    from windows_toasts import Toast, WindowsToaster

    script_path = str(FOCUS_SCRIPT.resolve())
    print(f"スクリプトパス: {script_path}")

    toaster = WindowsToaster("Test 4")
    toast = Toast(["テスト4: スクリプト起動", "クリックするとfocus_wezterm.pyが実行されます"])
    toast.launch_action = script_path
    toaster.show_toast(toast)
    print("通知を送信しました")


def test_5_launch_action_protocol():
    """テスト5: launch_action でfile://プロトコル"""
    print("\n=== テスト5: launch_action（file://プロトコル） ===")
    from windows_toasts import Toast, WindowsToaster

    script_path = FOCUS_SCRIPT.resolve().as_uri()  # file:///... 形式
    print(f"URI: {script_path}")

    toaster = WindowsToaster("Test 5")
    toast = Toast(["テスト5: file://プロトコル", "クリックでスクリプト起動"])
    toast.launch_action = script_path
    toaster.show_toast(toast)
    print("通知を送信しました")


def test_6_launch_action_bat():
    """テスト6: launch_action でバッチファイル起動"""
    print("\n=== テスト6: launch_action（バッチファイル） ===")
    from windows_toasts import Toast, WindowsToaster

    bat_path = str(FOCUS_BAT.resolve())
    print(f"バッチファイル: {bat_path}")
    print(f"存在確認: {FOCUS_BAT.exists()}")

    toaster = WindowsToaster("Test 6")
    toast = Toast(["テスト6: バッチファイル経由", "クリックでWeztermをフォーカス"])
    toast.launch_action = bat_path
    toaster.show_toast(toast)
    print("通知を送信しました")


def main():
    print("=" * 60)
    print("Windows Toast クリック動作テスト")
    print("=" * 60)
    print(f"Python: {sys.executable}")
    print(f"focus_wezterm.py 存在: {FOCUS_SCRIPT.exists()}")
    print(f"focus_wezterm.py パス: {FOCUS_SCRIPT.resolve()}")

    tests = [
        ("1", "基本通知（クリック処理なし）", test_1_basic_toast),
        ("2", "on_activatedコールバック（5秒待機）", test_2_interactable_with_callback),
        ("3", "launch_action URL", test_3_launch_action_url),
        ("4", "launch_action ファイルパス(.py)", test_4_launch_action_file),
        ("5", "launch_action file://プロトコル", test_5_launch_action_protocol),
        ("6", "launch_action バッチファイル(.bat)", test_6_launch_action_bat),
    ]

    # コマンドライン引数があればそれを使用
    if len(sys.argv) > 1:
        choice = sys.argv[1].strip().lower()
    else:
        print("\nテスト選択:")
        for num, desc, _ in tests:
            print(f"  {num}: {desc}")
        print("  a: 全て実行")
        print("  q: 終了")
        choice = input("\n選択 > ").strip().lower()

    if choice == 'q':
        return
    elif choice == 'a':
        for _, _, func in tests:
            func()
            time.sleep(2)
    else:
        for num, _, func in tests:
            if num == choice:
                func()
                break
        else:
            print(f"無効な選択: {choice}")


if __name__ == "__main__":
    main()
