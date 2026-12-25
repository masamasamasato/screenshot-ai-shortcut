# スクショ AI 質問（screenshot-ai-shortcut）

iPhone（iOS 27）の画面を 1 タップで撮影し、Apple または ChatGPT にその場で質問できる iOS ショートカットおよび GitHub Pages 配布サイトのリポジトリです。質問のコピーや手動の貼り付けは不要です。

## 配布ページ

- 公開 URL: [https://masamasamasato.github.io/screenshot-ai-shortcut/](https://masamasamasato.github.io/screenshot-ai-shortcut/)
- 使い方: 使う AI を選ぶ → その AI 用ショートカットを追加する（1 画面・2 タップ）
- `main` へマージすると、`.github/workflows/pages.yml` が GitHub Pages へ自動公開します。初回のみ、リポジトリの Settings → Pages で Source を **GitHub Actions** にしてください。

## ショートカットの生成と配布

2 本の署名済み `.shortcut` は `scripts/build-shortcuts.py` で生成し、配布ページから 1 タップで追加できます。

1. `python3 scripts/build-shortcuts.py` を実行する。
2. スクリプトが Apple / ChatGPT 用の binary plist を作り、[Shortcuty Sign](https://sign.shortcuty.app/sign) で公開署名（`AEA1`）する。
3. 署名済みファイルは `site/shortcuts/` に保存される。
4. [`site/shortcuts.json`](site/shortcuts.json) の `shortcutFile` が各ファイルを指す。`icloudUrl` がある場合はそちらを優先する。

作成ガイド: [docs/shortcuts.md](docs/shortcuts.md)

## 要件定義書

- [UI/UX 要件定義書（PDF）](docs/requirements.pdf)
- [UI/UX 要件定義書（Google スライド）](https://docs.google.com/presentation/d/1qKRkGfPjpcD153NEv8eYLd8bPyf9f1l4ovErnUUw1b8/edit)

## 確定した UI/UX 方針

- **AI の選び方**：普段使う AI を 1 つ固定して 1 タップ即起動（変えたいときは配布ページからいつでも切り替え可能）
- **質問の入力体験**：自由入力＋定型文チップ（要約・翻訳・解説）
- **回答の見せ方**：撮ったスクショと質問を「モデルを使用」へ直接渡し、その場で回答を表示する。追加の質問もできる。必要なら回答をコピーするか、ChatGPT アプリで続ける
- **起動方法の推し**：背面タップ（ダブルタップ）

## 対象 AI

| AI | アプリの事前導入 | 質問のしかた | 回答の見え方 |
| :--- | :--- | :--- | :--- |
| Apple | 不要 | スクショと質問を Apple Intelligence へ直接渡す | その場で表示（追加質問可） |
| ChatGPT | 不要 | スクショと質問を ChatGPT へ直接渡す | その場で表示（追加質問可）。アプリでも継続可 |

## ローカル確認

```bash
python3 scripts/build-shortcuts.py
python3 scripts/test-shortcuts.py
python3 -m http.server 4173 --directory site
```

ブラウザで `http://127.0.0.1:4173/` を開きます。
