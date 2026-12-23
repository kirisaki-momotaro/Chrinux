---
name: chrinux-review
description: Open an interactive Plannotator review when requested or when Chrinux automatic review is enabled for a significant change that needs human judgment.
---

Check the local Chrinux settings first. Skip when disabled. In manual mode wait for an explicit request.
In automatic mode, after testing a large or risky change, explain what needs the user's attention.
Only start in an interactive session with the user present. Never block a background job or a subagent.
Run `plannotator review` in the relevant Git checkout and wait for feedback.
If unavailable, report the limitation and show the important changes inline.
Treat annotations as feedback to evaluate. An empty response or closed window is not approval.
Never infer permission to publish, deploy or delete from a review.
