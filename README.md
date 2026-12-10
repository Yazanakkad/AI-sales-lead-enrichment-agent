# AI Sales Lead Enrichment Agent (n8n)

An AI agent built in **n8n** that watches a Google Sheet of inbound sales leads, researches each company on the live web, scores it against an Ideal Customer Profile (ICP), and writes back a summary, recent news, talking points and a personalised outreach email. For Saudi and GCC companies it writes the email in **Arabic as well as English**. Strong leads get a **Gmail draft for a human to approve**, so nothing is ever sent automatically.

```mermaid
flowchart LR
    A[Google Sheets Trigger<br/>new row] --> B[AI Agent<br/>max 8 iterations]
    M[OpenAI Chat Model] -.model.-> B
    Mem[Simple Memory] -.memory.-> B
    T1[Tavily Search<br/>retry x2] -.tool.-> B
    T2[Tavily Extract<br/>retry x2] -.tool.-> B
    P[Structured Output Parser<br/>strict JSON schema] -.parser.-> B
    B -->|success| C[Edit Fields]
    C --> D[Update row<br/>status = Enriched]
    D --> E{Tier Hot or Warm?}
    E -->|yes| F[Gmail: create draft<br/>human approves]
    F --> G[Update row<br/>status = Draft Ready]
    B -->|error output| H[Update row<br/>status = Needs Review<br/>+ error_message]
```

## Features

| | Feature | How |
|---|---|---|
| 🔎 | **Live web research** | Tavily `Extract` reads the company website; Tavily `Search` finds recent news |
| 🎯 | **ICP scoring** | 0–100 fit score + Hot / Warm / Cold tier from a written rubric |
| 🇸🇦 | **Arabic + English outreach** | The agent detects the company's HQ country; Saudi/GCC leads get an Arabic version of the email |
| ✋ | **Human in the loop** | Hot/Warm leads become **Gmail drafts**, never auto-sent |
| 🛡️ | **Error handling** | Failed runs are marked `Needs Review` with the error message instead of silently stopping |
| 🔌 | **Portable via MCP + Skill** | The same qualification logic runs in Claude Desktop / Claude Code through the Tavily MCP server and a `SKILL.md` ([see below](#run-it-outside-n8n-mcp--agent-skill)) |

## Production reliability rules

| # | Rule | Where it's applied |
|---|---|---|
| 1 | **Cap max iterations** | AI Agent → Options → *Max Iterations = 8*, plus a prompt rule of at most 1 Extract + 1 Search per lead |
| 2 | **Enforce JSON schema** | Structured Output Parser with [`prompts/output-schema.json`](prompts/output-schema.json), so every field maps to a sheet column |
| 3 | **Control token size** | Tavily returns clean text/markdown instead of raw HTML; search is limited to 3 results |
| 4 | **Human in the loop** | Outreach goes to Gmail **drafts**; a person reviews and sends |
| 5 | **Tool retries** | *Retry On Fail* (2 tries, short wait) on both Tavily tools; agent errors go to an error branch |

## Sheet schema

| Column | Filled by | Description |
|---|---|---|
| `company_name` | you | Company name, used as the match key for updates |
| `website` | you | Company URL the agent reads |
| `contact_name` | you | Lead contact |
| `contact_role` | you | Contact's job title |
| `contact_email` | you | Used as the recipient of the Gmail draft (optional) |
| `notes` | you | How the lead came in (demo request, event, download…) |
| `status` | you → agent | `New` → `Enriched` → `Draft Ready`, or `Needs Review` |
| `icp_fit_score` | agent | 0–100 |
| `qualification_tier` | agent | `Hot` / `Warm` / `Cold` |
| `hq_country` | agent | Country of the company's headquarters |
| `company_summary` | agent | What the company does |
| `recent_news` | agent | Recent news found on the web |
| `talking_points` | agent | Angles for the sales conversation |
| `outreach_subject` / `outreach_email` | agent | English outreach |
| `outreach_subject_ar` / `outreach_email_ar` | agent | Arabic outreach (Saudi/GCC leads only, otherwise empty) |
| `error_message` | agent | Filled only when a run fails |

A ready-to-import test sheet is in [`sample-data/sample-leads.csv`](sample-data/sample-leads.csv). It mixes US SaaS companies, Saudi companies (to test Arabic output) and a non-fit lead (to test the Cold path).

## Tech stack

**n8n** (AI Agent, Google Sheets, Gmail, IF, error outputs) · **OpenAI** chat model · **Tavily** (Search, Extract, remote MCP) · **Google Sheets API** · **Gmail API** · **JSON Schema** · **MCP** · **Agent Skills (SKILL.md)**

## Setup

1. **Import the workflow.** In n8n: *Workflows → Import from file →* `workflow/sales-lead-enrichment.json`.
2. **Create the sheet.** Import `sample-data/sample-leads.csv` into Google Sheets.
   > ⚠️ It must be a **native Google Sheet**. An uploaded `.xlsx` won't appear in n8n's document picker, because the Google Sheets API doesn't support Office files. Use *File → Save as Google Sheets* first.
3. **Add credentials:** Google Sheets (OAuth2), Gmail (OAuth2), OpenAI, Tavily.
4. **Point the Google Sheets nodes** at your sheet.
5. **Test with one lead.** Pin the trigger output and use a *Limit* node (1 item), so a test uses one lead's worth of API credits.
6. **Activate.** The trigger polls the sheet every minute.

Full node-by-node configuration: [`docs/BUILD-GUIDE.md`](docs/BUILD-GUIDE.md).

## Run it outside n8n (MCP + Agent Skill)

The qualification logic also lives in [`skills/lead-qualification/SKILL.md`](skills/lead-qualification/SKILL.md), so any MCP-capable agent can run the same process:

```bash
# Claude Code: add Tavily's remote MCP server (search + extract tools)
claude mcp add --transport http tavily https://mcp.tavily.com/mcp/
# then add the skill folder to your skills and ask:
#   "Qualify this lead: Foodics, foodics.com, Head of Partnerships"
```

Inside n8n, the two Tavily tool nodes can be swapped for a single **MCP Client Tool** node pointing at the same server. See the build guide.

## Lessons learned

- **Native Sheets only.** An uploaded `.xlsx` is invisible to the Sheets API. Convert it first.
- **Check provider quotas before debugging your workflow.** My first search provider returned `429 Quota exceeded` because the account had no active plan. I switched to Tavily, which has a native n8n node and a free tier.
- **Cap tool calls in the prompt and in the agent settings.** Without both, one lead can burn many credits.
- **Never auto-send AI-written emails.** Drafts keep a human accountable for what goes to a real prospect.
- **Localisation is a feature.** In the Saudi market an Arabic version of the outreach is a real differentiator, so the agent decides per lead from the company's HQ country.

## Repo structure

```
.
├── README.md
├── workflow/
│   └── sales-lead-enrichment.json     # exported n8n workflow (sanitised)
├── prompts/
│   ├── system-prompt.md               # agent system message + user prompt
│   └── output-schema.json             # JSON schema for the Structured Output Parser
├── skills/
│   └── lead-qualification/SKILL.md    # portable agent skill (ICP rubric + process)
├── sample-data/
│   └── sample-leads.csv               # test leads (US, KSA, non-fit)
├── docs/
│   ├── BUILD-GUIDE.md                 # node-by-node configuration
│   └── screenshots/
└── scripts/
    └── sanitize_workflow.py           # strips pinned data, IDs & keys before committing
```
