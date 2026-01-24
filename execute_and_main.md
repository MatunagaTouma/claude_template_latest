# main() と execute() の役割分離について

## ねらい
- `execute()` は「ロジックの本体」— 引数を受け取り、処理を行う関数
- `main()` は「入出力と終了コードの境界」— stdin読み込み、`execute()`呼び出し、終了処理

この分離により、処理の流れが読みやすくなり、再利用とテストがしやすくなります。

## 各関数の責務
### execute() の責務（PreToolUse/PostToolUse/UserPromptSubmit）
| 責務 | 説明 |
|------|------|
| ロジック実行 | スキップ判定、設定読み込み、メイン処理 |
| ログ記録 | `log_hook_execution()`, `debug_log()` |
| エラーハンドリング | try-exceptで例外を捕捉、`log_hook_error()` |
| ブロック処理 | 必要に応じて `stop_tool_use()` を呼び出す（PreToolUseのみ） |

### main() の責務
| 責務 | 説明 |
|------|------|
| stdin読み込み | 必要に応じてデータ取得 |
| execute()呼び出し | 取得したデータを渡す |
| エントリーポイント | `if __name__ == "__main__"` で呼び出す |

---

## 2つの呼び出しパターン（PreToolUse/PostToolUseの場合）

### パターン1: パッケージから呼ばれる場合
```
package.py
    └── from pretu_xxx import execute
    └── execute(tool_data)  # 直接呼び出し
```

パッケージはstdin読み込みを既に行っているため、`execute()`を直接呼び出す。

### パターン2: スタンドアロン実行の場合
```
$ echo '{"tool_name": "Read", ...}' | python pretu_xxx.py
    └── main()
        └── get_tool_data_from_stdin()  # stdin読み込み
        └── execute(tool_data)
```

直接実行時は`main()`がstdin読み込みを担当する。

---

## execute() を分けるメリット

### 1. テスト容易性
stdin や sys.exit に依存せず、引数→結果の関数として検証できる。

```python
# テストが書きやすい
def test_execute_skips_non_read_tool():
    tool_data = {"tool_name": "Write", "tool_input": {}}
    execute(tool_data)  # 例外なく終了することを確認

def test_execute_blocks_large_file():
    tool_data = {"tool_name": "Read", "tool_input": {"file_path": "/large/file.py"}}
    with pytest.raises(SystemExit):  # stop_tool_use()がsys.exit(0)を呼ぶ
        execute(tool_data)
```

### 2. 再利用性
他の呼び出し元から `execute()` を直接使える。

```python
# パッケージから複数のhookを呼び出す例
from pretu_large_file_check import execute as large_file_check
from pretu_banned_commands import execute as banned_commands_check

def run_all_checks(tool_data):
    large_file_check(tool_data)
    banned_commands_check(tool_data)
```

### 3. 副作用の集約
副作用（stdin読み込み）を `main()` に集約できる。

```python
# main() のみがstdinを扱う
def main():
    tool_data = get_tool_data_from_stdin()  # 副作用: stdin読み込み
    execute(tool_data)  # 純粋なロジック（stop_tool_use除く）
```

### 4. 可読性
`main()` が「入力→処理→終了」の一本道になり流れが追いやすい。

---

## main() に一本化するデメリット

### 1. テストが重くなる
stdin/print/exit を避けづらく、ユニットテストがやりにくい。

```python
# main() に一本化した場合のテスト（複雑）
def test_main_skips_non_read():
    with patch('sys.stdin', StringIO('{"tool_name": "Write"}')):
        main()  # stdinのモックが必要
```

### 2. 再利用が難しい
他のコードから呼ぶ際に I/O を切り離せない。

### 3. 副作用の拡散
ロジックと入出力が混ざるため、影響範囲が広がる。

### 4. 流れの見通しが落ちる
条件分岐が `main()` に集中し、読み取りコストが増える。

---

