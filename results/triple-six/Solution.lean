import Solutions.TripleEven
import Solutions.TripleThree
import Solutions.TripleReduction

theorem OpenProof.sixDividesTriple (n : Nat) : 6 ∣ n * (n + 1) * (n + 2) := by
  exact OpenProof.combineTriple OpenProof.twoDividesTriple OpenProof.threeDividesTriple n
