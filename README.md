# grok-x-creator-toolkit

A read-only, draft-only Grok toolkit that a Chinese short-form creator uses every day to find topics, check originality before posting, and rewrite stories in a natural spoken voice. **It never auto-posts.**

Started December 2026. Built by a Chinese short-form creator with help from Grok and Grok Bot. This is a new project with an honest, short history — not an established open-source organization.

![Radar demo](docs/images/radar-demo.png)

<p>
  <img src="docs/images/originality-demo.png" alt="Originality demo" width="49%">
  <img src="docs/images/rewrite-demo.png" alt="Rewrite demo" width="49%">
</p>

## Why I built this

Writing short, spoken-Chinese joke posts is a daily craft. Three parts of that craft kept asking for a tool, not a vibe:

- Finding a topic means reading a lot of public posts and deciding which everyday moments are worth retelling in your own voice.
- Platforms care about original work. Before I post, I want a plain-language check: is this too close to something I already published, or too close to someone else's wording or media?
- The last mile is the rewrite. I usually dictate a story, then need two or three casual hooks to choose from.

This repository packages those three steps. All sample posts and stories in `examples/` are **invented and anonymized** for the demo. They are not real accounts, not real post IDs, and not anyone's private life.

## How Grok is used

| Module | What you give it | What Grok does | What you get |
| --- | --- | --- | --- |
| `radar` | A JSON list of posts, or an optional read-only X search | Scores each post 0–10 for joke potential, relatability, and originality headroom | A Markdown brief with links and a suggested personal angle |
| `originality` | A draft, optional media-source notes, and your own past posts | Judges risk and explains why, on top of a local similarity check | Risk level, reasons, and quality-focused rewrite tips |
| `rewrite` | A dictated story plus a YAML/Markdown style guide | Writes several spoken-Chinese hook variants | Drafts for you to edit. Nothing is published |

Live calls use the xAI API (OpenAI-compatible: `XAI_API_KEY`, optional `XAI_API_BASE` and `XAI_MODEL`). `--demo` does not call the API.

## Quickstart

Python 3.10+ . No API key is needed for the demo:

```bash
python -m pip install -r requirements.txt
python -m toolkit radar --demo
python -m toolkit originality --demo
python -m toolkit rewrite --demo
```

Live mode (optional):

```bash
cp .env.example .env
# Put XAI_API_KEY in the environment. For radar --live, also set X_BEARER_TOKEN.
python -m toolkit radar --input examples/radar/sample_posts.json
python -m toolkit originality --draft my_draft.txt --archive examples/originality/sample_archive.json
python -m toolkit rewrite --story my_story.txt --style toolkit/rewrite/style-guide.yaml
```

`--live` on radar is **read-only** X recent search. There is no code path that posts, likes, or follows.

## Modules

### 1. Radar — daily topic brief

Input is a JSON list of posts (`examples/radar/sample_posts.json` shows the shape). Grok scores the [rubric](docs/rubric.md). The brief lists the top picks with links and prints a full score table.

```bash
python -m toolkit radar --demo
python -m toolkit radar --input examples/radar/sample_posts.json -o brief.md
python -m toolkit radar --live --query "lang:zh -is:retweet"
```

The interesting part is the rubric, not a like-count sort: a news-summary post in the sample set scores ~2; a checkout-line misunderstanding scores ~8.7. The canned demo brief is also saved at `examples/radar/demo_output.md`.

### 2. Originality — pre-post self-check

This is a **quality and compliance** tool. It helps you publish original work and respect platform rules about reused or unattributed content. It is not a detector, and it is not a way to hide reused material.

Locally, it compares your draft to your own archive with character-level similarity (`toolkit/similarity.py`) and flags relay phrases or unattributed media notes. In live mode, Grok adds a judgment. A model cannot lower a clearly risky local baseline.

```bash
python -m toolkit originality --demo
python -m toolkit originality --draft draft.txt --archive past_posts.json --source-notes "my own photo"
python -m toolkit originality --draft draft.txt --archive past_posts.json --local-only
```

The bundled demo uses a draft that is intentionally close to an earlier sample post, so you can see a **HIGH** report. A fresher contrast draft is in `examples/originality/sample_draft_fresh.txt`.

### 3. Rewrite — spoken-Chinese hook variants

A dictated paragraph goes in; two or three short drafts come out, in first person or starting with “我有个朋友…”. Voice, length, and “do / don't” rules live in [`toolkit/rewrite/style-guide.yaml`](toolkit/rewrite/style-guide.yaml). You can point `--style` at your own YAML or Markdown file.

```bash
python -m toolkit rewrite --demo
python -m toolkit rewrite --story story.txt --variants 3
```

## Safety and design choices

- **Read-only and draft-only.** The toolkit never posts. A human reviews every brief and draft.
- **No secrets in the repo.** Copy `.env.example`. Keys, cookies, and session files are gitignored.
- **Sample data is fake.** Placeholder authors such as `sample-author-a` and `https://example.com/x/status/...` links only.
- **Rate limits and attribution.** Live X search is optional and read-only. If a draft leans on someone else's wording or media, the originality report says so plainly.
- **Not a filter-evasion helper.** Tips talk about writing a new moment, crediting a source, or not republishing the same joke. They do not talk about slipping past a review.

## Tests

```bash
python -m pip install -r requirements-dev.txt
pytest
```

GitHub Actions runs the same tests and the three `--demo` commands (see `.github/workflows/tests.yml`).

## Roadmap

Honest, and not done yet:

- Package the daily brief as a Grok Bot skill or plugin.
- An English-language style guide and rewrite path.
- A weekly “outlier” recap of which of your own posts ran ahead of your baseline (still draft-only).

## License

MIT. See [LICENSE](LICENSE). Architecture notes are in [docs/architecture.md](docs/architecture.md).

---

## 中文说明

这是一个只读、只出草稿的 Grok 工具集，给写中文口语短段子的人日常用：找当天的话题、发帖前做原创和重复内容自查、把口述故事改成几个不同开头的口语稿。**它不会自动发帖。**

项目从 2026 年 12 月开始，由一位中文短内容创作者在 Grok / Grok Bot 的协助下写成。历史很短，仓库也不假装自己是一个做了很久的开源组织。

`examples/` 里的帖子、草稿和故事都是为演示编的匿名样例，不是真实账号，也不是任何人的私事。

### 三个模块

1. **radar（热点雷达）**：读入一组帖子（JSON，或可选的、只读的 X 搜索），用 Grok 按「段子潜力 / 共鸣感 / 还能否用自己的话重讲」打 0–10 分，输出带链接的 Markdown 简报。评分标准见 [docs/rubric.md](docs/rubric.md)。
2. **originality（原创自查）**：对照你自己的旧稿做本地相似度，再叠加启发式标记和（可选的）Grok 判断，给出风险等级、原因和改写建议。这是质量与合规工具，用来帮你发出真正的原创、遵守平台对重复或未注明来源内容的规则，**不是**用来规避检测的。
3. **rewrite（段子改写）**：把一段口述改成两三条口语短稿，第一人称或「我有个朋友…」开头，风格写在 [toolkit/rewrite/style-guide.yaml](toolkit/rewrite/style-guide.yaml)，可以换成自己的文件。

### 怎么运行

```bash
python -m pip install -r requirements.txt
python -m toolkit radar --demo
python -m toolkit originality --demo
python -m toolkit rewrite --demo
```

演示模式不需要 API 密钥，也不会访问网络。正式打分、判断和改写需要在环境变量里提供 `XAI_API_KEY`（兼容 OpenAI 接口的 xAI API）。`radar --live` 只调用 X 的搜索接口，仓库里没有发帖、点赞或关注的代码。

### 设计上的选择

只出草稿，发不发出去由人决定；密钥不进仓库；示例数据全部脱敏；自查的建议只谈「换一个新的生活瞬间」或「标明来源」，不谈怎么让旧稿看起来不像重复。

许可证为 MIT。更完整的流程说明见 [docs/architecture.md](docs/architecture.md)。
