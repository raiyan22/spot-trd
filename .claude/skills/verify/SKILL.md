---
name: verify
description: Prove spot-trd still works end to end after any change to code, config, tests or workflows, before saying the work is done. Runs the test suite and drives the real CLI in a throwaway copy, so the live journal is never touched.
---

# Verify spot-trd

1. Run the check (about 30 seconds):
   - User's Windows PC: `uv run python .claude/skills/verify/verify.py`
   - Cloud session (the full install pulls in torch, so use a light one outside the project):
     ```
     uv venv -q --python 3.11 /tmp/spot-venv
     uv pip install -q --python /tmp/spot-venv ccxt pandas pyarrow pyyaml yfinance numpy matplotlib requests scikit-learn pytest
     /tmp/spot-venv/bin/python .claude/skills/verify/verify.py
     ```
2. Then try to break what you just changed. Do it in a copy of the project without `.git` and with `cloud_sync: false`:
   odd inputs, an empty journal, an open trade, a skipped plan, missing data. The script covers only the basics.
3. If something fails, fix the cause and run it again. Never edit a test, a freeze record or `config/rules.yaml` to get a
   pass. If the freeze test fails, stop and tell the user which file changed.
4. Report what ran, what passed and what could not be checked. Cloud sessions usually can't reach Binance or Yahoo, so say
   that the live card was not checked there.

**Never run `spot` commands in the real project as a test.** The journal holds real money records, and with
`cloud_sync: true` even `spot status` can commit and push to GitHub.
