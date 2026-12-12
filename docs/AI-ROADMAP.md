# AI roadmap: GenAI and agentic analytics

Plan for adding generative AI to India's Journey without leaving the monthly budget. Phase 1 is implemented; later phases are planned and not started.

## Goal

Let a signed-in user ask a question about India's public data in plain language and get a short, sourced answer. Every number in the answer must come from the catalogue, never from the model's memory.

## What changed

The previous AI was embedding search plus fixed statistical text. It used no generative model. It has been removed:

- the `/api/ai/search/`, `/api/ai/recommend/`, `/api/ai/insights/` and `/api/ai/compare-insights/` endpoints
- the embeddings index, the `build_catalog_embeddings` command and `data/catalog_embeddings.json`
- the in-browser copies of that logic in the static client, and the old AI studio page
- automatic AI calls on every indicator and compare page view

## Design: a bounded agent

```mermaid
flowchart LR
  U[Signed-in user] --> UI[React: Ask the Atlas, Explain, Analyse]
  UI -->|POST /api/ai/ask/| G{Spend guards}
  G -->|refused| E[429 or 503 with a reason]
  G -->|allowed| A[Agent loop, at most 4 steps]
  A <-->|chat + tool calls| M[Azure OpenAI gpt-4.1-mini]
  A -->|search_indicators, get_series, series_stats, correlate| D[(Catalogue database)]
  A --> R[Answer + cited indicators + tool trace]
  G -.->|records tokens and cost| L[(AiUsage table)]
```

The model never reads the database directly. It can only call six read-only tools implemented in `webapp/indicators/ai/tools.py`:

| Tool | Purpose |
| --- | --- |
| `search_indicators` | Find indicator keys by keywords |
| `browse_group` | List live indicators in an atlas group or subgroup (elections, courts, public finance and so on) |
| `get_series` | Fetch data points, unit, source and notes for one indicator |
| `series_stats` | First, latest, peak, trough, change and compound growth, computed in code |
| `correlate` | Pearson correlation of two indicators, on levels and on period changes |
| `compare_latest` | Latest value, period, unit and source of two to five indicators side by side |

After the answer is written, `webapp/indicators/ai/grounding.py` checks every figure in it against the tool results (no extra model call, no cost). Figures that no tool returned come back as `unverified_figures` and the page lists them under the answer.

The loop runs at most `AI_MAX_STEPS` model calls (default 4). The last call is made with no tools, which forces a final answer.

## Guardrails

- **Grounding.** The system prompt requires answers from tool results only, with units, periods and `[indicator_key]` citations. The page links only indicators the agent actually fetched, and lists their publishers.
- **Transparency.** Each answer includes the list of tools that were called.
- **Prompt injection.** Tool output and the question are treated as data. Tools are read-only, capped in output size, and take no free-form queries.
- **Scope.** The prompt tells the model to decline questions that are not about India's public data.
- **Neutrality.** Answers are descriptive. The tools flag that correlation is not causation.

These reduce risk but do not remove it. Answers can still be wrong or incomplete, and the interface says so.

## Budget

The monthly ceiling stays at Rs 12,500 (`monthly_budget_inr`, enforced by the Azure consumption budget alert). Estimated monthly cost by component:

| Component | Estimate |
| --- | --- |
| App Service B1 | about Rs 1,100 |
| Optional PostgreSQL B1ms | about Rs 800 |
| Optional Redis C0 | about Rs 1,200 |
| Optional storage | about Rs 60 |
| **Ask the Atlas (hard cap)** | **Rs 500 by default** |

With everything enabled that is about Rs 3,700 against the Rs 12,500 ceiling. `terraform plan` fails if `ai_monthly_budget_inr` is set above `monthly_budget_inr - 4000`.

Cost per question is estimated from `gpt-4.1-mini` list prices ($0.40 in, $1.60 out per 1M tokens, taken as Rs 36 and Rs 144 per 1M). A typical three-step question is about Rs 0.35 and the worst case at four steps is about Rs 0.93, so Rs 500 covers roughly 540 worst-case or 1,400 typical questions per month. `gpt-4o-mini` was the first choice, but Azure now rejects new deployments of it as deprecated. It is deployed with the `GlobalStandard` SKU because the subscription has no regional Standard quota for it, which means Azure may process prompts in any region (questions and indicator data only, no personal data). These are estimates, not measurements. Check real spend under **AI usage** in the Django admin and adjust `AI_INPUT_INR_PER_1M` and `AI_OUTPUT_INR_PER_1M` if prices or the exchange rate change.

Spend is limited in layers, all enforced on the server before a model call:

1. **Monthly cap.** `AI_MONTHLY_BUDGET_INR` is summed from the `AiUsage` table. The cap is rechecked before every step inside a request. Setting it to `0` is a kill switch.
2. **Per-user limit.** `AI_USER_DAILY_LIMIT` questions per rolling 24 hours (default 15).
3. **Sign-in required.** Anonymous visitors cannot spend anything.
4. **On demand only.** Nothing calls the model on page load.
5. **Caching.** A repeated question is answered from cache for `AI_CACHE_SECONDS` (default one day) at no cost and without using the user's quota.
6. **Small requests.** Questions are limited to 400 characters, answers to `AI_MAX_OUTPUT_TOKENS` (default 600) per step, and at most 3 tool calls per step.
7. **Throughput cap.** The Azure deployment is limited to `azure_openai_capacity_k_tpm` thousand tokens per minute (default 10).
8. **Off by default.** Without an endpoint and key the feature is disabled and costs nothing.

Limitation: the cap is checked before each call, so concurrent requests can overshoot it slightly. The overshoot is bounded by the cost of a few in-flight requests. The Azure budget alert is the second line of defence.

## Configuration

| Setting | Default | Purpose |
| --- | --- | --- |
| `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY` | empty | Enables the feature |
| `AZURE_OPENAI_CHAT_DEPLOYMENT` | `gpt-4.1-mini` | Deployment name |
| `AI_MONTHLY_BUDGET_INR` | 500 | Hard monthly cap |
| `AI_USER_DAILY_LIMIT` | 15 | Questions per user per day |
| `AI_MAX_STEPS` | 4 | Model calls per question |
| `AI_MAX_OUTPUT_TOKENS` | 600 | Output tokens per call |
| `AI_QUESTION_MAX_CHARS` | 400 | Question length |
| `AI_CACHE_SECONDS` | 86400 | Answer cache lifetime |

Terraform sets these from `enable_azure_openai`, `ai_monthly_budget_inr`, `ai_user_daily_limit` and `azure_openai_capacity_k_tpm`. The chat model replaces the earlier embedding deployment, so applying the change recreates the deployment.

## Where it appears

- **Ask the Atlas** (`/ai`): free-form questions with example prompts and the remaining daily quota.
- **Indicator page:** an *Explain with AI* button for that indicator.
- **Compare page:** an *Analyse with AI* button for the selected indicators.
- **Static mirror:** the static pages call the web app's AI endpoints cross-origin with the user's Microsoft ID token as a bearer token, which the server verifies (see [AUTHENTICATION.md](AUTHENTICATION.md)). The same sign-in, daily limit and monthly budget apply.

## Phases

| Phase | Scope | Status |
| --- | --- | --- |
| 1 | Agent with four catalogue tools, spend guards, usage tracking, the three entry points | Implemented |
| 2 | Discovery and comparison tools: `browse_group` (any group, so elections, courts and state fiscal tables are reachable without exact keywords) and `compare_latest`. The 86 new World Bank series from the second indicator wave are searchable through the same tools | Implemented |
| 3 | Grounding: every figure in an answer is checked against tool results and unverified figures are shown. A fixed question set run in CI against a fake model | Check implemented; question set planned |
| 4 | Thumbs up and down feedback (`POST /api/ai/feedback/`, reviewable in the admin), related-indicator follow-ups. Streaming answers remain planned | Feedback implemented; streaming planned |
| 5 | Indian-language questions, using the model's multilingual ability first and evaluating a speech service only if needed | Planned |
| 6 | Agentic patterns: a plan-then-verify step (one tool-free rewrite, only when `unverified_figures` is non-empty and budget remains; kept only if it leaves fewer unverified figures), model-free sector briefs (`GET /api/ai/brief/?group=`), and tools over structured election, court and fiscal snapshots | Verify pass and briefs implemented; snapshot tools planned |

## How the work is split

- **Agent runtime (this repository, no extra services).** New capabilities are new read-only functions in `tools.py`, a spec entry in `TOOL_SPECS`, a branch in `run_tool` and a fake-model test. The budget guards in `budget.py` apply unchanged.
- **Coding-agent workflow (development time).** A coding agent adds indicators by appending verified rows to a layer in `scripts/` (for example `WAVE_TWO_INDICATORS` in `official_indicator_layer.py`), probing each source code first, regenerating through `python scripts/update_all_data.py --only generate-public-charts export-catalog`, then running the webapp and frontend tests. It never invents values: a series that the source API does not return is not added.
- **Evaluation.** Any new tool or prompt change must keep `test_ai_agent.py` green and should add one case with a fake model that shows the figure check catching a wrong number.

Each later phase adds tools or checks, not new infrastructure, so the cost model above should hold. Re-estimate the cost per question after phase 2, because more tools mean a longer prompt.

## Operating notes

- Turn off immediately: set `AI_MONTHLY_BUDGET_INR=0`, or remove the endpoint or key.
- Rotate the Azure OpenAI key if it was ever printed or committed. Terraform state contains it, so keep state out of source control (it is gitignored here).
- The prompts and tools live in `webapp/indicators/ai/`. Tests are in `webapp/indicators/tests/test_ai_agent.py` and use a fake model, so they cost nothing to run.
