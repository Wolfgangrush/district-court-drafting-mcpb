# Privacy Policy

This connector follows the canonical wolfgang_rush privacy policy.

**Full text:** <https://wolfgangrush.github.io/privacy/>

## Summary

- **Data collected:** none
- **Server operated by Publisher:** none
- **Telemetry / analytics:** none
- **Third-party sharing:** none
- **Data retention:** none

The MCP server runs locally on the user's machine. The Publisher (wolfgang_rush) operates no remote server and never receives any user data. However, **case documents you load into a chat are sent to the AI model you use (Claude or Gemini), and the model sees real names, numbers, and figures** in any unmasked text.

## Claude memory · chat history · uploaded files

This connector does **not** read, query, or extract data from Claude memory, chat history, or conversation summaries. It operates **only** on files the user explicitly loads or places in the case-folder argument passed to its tools (`read_case_folder(path)` and equivalents).

## Drafting placeholders (not a privacy control)

This connector does **not** run a local pseudonymisation firewall or perform local re-substitution. Any `[Placeholder]` labels in `case-facts.md` are a **drafting aid only, not a privacy control**: the AI model sees all unmasked text in documents you load.

If client confidentiality requires it, **remove or mask client identifiers before loading documents** into the conversation. As an optional manual step, you may use the separate [`pseudonymisation-gateway`](https://github.com/Wolfgangrush/pseudonymisation-gateway) repository by hand beforehand.

## Contact

wolfgangrush@gmail.com
