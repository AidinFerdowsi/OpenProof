import Init

theorem OpenProof.combineTriple (two : ∀ n : Nat, 2 ∣ n * (n + 1) * (n + 2))
    (three : ∀ n : Nat, 3 ∣ n * (n + 1) * (n + 2))
    (n : Nat) : 6 ∣ n * (n + 1) * (n + 2) := by
  exact (show Nat.Coprime 2 3 by decide).mul_dvd_of_dvd_of_dvd (two n) (three n)
