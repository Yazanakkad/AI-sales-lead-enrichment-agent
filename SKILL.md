---
name: lead-qualification
description: Research and qualify a B2B sales lead. Use when asked to qualify, score, enrich or write outreach for a lead or company. Uses web search and page extraction tools (e.g. Tavily MCP) to produce an ICP score, tier, summary, news, talking points and outreach in English, plus Arabic for Saudi/GCC companies.
---

# Lead qualification

## Inputs
A company name and website are required. Contact name, contact role and notes on how the lead came in are optional but improve the score and the email.

## Process
1. **Read the website once.** Use the extract tool (`tavily_extract`) on the company website to learn what they sell, who they sell to, and signs of scale.
2. **Search once for news.** Use the search tool (`tavily_search`) with `"<company> news"`, max 3 results. Note funding, launches, hiring or expansion from the last 12 months.
3. **Stop researching.** Never use more than 2 tool calls per lead. If a tool fails, continue with what you have and say what's missing.
4. **Score** with the rubric below.
5. **Write outreach** following the language rules.
6. **Return** the output format exactly.

## ICP rubric (0-100)
| Criterion | Points |
|---|---|
| B2B software / SaaS / tech-enabled company | up to 30 |
| Established (customers, funding, team size) | up to 20 |
| Contact is a decision maker (VP, Head, Director, C-level, Founder) | up to 20 |
| Clear buying signal in notes (demo, trial, event) | up to 20 |
| Recent momentum in news | up to 10 |

Tiers: **Hot** 75-100 · **Warm** 50-74 · **Cold** 0-49. Small local businesses with no software focus are Cold.

## Language rules
- Always write the English subject and email.
- If the HQ is in Saudi Arabia or another GCC country, also write an Arabic subject and email in professional Modern Standard Arabic, written natively rather than translated word for word.
- Otherwise leave the Arabic fields empty.

## Email rules
Under 120 words. Reference one specific, verified fact about the company and the lead's notes. One call to action. No placeholders. Never invent facts.

## Output format
Return one JSON object:

```json
{
  "icp_fit_score": 0,
  "qualification_tier": "Hot | Warm | Cold",
  "hq_country": "",
  "company_summary": "",
  "recent_news": "",
  "talking_points": "point 1 | point 2 | point 3",
  "outreach_subject": "",
  "outreach_email": "",
  "outreach_subject_ar": "",
  "outreach_email_ar": ""
}
```

Outreach is always a **draft for a human to review**. Never send email directly.
