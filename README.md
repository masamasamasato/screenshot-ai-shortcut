# スクショ AI 質問（screenshot-ai-shortcut）

iPhone（iOS 27）の画面を 1 タップで撮影し、好みの AI にすぐ質問できる iOS ショートカットおよび GitHub Pages 配布サイトのリポジトリです。

## 配布ページ

- 公開 URL: [https://masamasamasato.github.io/screenshot-ai-shortcut/](https://masamasamasato.github.io/screenshot-ai-shortcut/)
- 使い方: 使う AI を選ぶ → その AI 用ショートカットを追加する（1 画面・2 タップ）
- `main` へマージすると、`.github/workflows/pages.yml` が GitHub Pages へ自動公開します。初回のみ、リポジトリの Settings → Pages で Source を **GitHub Actions** にしてください。

## ショートカット作成と iCloud リンク設定

配布用の iCloud リンクは、開発者が iPhone で 5 本のショートカットを作ってから登録します。

1. [docs/shortcuts.md](docs/shortcuts.md) の手順で、Apple / ChatGPT / Claude / Gemini / Grok 用のショートカットを組み立てる。
2. 各ショートカットの iCloud リンクをコピーする。
3. [`site/shortcuts.json`](site/shortcuts.json) の各 `icloudUrl` にリンクを貼る。
4. `main` にマージする。`icloudUrl` が空のあいだ、配布ページは作成ガイドへ案内し、リンク切れにはなりません。

作成ガイド: [docs/shortcuts.md](docs/shortcuts.md)

## 要件定義書

- [UI/UX 要件定義書（PDF）](docs/requirements.pdf)
- [UI/UX 要件定義書（Google スライド）](https://docs.google.com/presentation/d/1qKRkGfPjpcD153NEv8eYLd8bPyf9f1l4ovErnUUw1b8/edit)

## 対象 AI

| AI | アプリの事前導入 | 質問のしかた | 回答の見え方 |
| :--- | :--- | :--- | :--- |
| Apple 標準 | 不要 | 自動送信 | その場でポップアップ表示 |
| ChatGPT | 不要 | 自動送信 | その場でポップアップ表示 |
| Claude | 必要 | 自動送信（専用アクション） | その場で表示、または Claude アプリで確認 |
| Gemini | 必要 | 共有シートから送信 | Gemini アプリで確認 |
| Grok | 必要 | 共有シートから送信 | Grok アプリで確認 |

## ローカル確認

```bash
python3 -m http.server 4173 --directory site
```

ブラウザで `http://127.0.0.1:4173/` を開きます。
