"""E1.3 synthetic Toeplitz reference. No entropy source, release decision or pad generation."""

MAX_BLOCK_BITS = 100_000


def extract(block: str, seed: str, *, m: int) -> str:
    """Leftmost character is bit zero for input, seed and output. See research/entropy/budget.md."""
    if type(block) is not str or not 1 <= len(block) <= MAX_BLOCK_BITS:
        raise ValueError('expected a bounded nonempty bit string')
    n = len(block)
    if type(m) is not int or not 0 <= m <= n:
        raise ValueError('invalid output size')
    if type(seed) is not str or len(seed) != (n + m - 1 if m else 0):
        raise ValueError('wrong seed length')
    if set(block + seed) - {'0', '1'}:
        raise ValueError('expected ASCII bits')
    if not m:
        return ''
    x, s = int(block, 2), int(seed[::-1], 2)
    return ''.join(str(((s >> i) & x).bit_count() % 2) for i in range(m))


if __name__ == '__main__':
    print('Public synthetic vectors only, no entropy credit')
    for seed in ('011010011', '000000000'):
        print('n=6 m=4 seed bits=9', seed, 'output', extract('101011', seed, m=4))
