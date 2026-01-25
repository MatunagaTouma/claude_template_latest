# Notification Hook

Claude Code の Notification フックに関するドキュメント。

## 概要

Notification フックは特定のイベントで発火し、ユーザーに通知を送るために使用される。

## notification_type の種類

| タイプ | 説明 | 発火タイミング |
|--------|------|----------------|
| `permission_prompt` | パーミッション要求 | Claude がパーミッションを求める時 |
| `idle_prompt` | アイドル通知 | **60秒以上**のアイドル後、入力待ち時 |
| `auth_success` | 認証成功 | 認証が成功した時 |
| `elicitation_dialog` | MCP elicitation | MCP ツールの elicitation が必要な時 |

## stdin データ形式

Notification フックには以下の形式で JSON データが渡される：

```json
{
  "session_id": "21459c91-2c4e-48c1-8b67-2dcf3fc3c0ef",
  "transcript_path": "C:\\Users\\...\\session.jsonl",
  "cwd": "C:\\Users\\...\\project",
  "hook_event_name": "Notification",
  "message": "Claude is waiting for your input",
  "notification_type": "idle_prompt"
}
```

## idle_prompt に関する重要な知見

### 発火条件

`idle_prompt` は応答完了後**すぐには発火しない**。

1. Claude Code が応答を完了
2. Stop フックが発火
3. **60秒以上**ユーザーが何も入力しない
4. `idle_prompt` の Notification フックが発火

### 二重通知の問題

Stop フックで完了通知を実装している場合、`idle_prompt` も通知を送ると二重通知になる。

**タイムライン例**：
```
[22:55:59] Stop フック → 通知「タスクが完了しました」
[22:57:00] idle_prompt → 通知「入力をお待ちしています」（60秒後）
```

### 解決策

`notification_package.py` で `idle_prompt` をスキップする：

```python
notification_type = hook_data.get("notification_type", "")
if notification_type == "idle_prompt":
    debug_log("idle_prompt: skipped (handled by Stop hook)")
    return
```

## 現在の実装方針

- **Stop フック**: タスク完了通知を担当
- **Notification フック**: `idle_prompt` 以外のタイプ（`permission_prompt` など）を処理

## 参考

- Stop フック: `.claude/hooks/scripts/fundamental/stop_package.py`
- Notification フック: `.claude/hooks/scripts/fundamental/notification_package.py`
