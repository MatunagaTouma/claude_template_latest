# PreToolUse Hook ブロック仕様

Claude Code の PreToolUse hook でツール実行をブロックする方法のドキュメント。

## Exit Code の意味

| Exit Code | 動作 | stdout | stderr |
|-----------|------|--------|--------|
| `0` | 許可 | トランスクリプトに含まれる | - |
| `1` | 警告（続行） | - | ユーザーに表示（Claudeには見えない） |
| `2` | **ブロック** | - | **Claudeにフィードバック** |

## ブロック方法

### 方法A: stderr + exit(2)（推奨）

シンプルで軽量。

```python
import sys

def block_operation(reason: str):
    """ツール実行をブロックする"""
    print(reason, file=sys.stderr)
    sys.exit(2)
```

**ポイント**:
- `file=sys.stderr` で標準エラー出力に書き込む
- `sys.exit(2)` でブロックを通知
- stderr の内容が Claude にフィードバックされる

### 方法B: JSON stdout + exit(0)

構造化された出力が必要な場合。

```python
import json
import sys

def block_operation(reason: str):
    """ツール実行をブロックする（JSON形式）"""
    output = {
        "hookSpecificOutput": {
            "permissionDecision": "deny",
            "permissionDecisionReason": reason
        }
    }
    print(json.dumps(output))  # stdout に出力
    sys.exit(0)  # JSON形式の場合は exit(0) でOK
```

**ポイント**:
- `hookSpecificOutput.permissionDecision` が `"deny"` ならブロック
- JSON形式で stdout に出力
- exit(0) でも `permissionDecision: "deny"` が優先される

## JSON出力の完全な構造

```json
{
  "hookSpecificOutput": {
    "permissionDecision": "allow|deny|ask",
    "permissionDecisionReason": "ブロック理由（Claudeに表示）",
    "updatedInput": {
      "field": "modified_value"
    }
  },
  "systemMessage": "Claudeへの追加説明"
}
```

| フィールド | 必須 | 説明 |
|-----------|------|------|
| `permissionDecision` | Yes | `allow`/`deny`/`ask` |
| `permissionDecisionReason` | No | ブロック理由 |
| `updatedInput` | No | ツール入力の修正 |
| `systemMessage` | No | Claudeへの追加コンテキスト |

## よくある間違い

### ❌ stdout + exit(2)

```python
print("ブロックしました")  # stdout
sys.exit(2)  # stderr をClaudeに送る
```

`exit(2)` は **stderr** を Claude に送るため、stdout のメッセージは無視される。

### ❌ stdout + exit(1)

```python
print("ブロックしました")
sys.exit(1)
```

`exit(1)` は警告扱いで、ツール実行は**続行される**。

### ❌ stderr + exit(0)

```python
print("ブロックしました", file=sys.stderr)
sys.exit(0)
```

`exit(0)` は許可扱いで、ツール実行は**続行される**。

## 方法の選択基準

| 基準 | 方法A | 方法B |
|------|-------|-------|
| シンプルさ | ◎ | ○ |
| コンテキスト消費 | 少ない | やや多い |
| 構造化出力 | × | ◎ |
| ツール入力の修正 | × | ◎（updatedInput） |

**通常は方法Aを推奨**。ツール入力を修正したい場合のみ方法Bを使用。

## 参考

- 公式ドキュメント: https://github.com/anthropics/claude-code
- context7: /anthropics/claude-code
