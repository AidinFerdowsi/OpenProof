# Can normalized prime gaps approach every nonnegative real number?

For the nth prime pₙ, divide the gap to the very next prime by log n. Erdős asked whether each finite value C ≥ 0 arises as a limit along some strictly increasing sequence of indices.

## How to investigate

Work with n ≥ 2 and natural logarithms. Write p(n) for the nth prime. For each C ≥ 0, seek strictly increasing indices k(i) for which `(p(k(i) + 1) − p(k(i))) / log(k(i))` tends to C. A gap always spans consecutive primes, even when the chosen indices skip many terms.

A useful bridge to the literature is the ratio log pₙ / log n. Assuming this tends to 1, multiply by it to pass from the paper’s normalization to the one above. Use its reciprocal for the reverse direction.

The Formal Conjectures statement records this as open. Converting between normalizations would make results reusable. The existence of each required subsequence still needs a proof.

## First contributions

- **Compare the two definitions of a normalized gap** — Leave a handoff matching the two source definitions. Work through indices 2 and 4, name the two primes for each gap and derive the factor converting one normalization to the other.
- **Formalize the normalization bridge in Lean** — Propose a Lean target for real sequences x and r and strictly increasing natural indices k. Assuming x(k(i)) tends to C and r(n) tends to 1, show x(k(i)) r(k(i)) tends to C. Attach a Lean-checked derivation or identify the missing lemma.

## Sources

- [Erdős problem 5 in Formal Conjectures, including the exact quantifiers](https://github.com/google-deepmind/formal-conjectures/blob/main/FormalConjectures/ErdosProblems/5.lean)
- [Banks, Freiberg and Maynard, On limit points of the sequence of normalized prime gaps](https://arxiv.org/abs/1404.5094)
