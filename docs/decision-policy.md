# Decision Policy

Default thresholds are defined in `DecisionThresholds` and can be changed without editing the graph.

## Scale

All conditions must pass:

- leads at least 10
- CPL available and at or below the target CPL
- CTR at least 1.5%
- click-to-lead conversion rate at least 5%

Scaling is a recommendation only and requires human approval.

## Pause Review

Any critical condition can route here:

- spend at least RM100 with zero recorded leads
- CPL at least 150% of target CPL

The human must verify attribution, CRM records, lead quality, and recent campaign edits before acting.

## Monitor

Warning conditions include:

- CTR below 0.8%
- CPL unavailable or above target
- frequency above 4
- conversion rate below 5%

These signals trigger investigation and another observation window, not an automatic pause.

## Keep Running

Used when no critical, scale, or warning condition is present. The campaign continues collecting
data and lead quality should be reviewed in the next cycle.

## Rule Precedence

Rules run in this order:

1. zero-lead critical waste
2. critically high CPL
3. scale candidate
4. monitor warnings
5. keep running

This order prevents a high-volume-looking campaign with critical economics from being recommended
for scaling.
