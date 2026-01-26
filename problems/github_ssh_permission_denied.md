# GitHub SSH Permission Denied エラー

## 症状

```
git push -u origin main
git@github.com: Permission denied (publickey).
fatal: Could not read from remote repository.
```

## 原因

複数のGitHubアカウントを使い分けている場合、`~/.ssh/config`でホスト別にSSHキーを設定している。

```
Host github.com-hirose_suguru
    HostName github.com
    User git
    IdentityFile ~/.ssh/id_ed25519_hirose_suguru
    IdentitiesOnly yes
```

しかし、リモートURLが `git@github.com:...` のままだと、デフォルトのSSHキーが使われてしまい、認証に失敗する。

## 解決方法

リモートURLのホスト名を`~/.ssh/config`で定義したホスト名に変更する。

```bash
# 変更前
git remote -v
# origin  git@github.com:hirose-suguru/for_articles.git

# 変更後
git remote set-url origin git@github.com-hirose_suguru:hirose-suguru/for_articles.git
```

これにより、正しいSSHキー（`id_ed25519_hirose_suguru`）が使用されるようになる。

## 確認コマンド

```bash
# 現在のリモートURL確認
git remote -v

# SSH接続テスト
ssh -T git@github.com-hirose_suguru
```
