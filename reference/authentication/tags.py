"""A1.2 reference calculation for disposable synthetic tests only."""
from collections.abc import Mapping
from dataclasses import dataclass, field
from hmac import compare_digest
from types import MappingProxyType

from experiments.communications.codec import HEADER, MAX_PAYLOAD, TAG_SIZE, U64_LIMIT, decode

HASH_BYTES = HEADER.size + MAX_PAYLOAD
INPUT_BITS = 8 * HASH_BYTES
TAG_BITS = 8 * TAG_SIZE
MATRIX_KEY_BITS = INPUT_BITS + TAG_BITS - 1
MATRIX_KEY_BYTES = (MATRIX_KEY_BITS + 7) // 8
AUTH_SLOT_BYTES = MATRIX_KEY_BYTES + TAG_SIZE
_REVERSE_BYTE = bytes(int(f'{b:08b}'[::-1], 2) for b in range(256))
_WINDOW_MASK = (1 << INPUT_BITS) - 1


@dataclass(frozen=True)
class SlotMaterial:
    """One pre-provisioned authentication slot, not payload pad material."""
    matrix_key: bytes = field(repr=False)
    mask: bytes = field(repr=False)

    def __post_init__(self):
        if type(self.matrix_key) is not bytes or len(self.matrix_key) != MATRIX_KEY_BYTES:
            raise ValueError('wrong packed Toeplitz key size or type')
        if type(self.mask) is not bytes or len(self.mask) != TAG_SIZE:
            raise ValueError('wrong mask size or type')

    @classmethod
    def from_packed(cls, packed: bytes):
        if type(packed) is not bytes or len(packed) != AUTH_SLOT_BYTES:
            raise ValueError('wrong packed authentication slot size or type')
        return cls(packed[:MATRIX_KEY_BYTES], packed[MATRIX_KEY_BYTES:])


def _masked_tag(tag_input: bytes, material: SlotMaterial) -> bytes:
    # Caller already validated the exact original header and ciphertext.
    padded = tag_input.ljust(HASH_BYTES, b'\0')
    reversed_x = int.from_bytes(padded.translate(_REVERSE_BYTE)[::-1], 'big')
    # Ignore the one unused low bit of the packed K.
    key = int.from_bytes(material.matrix_key, 'big') >> 1
    accumulator = 0
    # Row i is the reverse of the contiguous key window K[i:i+n].
    # Reverse X instead; parity of AND gives the same component of T X.
    for i in range(TAG_BITS):
        window = (key >> (TAG_BITS - 1 - i)) & _WINDOW_MASK
        accumulator = (accumulator << 1) | ((window & reversed_x).bit_count() & 1)
    return (accumulator ^ int.from_bytes(material.mask, 'big')).to_bytes(TAG_SIZE, 'big')


@dataclass(frozen=True)
class TagDomain:
    """Trusted local (context, direction, authentication-purpose) slot lookup.

    This calculation does not allocate or retire slots, debit attempts,
    establish independent secret material, or persist receiver state.
    """
    context_id: bytes
    direction: int
    slots: Mapping[int, SlotMaterial] = field(repr=False)

    def __post_init__(self):
        if type(self.context_id) is not bytes or len(self.context_id) != 16:
            raise ValueError('expected a 16-byte context')
        if type(self.direction) is not int or self.direction not in (0, 1):
            raise ValueError('invalid direction')
        if not isinstance(self.slots, Mapping):
            raise ValueError('expected pre-provisioned slot map')
        slots = dict(self.slots)
        for sequence, material in slots.items():
            if type(sequence) is not int or not 0 <= sequence < U64_LIMIT:
                raise ValueError('invalid provisioned slot index')
            if type(material) is not SlotMaterial:
                raise ValueError('expected authentication slot material')
        object.__setattr__(self, 'slots', MappingProxyType(slots))

    def generate(self, tag_input: bytes) -> bytes:
        """Calculate a tag for an eligible slot; caller must enforce unique send."""
        if type(tag_input) is not bytes or not HEADER.size < len(tag_input) <= HASH_BYTES:
            raise ValueError('invalid authenticated input size or type')
        # Reuse v1's structural checks; the appended placeholder is not hashed.
        frame = decode(tag_input + bytes(TAG_SIZE)).frame
        if (frame.context_id, frame.direction) != (self.context_id, self.direction):
            raise ValueError('wrong authentication domain')
        if frame.sequence not in self.slots:
            raise ValueError('unprovisioned authentication slot')
        return _masked_tag(tag_input, self.slots[frame.sequence])

    def verify(self, tag_input: bytes, tag: bytes) -> bool:
        """Receiver callback: reject malformed or unprovisioned inputs before calculation."""
        if type(tag) is not bytes or len(tag) != TAG_SIZE:
            return False
        try:
            expected = self.generate(tag_input)
        except ValueError:
            return False
        return compare_digest(expected, tag)
