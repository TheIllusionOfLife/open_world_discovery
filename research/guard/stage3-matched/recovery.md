# Infrastructure recovery for #362

The owner requested a retry during a gap in concurrent sessions after the two HTTP 500 / Metal OOM events at e5b88ce. Preserve both events and the original analysis in Git. No model output was returned. The original run is closed. This amendment supersedes the no-retry clause only for transport or server failures that return no inference. Start a separate log (lab_stage3_recovery), same study, identical prompts, model digest, 4096/8192 settings, 900 s, scoring and ordering. Keep each server error in the log and repeat the exact pending request after resources free up. Never resample a completed request, timeout, blank model output, invalid action, truncation or wrong answer. No pooling across runs.

Require nine fully correct boards out of ten. Stop on two failed boards as before. No pilot until all gates pass. This remains supporting evidence with no separate credit. Gemma reviews the Muse run.
