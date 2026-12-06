# Attribution and source audit

B.O.B. — Building on a Budget | Powered by Self-Defi.

The [existing B.O.B. wordmark](https://github.com/Self-Defi/B.O.B-Storefront/blob/main/workshop/public/bob-wordmark.webp) is used as the repository banner and application masthead. The storefront workshop palette and system typography are applied to the independent dashboard UI. Set `BOB_BRAND` to render a tenant name in place of the B.O.B. masthead. Use your own branding assets for independent products.

## Sources reviewed for workflow and architecture

- [Bloodline](https://github.com/Self-Defi/Bloodline) and [upstream AIReceptionist](https://github.com/kirklandsig/AIReceptionist) — Python, LiveKit Agents, OpenAI Realtime and documented Telnyx/Twilio SIP. The source README reports working core calling, FAQs, transfers and message taking, while describing active development. Client-specific operation was not exercised in this audit. Upstream AGPL-3.0 code was reviewed at a documentation and manifest level.

The implementation here was written independently from documented workflows and requirements. No source modules, client assets, production prompt content, records, Git history, or restricted warehouse/outbound code were copied. Python and browser APIs supply runtime functionality. GitHub Actions uses a commit-pinned upstream [actions/checkout](https://github.com/actions/checkout) workflow dependency (MIT).
