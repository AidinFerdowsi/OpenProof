import Init

theorem OpenProof.threeDividesTriple (n : Nat) : 3 ∣ n * (n + 1) * (n + 2) := by
  have h : 3 ∣ n ∨ 3 ∣ (n + 1) ∨ 3 ∣ (n + 2) := by omega
  rcases h with h | h | h
  · exact Nat.dvd_mul_right_of_dvd (Nat.dvd_mul_right_of_dvd h _) _
  · exact Nat.dvd_mul_right_of_dvd (Nat.dvd_mul_left_of_dvd h _) _
  · exact Nat.dvd_mul_left_of_dvd h _
