# Does a pendulum’s period change with damping at matched amplitudes?

A paper baffle slows a pendulum’s swing. Does it also change the time needed to complete a cycle when the cycle starts at a comparable angle? Compare air alone with a small and a large baffle.

## How to investigate

Start with the nine cleaned recordings for the 0.236 m pendulum, three per condition. Use every pair of consecutive positive peaks to define a full period. Record the angle at the first peak in radians and the elapsed time in seconds. The existing air-only pilot provides a cross-check.

Define amplitude bins before comparing periods. Keep bins represented in all three conditions and report how many runs and cycles contribute to each. Summarize periods within runs first, then compare those summaries across runs. Record any lack of common support.

The samples are 0.01 s apart. Several cycles from one run share the same apparatus and starting conditions. The baffles can affect mass distribution as well as drag, so interpret a difference as an association with baffle setting.

## First contributions

- **Find the common amplitude range** — For the first 0.236 m run under each setting, list the minimum and maximum positive starting angles of complete cycles. Link the three files, report the intersection in radians and flag an empty overlap.
- **Design a matched-amplitude comparison** — Propose a protocol PR that fixes bin edges, minimum counts, within-run medians and a timing sensitivity analysis. Test it on a small constructed example with unequal numbers of cycles per run and an empty bin.

## Sources

- [Xu and colleagues, damped pendulum measurements and experiment notes](https://github.com/EnzeXu/Damped_Pendulum_Dataset/tree/cbf82673641ecd65e902ad5c38a048387649a2a0)
- [Published angle and angular velocity recordings at the pinned revision](https://github.com/EnzeXu/Damped_Pendulum_Dataset/tree/cbf82673641ecd65e902ad5c38a048387649a2a0/cleaned_data)
