@echo off
REM 通知クリック時にWeztermをフォーカスするバッチファイル
REM ウィンドウを表示せずにPythonスクリプトを実行

cd /d "%~dp0"
echo [%date% %time%] focus_wezterm.bat executed >> ..\..\..\logs\focus_wezterm.log

REM wezterm cli用のソケットパスを設定（gui-sock-*を探す）
for %%f in ("%USERPROFILE%\.local\share\wezterm\gui-sock-*") do (
    set "WEZTERM_UNIX_SOCKET=%%f"
)
echo WEZTERM_UNIX_SOCKET=%WEZTERM_UNIX_SOCKET% >> ..\..\..\logs\focus_wezterm.log

uv run python focus_wezterm.py >> ..\..\..\logs\focus_wezterm.log 2>&1
