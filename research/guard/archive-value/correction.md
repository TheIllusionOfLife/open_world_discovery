# Candidate audit before selection

The equivalence test committed in 477a844 failed before any nested comparison ran. I incorrectly treated expression 7, c/(w+f+s), as a rescaling of 3, c/(w+p+f+s). Only the latter includes superplasticizer. Their ratio ranges from 1.00988 to 1.03711. A check of normalized feature columns on the inputs identified only two proportional pairs, 1/9 and 6/12.

Keep the exact 12 archived candidates from 2a09888, including 3 and omitting 7. Keep every threshold, fold, control and decision unchanged. This makes the primary comparison specific to the listed subset. Before measuring, add two diagnostics on the primary split using the same selector in original archive order. Swap 7 in for 3 at the same budget, then include both (13 features plus the fallback, a larger budget). Neither diagnostic can upgrade the result. Report sensitivity and avoid claims about the whole archive from the primary result alone.
