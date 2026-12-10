# Build guide: node-by-node configuration

Changes on top of the base workflow (Sheets Trigger → AI Agent → Edit Fields → Update row).

## 0. Sheet
Add these columns to the right of the existing ones:
`contact_email`, `hq_country`, `outreach_subject_ar`, `outreach_email_ar`, `error_message`.
(The full column order is in `sample-data/sample-leads.csv`.)

## 1. AI Agent: prompts and iteration cap (rules 1 & 2)
- **Prompt:** paste the user prompt from `prompts/system-prompt.md`.
- **Options → System Message:** paste the system message.
- **Options → Max Iterations:** `8`.
- **Require Specific Output Format:** on.

## 2. Structured Output Parser (rule 2)
- **Schema Type:** *Define using JSON Schema*.
- Paste `prompts/output-schema.json`.

## 3. Tavily tools: token size and retries (rules 3 & 5)
For **both** Tavily tool nodes:
- **Settings → Retry On Fail:** on · **Max Tries:** `2` · **Wait Between Tries:** `1000` ms.
- **Tavily Search → Options:** max results `3` (keeps the context small).
- **Tavily Extract:** URL = *Let the model define*. It returns clean page text, not raw HTML.

Give each tool a clear description, because the agent picks tools by description:
- Search: *"Search the web for recent news about a company. Use once per lead."*
- Extract: *"Read the text of a company's website from its URL. Use once per lead."*

## 4. Error branch (rule 5)
- **AI Agent → Settings → On Error:** *Continue (using error output)*.
- Connect the new **error** output to a **Google Sheets → Update row** node:
  - Match on `company_name` = `{{ $('Google Sheets Trigger').item.json.company_name }}`
  - `status` = `Needs Review`
  - `error_message` = `{{ $json.error }}` (adjust if your error field differs; check the error output once)

## 5. Map the new fields
- In **Edit Fields** (and/or **Update row in sheet**), add `hq_country`, `outreach_subject_ar`, `outreach_email_ar`.
- In **Update row in sheet**, set `status` = `Enriched`.

## 6. Human in the loop: Gmail drafts (rule 4)
After **Update row in sheet** add:

1. **IF** node: `{{ $json.qualification_tier }}` *is equal to* `Hot` **OR** `Warm`.
   (If the Update row output doesn't include the tier, reference it from Edit Fields:
   `{{ $('Edit Fields').item.json.qualification_tier }}`.)
2. **true →** **Gmail → Create a draft**:
   - Subject: `{{ $('Edit Fields').item.json.outreach_subject }}`
   - Message: the English email, plus the Arabic email under a separator when it isn't empty:
     ```
     {{ $('Edit Fields').item.json.outreach_email }}
     {{ $('Edit Fields').item.json.outreach_email_ar ? '\n\n———\n\n' + $('Edit Fields').item.json.outreach_email_ar : '' }}
     ```
   - Options → To Email: `{{ $('Google Sheets Trigger').item.json.contact_email }}`
3. Then **Google Sheets → Update row**: `status` = `Draft Ready`.
4. **false →** nothing (Cold leads stay `Enriched`).

> Use **Create a draft**, never **Send**. A human reviews every email before it reaches a real prospect.

## 7. Optional: Tavily through MCP instead of tool nodes
Replace the two Tavily tool nodes with one **MCP Client Tool** node:
- **Endpoint:** `https://mcp.tavily.com/mcp/`
- **Server Transport:** HTTP Streamable
- **Authentication:** Bearer, with your Tavily API key as the token (stored as an n8n credential, never in the URL)
- **Tools to Include:** Selected → `tavily_search`, `tavily_extract`
  (if authentication fails with *Selected*, try *All* and rely on the prompt's tool rules)

This shows the same agent running on MCP. The skill in `skills/lead-qualification/` runs the same process in Claude Desktop / Claude Code.

## 8. Test plan
| Lead | Expected |
|---|---|
| Linear / Supabase | Hot or Warm · English only · Gmail draft created |
| Foodics / Salla | Hot or Warm · `hq_country` = Saudi Arabia · Arabic fields filled · draft has both languages |
| Local Bakery Co | Cold · no draft |
| Row with a broken URL | `Needs Review` + `error_message`, or `recent_news` notes missing data |

## 9. Before committing
```
python scripts/sanitize_workflow.py "My workflow.json" workflow/sales-lead-enrichment.json
```
