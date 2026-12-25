# スクショ AI 質問（screenshot-ai-shortcut）

iPhone（iOS 27）の画面を 1 タップで撮影し、好みの AI にすぐ質問できる iOS ショートカットおよび GitHub Pages 配布サイトのリポジトリです。

## 配布ページ

- 公開 URL: [https://masamasamasato.github.io/screenshot-ai-shortcut/](https://masamasamasato.github.io/screenshot-ai-shortcut/)
- 使い方: 使う AI を選ぶ → その AI 用ショートカットを追加する（1 画面・2 タップ）
- `main` へマージすると、`.github/workflows/pages.yml` が GitHub Pages へ自動公開します。初回のみ、リポジトリの Settings → Pages で Source を **GitHub Actions** にしてください。

## ショートカットの生成と配布

5 本の署名済み `.shortcut` は `scripts/build-shortcuts.py` で生成し、配布ページから 1 タップで追加できます。

1. `python3 scripts/build-shortcuts.py` を実行する。
2. スクリプトが Apple / ChatGPT / Claude / Gemini / Grok 用の binary plist を作り、[Shortcuty Sign](https://sign.shortcuty.app/sign) で公開署名（`AEA1`）する。
3. 署名済みファイルは `site/shortcuts/` に保存される。
4. [`site/shortcuts.json`](site/shortcuts.json) の `shortcutFile` が各ファイルを指す。`icloudUrl` がある場合はそちらを優先する。

作成ガイド: [docs/shortcuts.md](docs/shortcuts.md)

## 要件定義書

- [UI/UX 要件定義書（PDF）](docs/requirements.pdf)
- [UI/UX 要件定義書（Google スライド）](https://docs.google.com/presentation/d/1qKRkGfPjpcD153NEv8eYLd8bPyf9f1l4ovErnUUw1b8/edit)

## 確定した UI/UX 方針

- **AI の選び方**：普段使う AI を 1 つ固定して 1 タップ即起動（変えたいときは配布ページからいつでも切り替え可能）
- **質問の入力体験**：自由入力＋定型文チップ（要約・翻訳・解説）
- **回答の見せ方**：質問文をコピーし、撮ったスクショを共有シートで対象 AI へ渡す。貼り付けて送信したあと、AI アプリで回答を確認する
- **起動方法の推し**：背面タップ（ダブルタップ）

## 対象 AI

| AI | アプリの事前導入 | 質問のしかた | 回答の見え方 |
| :--- | :--- | :--- | :--- |
| Apple 標準 | 不要 | 質問をコピーし、スクショを共有シートで渡す | 共有先の AI で確認 |
| ChatGPT | 不要 | 質問をコピーし、スクショを共有シートで渡す | ChatGPT アプリで確認 |
| Claude | 必要 | 質問をコピーし、スクショを共有シートで渡す | Claude アプリで確認 |
| Gemini | 必要 | 質問をコピーし、スクショを共有シートで渡す | Gemini アプリで確認 |
| Grok | 必要 | 質問をコピーし、スクショを共有シートで渡す | Grok アプリで確認 |

## ローカル確認

```bash
python3 scripts/build-shortcuts.py
python3 -m http.server 4173 --directory site
```

ブラウザで `http://127.0.0.1:4173/` を開きます。
