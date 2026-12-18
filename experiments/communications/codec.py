from dataclasses import dataclass
from struct import Struct
from typing import NamedTuple

HEADER = Struct('>BBB16sQQH')
VERSION, TEXT = 1, 1
TAG_SIZE = 16
OVERHEAD = HEADER.size + TAG_SIZE
MAX_PAYLOAD = 4096
U64_LIMIT = 1 << 64


@dataclass(frozen=True)
class Frame:
    direction: int
    context_id: bytes
    sequence: int
    offset: int
    ciphertext: bytes
    tag: bytes

    def __post_init__(self):
        if type(self.direction) is not int or self.direction not in (0, 1):
            raise ValueError('invalid direction')
        if type(self.context_id) is not bytes or len(self.context_id) != 16:
            raise ValueError('expected a 16-byte context')
        if type(self.sequence) is not int or not 0 <= self.sequence < U64_LIMIT:
            raise ValueError('invalid sequence')
        if type(self.ciphertext) is not bytes or not 1 <= len(self.ciphertext) <= MAX_PAYLOAD:
            raise ValueError('invalid ciphertext length or type')
        if type(self.offset) is not int or not 0 <= self.offset <= U64_LIMIT - len(self.ciphertext):
            raise ValueError('invalid data interval')
        if type(self.tag) is not bytes or len(self.tag) != TAG_SIZE:
            raise ValueError('invalid tag width or type')


class Decoded(NamedTuple):
    frame: Frame
    tag_input: bytes


def encode(frame: Frame) -> bytes:
    header = HEADER.pack(VERSION, TEXT, frame.direction, frame.context_id,
                         frame.sequence, frame.offset, len(frame.ciphertext))
    return header + frame.ciphertext + frame.tag


def decode(record: bytes) -> Decoded:
    if type(record) is not bytes or not OVERHEAD < len(record) <= OVERHEAD + MAX_PAYLOAD:
        raise ValueError('invalid record size or type')
    version, kind, direction, context, sequence, offset, length = HEADER.unpack_from(record)
    if (version, kind) != (VERSION, TEXT):
        raise ValueError('unsupported version or type')
    if len(record) != OVERHEAD + length:
        raise ValueError('record size disagrees with ciphertext length')
    frame = Frame(direction, context, sequence, offset, record[HEADER.size:-TAG_SIZE], record[-TAG_SIZE:])
    return Decoded(frame, record[:-TAG_SIZE])
