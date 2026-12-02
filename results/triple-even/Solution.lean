import Init

theorem OpenProof.twoDividesTriple (n : Nat) : 2 ∣ n * (n + 1) * (n + 2) := by
  have h : 2 ∣ n ∨ 2 ∣ (n + 1) := by omega
  rcases h with h | h
  · exact Nat.dvd_mul_right_of_dvd (Nat.dvd_mul_right_of_dvd h _) _
  · exact Nat.dvd_mul_right_of_dvd (Nat.dvd_mul_left_of_dvd h _) _
