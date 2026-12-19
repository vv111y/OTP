"""Exhaustive toy model of separate archive-key custody; not a recovery utility."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Evidence:
    a: tuple[tuple[int, ...], ...]
    b: tuple[tuple[int, ...], ...]
    trials: int
    exact_reconstructions: int


def enumerate_sharing(bits: int, masks: tuple[int, ...] | range | None = None) -> Evidence:
    """Count observations conditional on each key under an independent mask law.

    Each entry in masks has equal weight, including repetitions. The default
    traverses all masks once. Restricting the width and sample count keeps
    this an exhaustive synthetic experiment, not actual key management.
    """
    if type(bits) is not int or not 1 <= bits <= 8:
        raise ValueError("toy width must be an integer from 1 through 8")
    size = 1 << bits
    masks = range(size) if masks is None else masks
    if not isinstance(masks, (tuple, range)) or not 1 <= len(masks) <= size:
        raise ValueError("supply 1 through 2**bits synthetic mask samples")
    if any(type(mask) is not int or not 0 <= mask < size for mask in masks):
        raise ValueError("mask outside toy domain")

    counts_a = [[0] * size for _ in range(size)]
    counts_b = [[0] * size for _ in range(size)]
    exact = 0
    for key in range(size):
        for mask in masks:
            a, b = mask, key ^ mask
            counts_a[key][a] += 1
            counts_b[key][b] += 1
            exact += (a ^ b == key)
    return Evidence(tuple(map(tuple, counts_a)), tuple(map(tuple, counts_b)),
                    size * len(masks), exact)


def compatible_keys(counts: tuple[tuple[int, ...], ...], observed: int) -> tuple[int, ...]:
    """Candidate support from one surviving share, not an estimate of its key."""
    if type(observed) is not int or not 0 <= observed < len(counts):
        raise ValueError("observed share outside toy domain")
    return tuple(key for key, row in enumerate(counts) if row[observed] > 0)


def main() -> None:
    bits = 4
    uniform = enumerate_sharing(bits)
    biased = enumerate_sharing(bits, range(1 << (bits - 1)))
    for label, evidence in (("uniform independent mask", uniform),
                            ("biased mask: highest bit always zero", biased)):
        print(label)
        print(f"  exact reconstruction: {evidence.exact_reconstructions}/{evidence.trials}")
        for loss, counts in (("B lost, A survives", evidence.a),
                             ("A lost, B survives", evidence.b)):
            row0 = counts[0]
            distinct = len(set(counts))
            supports = {len(compatible_keys(counts, value))
                        for value in range(len(counts))}
            possible_sizes = sorted(supports - {0})
            print(f"  {loss}:")
            print(f"    key-0 conditional counts: {row0}")
            print(f"    distinct conditional distributions: {distinct}")
            print(f"    compatible key counts for possible observations: {possible_sizes}")
    print("Biased mask, B survives and equals 8:", compatible_keys(biased.b, 8))
    print("Synthetic archive-key model only; no share integrity or physical custody tested.")


if __name__ == "__main__":
    main()
