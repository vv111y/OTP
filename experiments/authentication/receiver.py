from collections.abc import Callable
from dataclasses import dataclass, replace

from experiments.communications.codec import Frame, TAG_SIZE, U64_LIMIT, decode, encode


@dataclass(frozen=True)
class Inbound:
    context_id: bytes
    direction: int
    peer: str
    slots: int
    data_bytes: int
    records: int
    attempts: int

    def __post_init__(self):
        if type(self.context_id) is not bytes or len(self.context_id) != 16:
            raise ValueError('expected a 16-byte context')
        if type(self.direction) is not int or self.direction not in (0, 1):
            raise ValueError('invalid inbound direction')
        if type(self.peer) is not str or not self.peer:
            raise ValueError('expected a local peer label')
        if any(type(n) is not int or n < 0 for n in (self.slots, self.data_bytes, self.records, self.attempts)):
            raise ValueError('expected nonnegative integer capacities')
        if max(self.slots, self.data_bytes) > U64_LIMIT:
            raise ValueError('pool exceeds v1 address space')


@dataclass(frozen=True)
class Decision:
    reason: str
    remaining: int
    display: tuple[str, str] | None = None


class Receiver:
    def __init__(self, inbound: Inbound, verify: Callable[[bytes, bytes], bool],
                 plaintext: Callable[[Frame], bytes]):
        self.inbound = inbound
        self.verify = verify
        self.plaintext = plaintext
        self.remaining = inbound.attempts
        self.spent: dict[int, tuple[int, int]] = {}
        self.expired = False
        self.halted = False

    def _unavailable(self):
        if self.expired:
            return 'expired'
        if self.halted:
            return 'halted'

    def _refusal(self, frame: Frame, end: int):
        if reason := self._unavailable():
            return reason
        if frame.sequence in self.spent:
            return 'replay'
        if any(frame.offset < right and left < end for left, right in self.spent.values()):
            return 'overlap'
        if len(self.spent) >= self.inbound.records:
            return 'records full'

    def receive(self, record: bytes) -> Decision:
        try:
            frame, tag_input = decode(record)
        except ValueError:
            return Decision('malformed', self.remaining)
        inbound = self.inbound
        if frame.context_id != inbound.context_id or frame.direction != inbound.direction:
            return Decision('wrong domain', self.remaining)
        end = frame.offset + len(frame.ciphertext)
        if frame.sequence >= inbound.slots or end > inbound.data_bytes:
            return Decision('outside pool', self.remaining)
        if reason := self._refusal(frame, end):
            return Decision(reason, self.remaining)
        if self.remaining == 0:
            return Decision('exhausted', self.remaining)

        self.remaining -= 1
        try:
            verified = self.verify(tag_input, frame.tag)
        except InterruptedError:
            return Decision('interrupted', self.remaining)
        if verified is not True:
            return Decision('invalid tag', self.remaining)
        if reason := self._refusal(frame, end):
            return Decision(reason, self.remaining)

        self.spent[frame.sequence] = (frame.offset, end)
        data = self.plaintext(frame)
        if type(data) is not bytes or len(data) != len(frame.ciphertext):
            return Decision('invalid plaintext', self.remaining)
        try:
            text = data.decode('utf-8', errors='strict')
        except UnicodeDecodeError:
            return Decision('invalid UTF-8', self.remaining)
        if reason := self._unavailable():
            return Decision(reason, self.remaining)
        return Decision('accepted', self.remaining, (inbound.peer, text))


if __name__ == '__main__':
    print('Synthetic verdicts and plaintext. Serialized calls assume reliable in-memory state.')
    print('Only the display column reaches the recipient. All other fields are local diagnostics.')
    original = Frame(0, bytes(range(16)), 7, 32, bytes.fromhex('a1b2c3'), bytes(range(240, 256)))
    earlier = replace(original, sequence=5, offset=26)
    delayed = replace(original, sequence=6, offset=29)
    invalid_text = replace(original, sequence=8, offset=35)
    bad_tag = replace(original, tag=original.tag[:-1] + b'\xfe')
    emitted = {encode(f) for f in (earlier, delayed, original, invalid_text)}
    verdicts = {(raw[:-TAG_SIZE], raw[-TAG_SIZE:]) for raw in emitted}
    texts = {5: b'one', 6: b'two', 7: b'v1!', 8: b'\xffxx'}

    def run(title, attempts, events, expired=False):
        inbound = Inbound(original.context_id, 0, 'A', slots=9, data_bytes=38, records=5, attempts=attempts)
        receiver = Receiver(inbound, lambda data, tag: (data, tag) in verdicts, lambda f: texts[f.sequence])
        receiver.expired = expired
        print(f'\n{title} ({attempts} attempts)')
        print(f'{"arrival":20} {"seq":>3}  {"decision":15} {"left":>4}  display')
        for label, frame in events:
            result = receiver.receive(encode(frame))
            print(f'{label:20} {frame.sequence:3}  {result.reason:15} {result.remaining:4}  {result.display}')

    run('A1.1', 2, [('opposite direction', replace(original, direction=1)), ('changed tag', bad_tag),
                    ('original', original), ('duplicate', original),
                    ('overlap', replace(original, sequence=8, offset=34)), ('fresh at zero', delayed)])
    run('Local expiry', 2, [('original', original)], expired=True)
    run('Out of order', 4, [('first', earlier), ('gap', original), ('fill gap', delayed),
                            ('invalid text', invalid_text), ('retry invalid text', invalid_text)])
    run('Repeated failures', 2, [('wrong tag', bad_tag), ('same wrong tag', bad_tag), ('original', original)])
