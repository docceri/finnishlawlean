import FinnishLaw
open FinnishLaw

-- Four-act regression report. The nationwide ledger is results/references.csv.gz.

#eval (acts.length, refs.length)
#eval [Status.resolved, .missing, .ambiguous, .outsideSample].map fun status =>
  (status, (withStatus status).length)
#eval withStatus .missing
#eval withStatus .ambiguous
