# V0.10.3 bug hunt / security review

Baseline: main V0.10.2, commit 7c400d85431b20c862e76f093fbf1251ff6db7a9; GitHub run 46720492894 reported 77 passing tests and successful packaged EXE server smoke.

Confirmed gaps addressed in this patch:
- Session tokens previously had no expiry or cap. Use a 24-hour absolute expiry and maximum eight live sessions, retaining acquisition on expiry; validated login input on every attempt and compare Unicode usernames as bytes.
- Bound concurrent local HTTP connections to 16 and apply 10-second socket timeout; enforce JSON object, content type, complete body, finite JSON values and existing Origin/Host controls. Cookie path limited to /api; existing HttpOnly and SameSite=Strict retained.
- Neutralize spreadsheet formulas in recorder text, including whitespace-prefixed formulas. Historical diagnostic replay accepts both old and escaped header names. Guard sibling manifest/telegram paths against resolved escape, and bound replay context.
- Restrict live DataSocket URLs to dstp://host/tag; reject invalid simulator gear/channel/running types.
- Use the user's supplied Dynaspede emblem as application icon (cropped and reduced to orange/white). CI generates Windows multi-resolution ICO and verifies PE icon resources.
- Remove unrelated external design-script execution from release CI; prevent persisted checkout credentials; pin Actions by commit where verified; add pip-audit gate and publish its JSON report.

Residual risks: this remains a local single-account application, not multi-user RBAC. Same OS user or local administrator can alter local data and bypass desktop controls; local HTTP is not a trusted isolation boundary and must not be exposed on a network. First-run local enrollment, per-role server authorization, account recovery, session audit, cross-instance isolation, full installer/signing, malicious local file fuzzing, native WebView2 visual checks, hardware DataSocket tests, and prolonged load tests remain open. Audit is scoped, not a penetration test or certification. Dependency audit is not a guarantee of no vulnerabilities. Existing v0.5 Tkinter installer was not merged into the newer WebView2 application.
