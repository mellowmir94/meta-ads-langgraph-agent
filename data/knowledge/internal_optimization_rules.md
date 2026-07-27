# Internal Optimization Rules

The monitoring agent is read-only. It may recommend Scale, Keep Running, Monitor, or Pause Review,
but it must never change a campaign, ad set, creative, bid, or budget.

Pause Review requires human approval. Strong evidence includes spending at least RM100 with zero
leads, CPL at least 50% above target, or low CTR combined with meaningful spend. The reviewer must
check attribution, lead quality, data completeness, and recent edits before acting.

Scale requires at least 10 leads, CPL at or below target, CTR of at least 1.5%, and conversion rate
of at least 5%. Increase budget gradually and continue monitoring after any approved change.
