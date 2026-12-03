# Release 43: GenAI and Agentic "Ask the Atlas", Under a Hard Monthly Budget

**Release Date**: December 3, 2026  
**Target Environments**: Azure App Service Linux B1 Web App (`https://indias-journey-m5ag64.azurewebsites.net/`). The GitHub Pages mirror links to the web app for AI features.

---

## 1. Summary

The AI in release 42 was embedding search plus fixed statistical text; it used no generative model. This release replaces it with a GenAI agent. A signed-in user asks a question in plain language, and the agent searches the catalogue, reads the series, computes statistics and answers with cited sources. Spend is limited by a hard monthly cap that the server checks before every model call.

---

## 2. What's New

### A. "Ask the Atlas" agent
- `POST /api/ai/ask/` runs a bounded loop (4 model calls at most) against Azure OpenAI `gpt-4.1-mini`.
- The model reaches data only through four read-only tools: `search_indicators`, `get_series`, `series_stats` and `correlate`. Figures in an answer come from these tools, not from the model.
- Each answer includes the cited indicators with their publishers and the list of tools that were called.
- `GET /api/ai/status/` reports whether the feature is enabled and how many questions the user has left today.

### B. Where it appears
- **Ask the Atlas** page (`/ai`) with example questions and the remaining daily quota.
- **Explain with AI** on each indicator page and **Analyse with AI** on the Compare page. Both run only when clicked.
- The static mirror shows a link to the web app instead.

### C. Budget guards (all enforced on the server)
- Hard monthly cap, default Rs 500 (`AI_MONTHLY_BUDGET_INR`), rechecked before every step. Setting it to `0` turns the feature off.
- 15 questions per signed-in user per rolling day; sign-in is required.
- Repeated questions are served from cache at no cost.
- Questions are limited to 400 characters; output to 600 tokens per step; at most 3 tool calls per step.
- Spend is recorded per request in the new `AiUsage` table, visible in the Django admin.
- The feature is off until an Azure OpenAI endpoint and key are configured.

### D. Terraform
- The Azure OpenAI deployment changes from `text-embedding-3-small` to `gpt-4.1-mini` with a throughput cap (`azure_openai_capacity_k_tpm`, default 10 thousand tokens per minute).
- New variables: `ai_monthly_budget_inr`, `ai_user_daily_limit`. `terraform plan` fails if the AI cap would leave less than Rs 4,000 of the Rs 12,500 ceiling for hosting.
- Applying this change recreates the OpenAI deployment.
- The first choice, `gpt-4o-mini`, is deprecated and Azure refused to deploy it. `gpt-4.1-mini` has no regional Standard quota on this subscription, so it is deployed with the `GlobalStandard` SKU (Azure may process prompts in any region). Token prices in settings are updated to match: Rs 36 in and Rs 144 out per 1M tokens, so Rs 500 covers about 540 worst-case questions.

### E. Removed
- `/api/ai/search/`, `/api/ai/recommend/`, `/api/ai/insights/` and `/api/ai/compare-insights/`.
- The embeddings index, `build_catalog_embeddings` and `data/catalog_embeddings.json` (5.7 MB), and the Azure Storage sync entry for it.
- The in-browser copies of that logic in the static client, the previous AI page, and the automatic AI calls on page load.
- Gemini and OpenAI-direct fallbacks. Only Azure OpenAI is supported.

### F. Documentation
- `docs/AI-ROADMAP.md` is rewritten as the GenAI and agentic plan: design, guardrails, budget maths, configuration and phases. Phase 1 is implemented; later phases are planned.

---

## 3. Upgrade Notes

1. Run `manage.py migrate` to create the `AiUsage` table (migration `0004_aiusage`). The container does this on start.
2. To enable the feature, set `AZURE_OPENAI_ENDPOINT` and `AZURE_OPENAI_API_KEY` (or `enable_azure_openai = true` in Terraform). Rename any `AZURE_OPENAI_EMBEDDING_DEPLOYMENT` setting to `AZURE_OPENAI_CHAT_DEPLOYMENT`.
3. The Azure OpenAI key is stored in Terraform state. Keep state out of source control and rotate the key if it was ever exposed.

---

## 4. Verification and Known Limits

- Django: 161 tests passed, including new tests for the tools, the agent loop and every budget guard.
- Frontend: 159 Vitest tests passed; production build and `terraform validate` succeed.
- The agent was tested with a faked model. It has not been exercised against a live Azure OpenAI deployment, so the request format and real token usage are unverified.
- Cost figures in the roadmap are estimates from list prices. Check real spend in the admin and adjust `AI_INPUT_INR_PER_1M` and `AI_OUTPUT_INR_PER_1M` if needed.
- The monthly cap is checked before each call, so concurrent requests can overshoot it slightly.
- Answers are AI-generated and can be incomplete or wrong; the interface directs users to the cited sources.

Previous: [Under-Budget AI, Google/Microsoft OAuth, Data Pipelines & Azure Cloud Architecture](./42-under-budget-ai-auth-pipelines-and-azure-cloud.md)
