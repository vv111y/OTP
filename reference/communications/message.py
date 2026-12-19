"""C4.2: bounded inner message codec and local synthetic post-commit handoff."""
from dataclasses import dataclass
import re

from experiments.authentication.receiver import Inbound
from experiments.authentication.restart import Fault
from experiments.communications.codec import MAX_PAYLOAD, U64_LIMIT
from reference.communications.exchange import (AUTH_SLOT_BYTES, Endpoint, OpaqueWire,
                                               SendFault, SyntheticPair)

PREFIX = b'OTP-MSG/1\n'
MAX_FIELDS = 64
_HEADER = re.compile(rb'([1-9][0-9]{0,4}) ([!?]) ([1-9][0-9]{0,3})')
_TIMESTAMP = re.compile(r'(?:0|[1-9][0-9]{0,19})')
_REFERENCE = re.compile(r'[0-9a-f]{32}/[01]/[0-9a-f]{16}')
_PROFILES = ('text/1', 'message/1')


class ProfileError(ValueError):
    pass


@dataclass(frozen=True)
class Field:
    id: int
    flag: str
    value: str


def _utf8(value: str) -> bytes:
    if type(value) is not str or not 1 <= len(value) <= MAX_PAYLOAD:
        raise ProfileError('invalid value size or type')
    try:
        data = value.encode('utf-8', errors='strict')
    except UnicodeEncodeError as exc:
        raise ProfileError('invalid UTF-8') from exc
    if len(data) > MAX_PAYLOAD:
        raise ProfileError('invalid value byte size')
    return data


def _timestamp(value: str) -> int:
    if not _TIMESTAMP.fullmatch(value) or int(value) >= U64_LIMIT:
        raise ProfileError('invalid timestamp')
    return int(value)


def _validate_fields(fields: tuple[Field, ...]):
    if type(fields) is not tuple or not 1 <= len(fields) <= MAX_FIELDS:
        raise ProfileError('invalid field count')
    previous, ids = 0, set()
    for field in fields:
        if (type(field) is not Field or type(field.id) is not int or
                not previous < field.id <= 65535 or type(field.flag) is not str or
                field.flag not in ('!', '?')):
            raise ProfileError('invalid field header or order')
        previous = field.id
        ids.add(field.id)
        if field.id <= 7 and field.flag != '!':
            raise ProfileError('invalid known field criticality')
        if field.id > 7 and field.flag == '!':
            raise ProfileError('unsupported required field')
        if field.id in (2, 3, 4, 6):
            _timestamp(field.value)
        elif field.id == 5 and field.value not in ('device', 'recipient', 'substantive'):
            raise ProfileError('invalid response request')
        elif field.id == 7 and not _REFERENCE.fullmatch(field.value):
            raise ProfileError('invalid reference')
    if 1 not in ids or (6 in ids and 5 not in ids):
        raise ProfileError('missing content or request')


def encode_message(fields: tuple[Field, ...]) -> bytes:
    """Encode a complete sorted field collection; both peers only know IDs 1..7."""
    if type(fields) is not tuple or not 1 <= len(fields) <= MAX_FIELDS:
        raise ProfileError('invalid field count')
    result = bytearray(PREFIX)
    for field in fields:
        if (type(field) is not Field or type(field.id) is not int or
                not 1 <= field.id <= 65535 or type(field.flag) is not str or
                field.flag not in ('!', '?')):
            raise ProfileError('invalid field header')
        value = _utf8(field.value)
        header = f'{field.id} {field.flag} {len(value)}\n'.encode('ascii')
        if len(result) + len(header) + len(value) + 1 > MAX_PAYLOAD:
            raise ProfileError('message exceeds v1 payload limit')
        result.extend(header + value + b'\n')
    _validate_fields(fields)
    return bytes(result)


def decode_message(payload: bytes) -> tuple[Field, ...]:
    """Return a validated complete field collection; preserve ignorable bytes for round-trip."""
    if (type(payload) is not bytes or not 1 <= len(payload) <= MAX_PAYLOAD or
            not payload.startswith(PREFIX)):
        raise ProfileError('invalid message version or size')
    pos, fields = len(PREFIX), []
    while pos < len(payload):
        if len(fields) >= MAX_FIELDS:
            raise ProfileError('too many fields')
        lf = payload.find(b'\n', pos, pos + 13)
        header = None if lf < 0 else _HEADER.fullmatch(payload[pos:lf])
        if header is None:
            raise ProfileError('invalid field header')
        field_id, size = int(header[1]), int(header[3])
        end = lf + 1 + size
        if field_id > 65535 or size > MAX_PAYLOAD or end >= len(payload) or payload[end] != 10:
            raise ProfileError('invalid field bounds or delimiter')
        try:
            value = payload[lf + 1:end].decode('utf-8', errors='strict')
        except UnicodeDecodeError as exc:
            raise ProfileError('invalid UTF-8') from exc
        fields.append(Field(field_id, header[2].decode('ascii'), value))
        pos = end + 1
    result = tuple(fields)
    _validate_fields(result)
    return result


def _usable_interval(interval):
    # A non-None interval is a caller's attestation of usable local clock
    # evidence for this decision instant, not an estimate from sender fields.
    if (type(interval) is tuple and len(interval) == 2 and
            all(type(n) is int for n in interval) and 0 <= interval[0] <= interval[1] < U64_LIMIT):
        return interval
    return None


def _deadline(deadline, interval, absent):
    if deadline is None:
        return absent
    if interval is None:
        return 'time-unknown'
    lo, hi = interval
    if hi <= deadline:
        return 'within-validity'
    if lo > deadline:
        return 'expired'
    return 'time-unknown'


@dataclass(frozen=True)
class Metadata:
    creation: int | None
    sent: int | None
    expiry: int | None
    request: str | None
    response_deadline: int | None
    reference: str | None
    validity: str
    response_validity: str | None
    inconsistent_time: bool


@dataclass(frozen=True)
class Presentation:
    peer: str
    content: str
    metadata: Metadata | None = None


@dataclass(frozen=True)
class MessageDecision:
    reason: str
    remaining: int
    presentation: Presentation | None = None
    action_eligible: bool = False


def _interpret(peer, fields, interval):
    # Only understood fields are exposed to the local application. An
    # unknown optional field, although fully validated, implies no semantics.
    values = {f.id: f.value for f in fields if f.id <= 7}
    creation, sent, expiry, response_deadline = (
        int(values[i]) if i in values else None for i in (2, 3, 4, 6))
    request, reference = values.get(5), values.get(7)
    usable = _usable_interval(interval)
    inconsistent = ((creation is not None and sent is not None and creation > sent) or
                    (usable is not None and any(t is not None and t > usable[1]
                                               for t in (creation, sent))))
    validity = _deadline(expiry, usable, 'no-declared-expiry')
    response_validity = None if request is None else _deadline(response_deadline, usable, 'no-declared-deadline')
    metadata = Metadata(creation, sent, expiry, request, response_deadline, reference,
                        validity, response_validity, inconsistent)
    return Presentation(peer, values[1], metadata)


@dataclass(frozen=True, init=False)
class ProfiledEndpoint:
    """Provisioned local adapter; use provision() to construct bindings."""
    _core: Endpoint
    _inbound: Inbound
    _profile: str

    def __init__(self):
        raise TypeError('use provision() for profile bindings')

    @classmethod
    def _from_core(cls, core: Endpoint, profile: str):
        instance = object.__new__(cls)
        object.__setattr__(instance, '_core', core)
        object.__setattr__(instance, '_inbound', core._receiver.store.inbound)
        object.__setattr__(instance, '_profile', profile)
        return instance

    @property
    def profile(self):
        return self._profile

    @property
    def usage(self):
        return self._core.usage

    @property
    def receive_state(self):
        return self._core.receive_state

    def send(self, message: str | tuple[Field, ...], *, fault: SendFault | None = None) -> bytes:
        if self.profile == 'text/1' and type(message) is str:
            return self._core.send(message, fault=fault)
        if self.profile == 'message/1':
            # Validate and size before entering the serial allocation path.
            return self._core.send(encode_message(message).decode('utf-8'), fault=fault)
        raise ProfileError('message does not match provisioned profile')

    def retry(self) -> bytes:
        return self._core.retry()

    def restart_sender(self):
        self._core.restart_sender()

    def receive(self, record: bytes, *, trusted_interval=None, permit_action=False,
                fault: Fault | None = None) -> MessageDecision:
        """Return local interpretation only; permit_action attests specific local permission.

        No UI, automatic response, action or deferred authorization is performed.
        """
        decision = self._core.receive(record, fault=fault)
        return _after_core(decision, self._core._receiver.store, self._inbound, self.profile,
                           trusted_interval, permit_action, decode_message)


def _after_core(decision, store, bound_inbound, profile, trusted_interval, permit_action, decoder):
    if decision.reason != 'accepted':
        return MessageDecision(decision.reason, decision.remaining)
    # The trusted binding was captured from this same one-context core at
    # provisioning, never selected from the unverified packet or plaintext.
    if store.inbound != bound_inbound or profile not in _PROFILES:
        return MessageDecision('profile refused', decision.remaining)
    peer, text = decision.display
    if profile == 'text/1':
        return MessageDecision('accepted', decision.remaining, Presentation(peer, text))
    try:
        fields = decoder(text.encode('utf-8'))
    except ProfileError:
        return MessageDecision('profile refused', decision.remaining)
    presentation = _interpret(peer, fields, trusted_interval)
    metadata = presentation.metadata
    eligible = (permit_action is True and metadata.validity == 'within-validity' and
                not metadata.inconsistent_time and store.trusted and not store.expired)
    return MessageDecision('accepted', decision.remaining, presentation, eligible)


@dataclass(frozen=True)
class Context:
    context_id: bytes
    profile: str
    data_bytes: tuple[int, int]
    slots: tuple[int, int]
    attempts: tuple[int, int]


@dataclass(frozen=True)
class ProfiledContext:
    context_id: bytes
    profile: str
    a: ProfiledEndpoint
    b: ProfiledEndpoint
    wire: OpaqueWire


def provision(contexts: tuple[Context, ...], material: bytes) -> tuple[ProfiledContext, ...]:
    """One offline synthetic provisioning event, mutually agreed bindings and fresh pools.

    IDs are unique within this event. Global uniqueness across independent
    provisionings and persisted binding history are trusted assumptions, not
    enforced by this disposable experiment.
    """
    result = []
    for context, chunk in _context_material(contexts, material):
        core = SyntheticPair(context.context_id, chunk, data_bytes=context.data_bytes,
                             slots=context.slots, attempts=context.attempts)
        a = ProfiledEndpoint._from_core(core.a, context.profile)
        b = ProfiledEndpoint._from_core(core.b, context.profile)
        result.append(ProfiledContext(context.context_id, context.profile, a, b, core.wire))
    return tuple(result)


def _context_material(contexts, material):
    if type(contexts) is not tuple or not contexts or type(material) is not bytes:
        raise ValueError('expected contexts and immutable dummy material')
    offset, seen, result = 0, set(), []
    for context in contexts:
        if (type(context) is not Context or type(context.context_id) is not bytes or
                len(context.context_id) != 16 or context.context_id in seen or
                type(context.profile) is not str or context.profile not in _PROFILES):
            raise ProfileError('invalid or duplicate profile binding')
        for counts in (context.data_bytes, context.slots, context.attempts):
            if (type(counts) is not tuple or len(counts) != 2 or
                    any(type(n) is not int or not 0 <= n <= U64_LIMIT for n in counts)):
                raise ValueError('invalid directional capacities')
        size = sum(context.data_bytes) + AUTH_SLOT_BYTES * sum(context.slots)
        end = offset + size
        if end > len(material):
            raise ValueError('insufficient material')
        result.append((context, material[offset:end]))
        seen.add(context.context_id)
        offset = end
    if offset != len(material):
        raise ValueError('unused material outside declared pools')
    return tuple(result)


def example():
    old_id, new_id = bytes(16), bytes(range(16))
    specs = tuple(Context(cid, profile, (256, 32), (6, 1), (7, 1))
                  for cid, profile in ((old_id, 'text/1'), (new_id, 'message/1')))
    size = sum(sum(c.data_bytes) + sum(c.slots) * AUTH_SLOT_BYTES for c in specs)
    old, new = provision(specs, bytes(i % 251 for i in range(size)))
    fields = (Field(1, '!', 'Hi ✓'), Field(4, '!', '90'), Field(5, '!', 'device'))
    delayed = old.a.send(encode_message(fields).decode('utf-8'))
    for label, interval in (('on deadline', (90, 90)), ('late', (91, 91)), ('uncertain', (90, 91))):
        record = new.a.send(fields)
        result = new.b.receive(record, trusted_interval=interval, permit_action=True)
        print(label, result.presentation.metadata.validity, 'eligible', result.action_eligible,
              'record bytes', len(record), 'remaining attempts', result.remaining)
    print('delayed old binding', repr(old.b.receive(delayed).presentation.content))
    # Negative control: a newer or nonconforming sender may release an
    # authentic core frame with syntax this recipient cannot interpret.
    bad_payload = encode_message(fields) + b'8 ! 1\nx\n'
    bad = new.a._core.send(bad_payload.decode('utf-8'))
    refused = new.b.receive(bad, trusted_interval=(90, 90), permit_action=True)
    print('unknown required:', refused.reason, 'spent', new.b.receive_state.spent,
          'remaining', refused.remaining, 'replay', new.b.receive(bad).reason)
    print('fresh send usage', new.a.usage, 'auth bytes', new.a.usage.auth_bytes,
          'response frames', len(new.wire.records) - new.a.usage.slots)


if __name__ == '__main__':
    print('C4.2 synthetic exchange and caller-attested time; no cryptographic authentication or actual action.')
    example()
