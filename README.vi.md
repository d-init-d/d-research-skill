# D Research (Tiếng Việt)

![D Research — evidence-grounded research for AI agents](.github/assets/d-research-readme.png)

[![CI](https://github.com/d-init-d/d-research-skill/actions/workflows/lint-and-self-test.yml/badge.svg?branch=main)](https://github.com/d-init-d/d-research-skill/actions/workflows/lint-and-self-test.yml)
[![Latest stable release](https://img.shields.io/github/v/release/d-init-d/d-research-skill?sort=semver)](https://github.com/d-init-d/d-research-skill/releases/latest)
[![License: CC BY-NC 4.0](https://img.shields.io/badge/License-CC%20BY--NC%204.0-lightgrey.svg)](LICENSE)
[![Link check](https://github.com/d-init-d/d-research-skill/actions/workflows/link-check.yml/badge.svg)](https://github.com/d-init-d/d-research-skill/actions/workflows/link-check.yml)

**Từ câu hỏi nghiên cứu đến báo cáo có trích dẫn. Truy ngược từng nhận định về bản ghi nguồn, đối chiếu bằng chứng mâu thuẫn và xem phần nào còn bỏ ngỏ.**

[English](README.md) · [v3.11.0](https://github.com/d-init-d/d-research-skill/releases/tag/v3.11.0) · [Thay đổi](CHANGELOG.md) · [Đóng góp](https://github.com/d-init-d/d-research-skill/blob/main/CONTRIBUTING.md) · [Bảo mật](https://github.com/d-init-d/d-research-skill/blob/main/SECURITY.md)

Mã nguồn được cung cấp cho mục đích phi thương mại, cần ghi công · [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)

## Bắt đầu nhanh

Tải `d-research-3.11.0-runtime.tar.gz` và tệp `.sha256` tương ứng từ [trang phát hành](https://github.com/d-init-d/d-research-skill/releases/tag/v3.11.0). Đặt cả hai trong thư mục dự án mới, rồi dùng Bash trên Linux và Python 3.10+ để cài skill và tạo sổ bằng chứng.

```
set -eu
sha256sum -c d-research-3.11.0-runtime.tar.gz.sha256
mkdir -p .agents/skills
test ! -e .agents/skills/d-research
tar -xzf d-research-3.11.0-runtime.tar.gz -C .agents/skills
test -f .agents/skills/d-research/SKILL.md
mkdir review-demo
python3 .agents/skills/d-research/scripts/evidence_ledger.py init --out review-demo/evidence.csv
```

Khi thấy `created review-demo/evidence.csv`, mở tệp CSV để xem 37 tiêu đề cột. Lệnh này chạy cục bộ, chưa thu thập nguồn hay ghi dòng bằng chứng nào.

### Thử so sánh hai công cụ

> Dùng D Research để so sánh hai công cụ tự động hóa trình duyệt cho việc kiểm tra khả năng tiếp cận hằng tuần. Hãy trình bày kế hoạch trước, sau đó đối chiếu tài liệu công khai và phản hồi cộng đồng. Ghi nguồn, ngày truy cập và những điểm chưa xác minh được.

**Ví dụ minh họa** · “Tài liệu xác nhận trình duyệt được hỗ trợ. Độ ổn định khi chạy tác vụ hằng tuần của nhóm vẫn chưa được kiểm thử.” Tách hai nhận định để tránh dùng cùng một trích dẫn cho phần chưa được kiểm chứng.

[Cài đặt trên Windows và các môi trường khác](#cài-đặt) · [Ví dụ khảo sát kỹ thuật](examples/technical-research.md)

## Tổng quan nhanh

| Mục | D Research cung cấp |
|---|---|
| Người dùng chính | AI agent, người vận hành agent, researcher, developer hoặc team cần kết quả research có nguồn và có thể kiểm tra lại. |
| Cách truy cập | Read-only mặc định. Các thao tác lưu trữ hoặc mutation API do người dùng ủy quyền rõ ràng vẫn khả dụng qua command chuyên dụng hoặc `--intent archive\|mutation`. |
| Cấu trúc research | Nhánh tài liệu/chính thống và nhánh social/community cùng bắt đầu từ vòng đầu; chạy song song thật khi runtime hỗ trợ, nếu không thì xen kẽ và ghi đúng chế độ. |
| Đầu ra | Evidence ledger, citation file, bảng trích xuất, frontier ledger, coverage map, research plan, report, metadata tái lập. |
| Kiểm chứng | Self-test offline, internal-reference check, dogfood bench 12 task, frontier bench 52 task / 26 class. |
| Ranh giới an toàn | Không bypass login, paywall, captcha, rate limit, robots restriction hoặc access control. Nguồn bị chặn thì ghi blocker report. |

## Khi nào nên dùng

Dùng D Research khi bạn muốn agent:

- trả lời bằng nguồn rõ ràng, có quote/value và confidence;
- thu thập dữ liệu công khai hợp pháp nhưng vẫn giữ audit trail;
- xử lý PDF, bảng HTML, JSON-LD, API, archive, Wikidata, DOI/PMID/arXiv/ISBN;
- làm systematic review, fact verification, research kỹ thuật, market/public-data scan hoặc task dài nhiều bước;
- làm investigative OSINT có scope, research social đa nền tảng, threat intelligence được ủy quyền hoặc tự audit dữ liệu bị lộ;
- kiểm tra sau mỗi lần upgrade rằng skill không yếu đi.

Không dùng skill này để bypass access control, nhắm vào trẻ vị thành niên,
stalking/doxxing/quấy rối, giữ hoặc thử secret bị đánh cắp, deanonymize người
khác khi không có thẩm quyền, hay biến nó thành live monitoring service nếu
chưa có hệ thống vận hành riêng.

## Phạm vi sản phẩm

Đây là **skill package**, không phải app, API server, crawler SaaS hay package Python. Agent đọc `SKILL.md` và làm theo workflow. Các file trong `references/`, `adapters/`, `templates/`, `examples/` và `scripts/` là tài liệu và helper để agent làm research nhất quán hơn.

Các script trong `scripts/` là helper tùy chọn, nhỏ và dễ audit. Chúng hỗ trợ workflow nhưng không thay thế agent.

Một nhánh chỉ được đánh dấu hoàn tất khi ID hoạt động và nguồn resolve tới log
thực thi cùng capture có SHA-256 khớp. Search snippet, parser output, URL chưa
đọc hoặc counter do evaluator tự ghi không được xem là bằng chứng đã research.

## Vòng đời research (v3.x)

Skill được tổ chức theo tám trụ vòng đời. Mỗi trụ là một bước nhỏ, kết quả của trụ này là đầu vào cho trụ kế tiếp.

| # | Trụ | Việc gì xảy ra | File chính |
|---|---|---|---|
| 0 | **intake** | Phân loại dạng research, độ sâu, safety posture, output artifact, authority/source basin và route trước khi mở nguồn. | `references/research-intake.md` |
| 1 | **discover** | Hiểu mục tiêu, chia câu hỏi, tạo source map, sinh fanout query. | `references/topic-decomposition.md`, `references/source-discovery.md`, `references/query-patterns.md` |
| 2 | **fetch** | Probe browser-first + lawful fallback; HTTP cache opt-in dùng chung; resolve canonical ID (DOI/PMID/arXiv/ISBN) trước khi search rộng. | `adapters/playwright.md`, `references/anti-bot-fallback.md`, `references/http-cache.md`, `scripts/citation_resolver.py` |
| 3 | **extract** | Lấy text, table, structured data (JSON-LD, microdata, RDFa), PDF / DOCX / EPUB / XLSX / mbox, OCR ảnh. | `references/data-extraction-toolbox.md`, `references/multi-format-extraction.md`, `scripts/multi_extract.py`, `scripts/pdf_extract.py`, `scripts/ocr.py` |
| 4 | **analyze** | Clean, dedup, score nguồn, đi citation graph, semantic retrieval, dò contradiction. | `scripts/data_clean.py`, `scripts/dedup_near.py`, `scripts/score_source.py`, `scripts/citation_graph.py`, `scripts/embed_corpus.py` |
| 5 | **synthesize** | Tổng hợp claim atomic; apply synthesis pattern; render citation theo style yêu cầu. | `references/synthesis-patterns.md`, `references/citation-management.md`, `scripts/citation_render.py` |
| 6 | **report** | Render báo cáo (Markdown / PDF / DOCX / HTML); lint claim coverage. | `references/report-generation.md`, `scripts/report_render.py` |
| 7 | **audit** | Ký ledger (HMAC-SHA256), export PROV-O JSON-LD, kiểm tra reproducibility, ghi run metadata. | `references/evidence-ledger.md`, `scripts/evidence_ledger.py`, `scripts/run_metadata.py` |

[Lịch sử phiên bản](CHANGELOG.md) · [Nâng cấp từ v3.1.1 lên v3.2.0](docs/upgrade-v3.1.1-to-v3.2.0.md)

## Tính năng chính

- Workflow nghiên cứu cốt lõi: hiểu mục tiêu, chia câu hỏi, tìm nguồn, trích xuất, ledger chứng cứ, kiểm tra mâu thuẫn, tổng hợp.
- Research intake Step 0: phân loại dạng nghiên cứu, research depth (fast / standard / completeness-first), safety posture, authority/source basin, output artifact, freshness/language scope và route trước khi mở nguồn. Bao gồm due diligence / investigation, policy / standards analysis và creative / cultural research. Xem `references/research-intake.md`.
- Execution gates portable: trước khi trả lời các task không tầm thường, agent kiểm source map, coverage/recall, no-single-basin, identity/date/inference, evidence verification và synthesis readiness. Xem `references/execution-gates.md`.
- Research đa kênh: web search, browser automation, fetch-only, public API, Wayback/archive, Wikidata, GraphQL và database read-only khi user cấp quyền.
- Evidence ledger v3.3 có 37 cột cho claim/lead, tier, subject/purpose, source
  access, social lineage, sensitivity, reporting/redaction/retention và scope
  authorization; ledger 14/19/22/23 cột cũ vẫn đọc, ký và verify được.
- Source scoring v2 tách năm trục tự động (type, authority, freshness, traceability, independence) khỏi ba gate review bắt buộc do người đánh giá quyết định (relevance, method transparency, access quality); xem `scripts/score_source.py` và `references/source-quality-rubric.md`.
- Citation export/render: BibTeX `@article`/`@book`/`@inproceedings` qua metadata sidecar tùy chọn, RIS, APA, MLA, IEEE, Chicago, Vancouver, Harvard, Nature, Science, ACM, AMA.
- Citation resolver cho academic identifiers: DOI, PMID, arXiv ID, ISBN. `scripts/citation_resolver.py` resolve qua các API công khai miễn phí (CrossRef, Datacite, NCBI, arXiv, Open Library, Unpaywall), emit BibTeX hoặc evidence-ledger row. Là Step 0 fast path khi user paste sẵn DOI/PMID/arXiv ID/ISBN — bỏ qua workflow research đầy đủ vì đã có canonical metadata trong 1 request. Xem `adapters/citation-resolver.md`.
- Report generator: `scripts/report_render.py` tạo báo cáo Markdown có cấu trúc từ workspace nghiên cứu (plan + evidence ledger + screening log). Hỗ trợ init skeleton, render final report, lint kiểm tra claim coverage, và export PDF/DOCX/HTML qua pandoc. Xem `references/report-generation.md`.
- Semantic retrieval: `scripts/embed_corpus.py` tìm kiếm trên corpus text hoặc evidence ledger bằng cosine similarity. Mặc định `auto` ưu tiên `sentence-transformers` cục bộ khi đã cài, rồi fallback sang `local-hashing` deterministic tích hợp sẵn; stub chỉ dùng khi chỉ định rõ cho test. Cài extra embeddings để có độ tương đồng ngữ nghĩa từ model; fallback phù hợp nhất với lexical overlap và biến thể chính tả. Xem `references/semantic-retrieval.md`.
- PRISMA 2020 systematic review và template flow diagram.
- Data extraction toolbox: HTML tables, JSON-LD, embedded JSON, sitemaps, RSS, OAI-PMH, REST/GraphQL, PDFs.
- Long-horizon research protocol: tạo workspace riêng, `research-plan.json`, `PLAN.md`, approval gate, notes, sections, report, checklist.
- Frontier search cho follow-up theo evidence gap: khi pass đầu để lại sub-question chưa đủ chứng cứ hoặc thông tin obscure/long-tail, agent dựng một priority queue nhỏ trên các node ứng viên (query, URL, file, API, citation, repo, alias, archive), chấm điểm theo gap còn lại, đào nhánh ưu tiên cao trước, và dừng khi evidence saturation. Không phải pathfinding theo nghĩa CS (không A*/Dijkstra); chỉ là best-first search có ràng buộc. Có `frontier-ledger.csv` và `coverage-map.json` đi kèm `evidence-ledger.csv`. Vẫn không bypass access control. Xem `references/frontier-search.md`.
- Fact-verification fast path cho câu hỏi atomic (1 entity, 1 attribute, có primary source xác định, đáp án 1 câu/1 quote): SHA commit, version package, giới hạn pagination của API, 1 điều khoản license. Bỏ qua decompose/source map/query fanout/crawl; gọi primary source 1 lần, quote nguyên văn, ghi 1 dòng ledger với 1 lần re-check độc lập, rồi report. Nếu primary source trả non-2xx, hai mirror mâu thuẫn, hoặc user hỏi tiếp "tại sao/như thế nào" thì bail về workflow broad. Không nhảy sang `references/frontier-search.md` từ branch này. Xem `references/fact-verification.md`.
- Scoped person OSINT (`R2`) cho entity/alias resolution, timeline nghề nghiệp,
  quan hệ công khai, contradiction và frontier public-professional. Không còn
  cap cứng 25 dòng; dừng theo saturation, scope, risk và resource budget.
  Private-person cần authorization hoặc public-interest review; minors,
  stalking/doxxing/quấy rối, real-time whereabouts, secret và sensitive
  retention vẫn hard-stop. Xem `references/person-aggregation.md`.
- Social đa nền tảng: capture tier chỉ nói cách lấy và kiểm tra integrity; mỗi
  item được phân loại riêng theo speaker identity, quan hệ với claim, content
  origin, lineage và reporting disposition. `to-ledger` mặc định tạo lead; phần
  `Non-official / unverified leads` luôn tách khỏi `Main findings`. Xem
  `references/social-source-research.md`.
- Investigation policy: `investigation_policy.py` kiểm `R0` public research,
  `R1` deep investigation, `R2` person OSINT, `R3` self-exposure và `R4`
  authorized security dưới một sàn `RX` không thể nới. `research_plan.py
  bind-policy` khóa đúng bytes của scope vào mọi task.
- Leak handling: public reporting được dùng như nguồn bình thường; provider có
  quyền và dữ liệu user cung cấp bị giới hạn theo scope; raw leak chỉ tạo lead
  metadata đã redact; password/token/session/key không được lấy, giữ, thử hoặc
  xuất. Xem `references/leaked-data-handling.md` và
  `references/self-exposure-audit.md`.
- Eval harness offline hai tầng để bắt regression và đo upgrade: `examples/evals/dogfood-bench.json` là Tier 1 regression guard (12 task), `examples/evals/frontier-bench.json` là Tier 2 frontier probe bench 3.0 (52 task, 26 class), harness stdlib-only là `scripts/run_dogfood.py` với `self-test`, `validate`, `list`, `render`, `score`, `score-all`, `compare`, `baseline`. CI chỉ chạy schema/self-test offline. Mỗi task canonical có `run-result.json` schema 2.1 và ledger; để score một task dùng `npm run eval:score -- DF-001 path/to/ledger.csv --run-result path/to/run-result.json`. Để so sánh bản cũ/mới dùng `score-all --runs-dir` rồi `compare`. Đây không phải leaderboard và không ship điểm số per-agent. Xem `docs/eval.md`.
- Anti-bot fallback chain cho nguồn public quan trọng bị Cloudflare, JS challenge, captcha, 403, 429 hoặc lỗi browser/fetch lặp lại: thử đúng một chuỗi hợp pháp API/static form -> public archive -> cache/snippet nếu có -> fetch-only/no-JS -> blocker report. Không dùng để bypass access control; attempt fail được ghi như process row confidence thấp. Xem `references/anti-bot-fallback.md`.
- Vietnamese source discovery companion: hướng dẫn opt-in cho research nguồn Việt Nam, gồm alias có dấu/không dấu, ma trận báo chí/official/archive/public-community, và kỷ luật ngày-tháng/danh tính. Xem `references/vietnamese-source-discovery.md`.
- Register & jargon expansion companion: lớp recall opt-in cho khi nguồn chứng cứ dùng register khác với truy vấn (lâm sàng vs. dân dã, pháp lý vs. tiếng lóng, chuẩn kỹ thuật vs. cách nói nghề, học thuật vs. jargon cộng đồng, slang mới nổi). Đi register ladder hai chiều — formal → vernacular để mở recall, vernacular → formal để neo mọi thuật ngữ cộng đồng về một primary source. Harvest từ kết quả search tươi (không lấy từ bộ nhớ model), chỉ giữ term lặp ≥2 nguồn cộng đồng độc lập, và coi vocabulary là lớp discovery — không bao giờ là evidence; mọi claim vẫn qua source-quality rubric và contradiction pass. Audit-grade ghi vào `templates/register-vocab-log.csv`. Xem `references/register-and-jargon-expansion.md`.
- Lập kế hoạch subagent portable: slot, context length, max parallel, task budget, không khóa cứng vào CLI/IDE cụ thể.
- Chống tràn context: task phải fit `execution.context_budget`, findings phải ghi ra file ngay.

## Cài đặt

### Cách A: Nhờ LLM agent cài giúp

Paste đoạn này vào Claude Code, OpenCode, Cursor, Windsurf hoặc agent bạn dùng:

```text
Once published, install D Research v3.11.0 from the GitHub Release runtime artifact into
.agents/skills/d-research. Do not clone the repository. Download both the
runtime .tar.gz and its .sha256 file, verify SHA-256 before extraction, keep
the skill read-only by default, and run npm run self-test:runtime when
Node/Python are available.
```

### Cách B: Cài thủ công

Chọn đúng thư mục discovery của runtime; đường dẫn cuối luôn phải kết thúc bằng
`d-research/SKILL.md`:

| Runtime | Trong project | Dùng cho cá nhân |
|---|---|---|
| Agent Skills portable | `.agents/skills/d-research` | `~/.agents/skills/d-research` |
| Codex | `.agents/skills/d-research` | `$CODEX_HOME/skills/d-research` (mặc định: `~/.codex/skills/d-research`) |
| Claude Code | `.claude/skills/d-research` | `~/.claude/skills/d-research` |
| Grok Build | `.agents/skills/d-research` | `~/.grok/skills/d-research` |
| OpenCode | `.opencode/skills/d-research` (cũng nhận `.agents/skills`) | `~/.config/opencode/skills/d-research` |

Các lệnh dưới đây dùng layout portable trong project. Khi chỉ cài cho một
runtime, thay destination bằng đường dẫn tương ứng trong bảng.

Với Bash:

```bash
version=3.11.0
base="https://github.com/d-init-d/d-research-skill/releases/download/v${version}"
mkdir -p .agents/skills
test ! -e .agents/skills/d-research || { echo 'destination already exists' >&2; exit 1; }
curl --fail --location --remote-name "${base}/d-research-${version}-runtime.tar.gz"
curl --fail --location --remote-name "${base}/d-research-${version}-runtime.tar.gz.sha256"
sha256sum --check "d-research-${version}-runtime.tar.gz.sha256"
tar -xzf "d-research-${version}-runtime.tar.gz" -C .agents/skills
test -f .agents/skills/d-research/SKILL.md
```

Với PowerShell:

```powershell
$Version = '3.11.0'
$Base = "https://github.com/d-init-d/d-research-skill/releases/download/v$Version"
$Archive = "d-research-$Version-runtime.tar.gz"
New-Item -ItemType Directory -Force .agents/skills | Out-Null
if (Test-Path .agents/skills/d-research) { throw 'destination already exists' }
Invoke-WebRequest "$Base/$Archive" -OutFile $Archive
Invoke-WebRequest "$Base/$Archive.sha256" -OutFile "$Archive.sha256"
$Expected = ((Get-Content "$Archive.sha256" -Raw) -split '\s+')[0].ToLowerInvariant()
$Actual = (Get-FileHash $Archive -Algorithm SHA256).Hash.ToLowerInvariant()
if ($Actual -ne $Expected) { throw "SHA-256 mismatch for $Archive" }
tar -xzf $Archive -C .agents/skills
if (-not (Test-Path .agents/skills/d-research/SKILL.md)) { throw 'Skill entry point missing' }
```

Artifact `runtime` là payload cài đặt theo allowlist: không mang CI, release
evidence, hostile eval fixture hay sub-skill testing chỉ dành cho developer.
Package metadata đã project chỉ quảng bá command đóng kín trong artifact. Nếu
cần toàn bộ bề mặt dành
cho contributor/auditor, dùng `d-research-3.11.0-full.tar.gz`. Profile
`full` (alias `source`) vẫn là bản đầy đủ capability; `runtime` chỉ là lựa chọn
cài đặt sạch bổ sung, không thay thế bản source.

Thư mục cuối phải là `d-research` để khớp với `name` trong frontmatter.

Trỏ agent/IDE của bạn tới:

```text
.agents/skills/d-research/SKILL.md
```

Nếu muốn chỉnh config theo project:

```bash
cp .agents/skills/d-research/research.config.example.json research.config.json
```

```powershell
Copy-Item .agents/skills/d-research/research.config.example.json research.config.json
```

Nếu muốn dùng các script helper:

```bash
cd .agents/skills/d-research
npm ci
npx --no-install playwright install chromium
# Tùy chọn: backend semantic và language detection chất lượng production
python -m pip install -e ".[embeddings,language-detection]"
npm run self-test:runtime
```

`npm run self-test:runtime` kiểm tra payload cài đặt sạch. Với artifact
`source`, dùng `npm run self-test:source`; release CI còn chạy adversarial
matrix và Chromium smoke bằng fixture local trên mỗi hệ điều hành.

## Config quan trọng

- `research.intake.enabled`: bật Step 0 phân loại request trước khi mở nguồn.
- `research.intake.multiLabel`: cho phép nhiều nhãn cùng lúc, ví dụ academic review + dataset extraction.
- `research.intake.defaultToConservativeBranch`: khi mơ hồ thì chọn nhánh an toàn/chặt hơn.
- `research.intake.defaultDepth`: độ sâu mặc định, thường là `standard`.
- `research.intake.allowCompletenessFirst`: cho phép agent ưu tiên độ chắc, recall và auditability hơn tốc độ.
- `research.intake.completenessFirstOnRiskOrAudit`: tự nâng lên completeness-first cho due diligence, red flag, audit-grade, high-stakes hoặc task nhiều rủi ro.
- `research.executionGates.enabled`: bật quality gates trước khi tổng hợp các task không tầm thường.
- `research.executionGates.lowRecallGuard`: chạy recall pass khi nguồn còn mỏng.
- `research.executionGates.noSingleBasinStop`: tránh kết luận "đủ rộng" nếu mới có một source basin.
- `research.executionGates.subagentsOptional`: subagent là tùy chọn, không phải dependency bắt buộc.
- `researchPlan.workspace.baseDir`: thư mục cha để tạo workspace nghiên cứu. Mặc định là thư mục hiện tại.
- `researchPlan.workspace.fallbackToCwdOnError`: nếu output dir lỗi, fallback về thư mục hiện tại và báo cho user.
- `researchPlan.context.mainContextLength`: context length của main agent.
- `researchPlan.context.taskBudgetRatio`: tỷ lệ context dùng cho mỗi task.
- `researchPlan.context.writeFindingsImmediately`: bắt agent ghi findings ra file ngay.
- `researchPlan.subagents.slots[]`: danh sách slot subagent. Mặc định có một slot disabled.
- `researchPlan.subagents.slots[].agent`: tên subagent trong runtime/CLI/IDE của bạn.
- `researchPlan.subagents.slots[].contextLength`: context length của slot đó.
- `researchPlan.subagents.slots[].maxParallel`: số luồng song song tối đa cho slot đó.
- `researchPlan.approval.requireHuman`: yêu cầu user duyệt plan trước khi chạy.
- `researchPlan.finalResponse.reportWorkspacePath`: bắt agent báo workspace path trong kết quả cuối.

Lưu ý: skill không quản lý API key, model, provider, login hay cách gọi subagent thật. Những phần đó nên cấu hình trong OpenCode, Claude Code, Cursor, IDE hoặc CLI bạn dùng.

## Workflow long-horizon mẫu

```bash
node scripts/run_python.mjs scripts/research_plan.py init --slug topic
cd research-topic-2026-05-16
node ../scripts/run_python.mjs ../scripts/research_plan.py configure-execution --file research-plan.json
node ../scripts/run_python.mjs ../scripts/research_plan.py render --file research-plan.json
node ../scripts/run_python.mjs ../scripts/research_plan.py gate --file research-plan.json --gate plan_ready
node ../scripts/run_python.mjs ../scripts/research_plan.py approve --file research-plan.json --by "Reviewer"
node ../scripts/run_python.mjs ../scripts/research_plan.py gate --file research-plan.json --gate execute_ready
```

`run_python.mjs` tự chọn launcher Python phù hợp trên Windows, macOS và Linux.

## An toàn

Mặc định read-only. Các thao tác lưu trữ hoặc mutation API do người dùng ủy
quyền rõ ràng vẫn khả dụng qua command chuyên dụng hoặc
`--intent archive|mutation`. Không bypass login, paywall, captcha, rate limit,
robots restriction hoặc access control. Nếu nguồn bị chặn, agent phải dừng và
tạo blocker report thay vì cố truy cập.

## License

D Research là source-available cho mục đích phi thương mại theo giấy
phép **Creative Commons Attribution-NonCommercial 4.0 International**
(`CC-BY-NC-4.0`). Xem `LICENSE`.

Bạn có thể dùng, sao chép, chia sẻ và chỉnh sửa cho mục đích phi
thương mại nếu ghi attribution phù hợp. Không được dùng thương mại nếu
chưa có sự cho phép bằng văn bản từ chủ sở hữu bản quyền.

Commercial use bao gồm nhưng không giới hạn ở: bán lại, phân phối trả
phí, đóng gói thành SaaS, đưa lên marketplace, bán kèm agent bundle,
hoặc nhúng skill này vào sản phẩm/dịch vụ trả phí.

Phiên bản: v3.11.0. Xem
[release notes](docs/release-v3.11.0.md). (Bản ổn định liền trước: v3.10.0).
