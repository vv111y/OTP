"""C4.8 fixed message/1 request policy over disposable C4.6 endpoints."""
from dataclasses import dataclass

from experiments.communications.codec import U64_LIMIT, decode
from reference.communications.message import Field, MessageDecision, _deadline, _usable_interval

_REPLY = 'OTP-REPLY/1 '


def _time(deadline, interval):
    return _deadline(deadline, _usable_interval(interval), 'no-declared-deadline')


def _reference(record):
    frame = decode(record).frame
    return f'{frame.context_id.hex()}/{frame.direction}/{frame.sequence:016x}'


@dataclass(frozen=True)
class Delivery:
    decision: MessageDecision
    event: str
    reference: str | None = None


@dataclass(frozen=True)
class Outcome:
    kind: str
    status: str
    body: str | None = None


class Requests:
    """One serialized local owner, fixed context and role. No automatic responses."""

    def __init__(self, pair, direction, *, limit):
        if (pair.profile != 'message/1' or type(direction) is not int or direction not in (0, 1)
                or type(limit) is not int or not 0 < limit <= U64_LIMIT):
            raise ValueError('expected a structured pair, direction and positive capacity')
        self._peer = (pair.a, pair.b)[direction]
        self._limit = limit
        self._sent, self._received = {}, {}
        self._closed, self._matches = set(), {}

    def ask(self, content, kind, *, deadline=None, expiry=None):
        if len(self._sent) >= self._limit:
            raise ValueError('request capacity reached')
        if type(content) is not str or content.startswith(_REPLY):
            raise ValueError('invalid or reserved request content')
        for t in (deadline, expiry):
            if t is not None and (type(t) is not int or not 0 <= t < U64_LIMIT):
                raise ValueError('invalid time')
        fields = [Field(1, '!', content)]
        if expiry is not None:
            fields.append(Field(4, '!', str(expiry)))
        fields.append(Field(5, '!', kind))
        if deadline is not None:
            fields.append(Field(6, '!', str(deadline)))
        record = self._peer.send(tuple(fields))
        ref = _reference(record)
        self._sent[ref] = kind, deadline
        return ref, record

    def receive(self, record, *, trusted_interval=None):
        decision = self._peer.receive(record, trusted_interval=trusted_interval)
        if decision.reason != 'accepted':
            return Delivery(decision, 'refused')
        message = decision.presentation
        meta = message.metadata
        if meta.request is not None:
            if meta.reference is not None or message.content.startswith(_REPLY):
                return Delivery(decision, 'recursive or ambiguous')
            if len(self._received) >= self._limit:
                return Delivery(decision, 'capacity reached')
            ref = _reference(record)
            self._received[ref] = meta
            return Delivery(decision, 'requested', ref)

        ref = meta.reference
        if ref not in self._sent:
            return Delivery(decision, 'unmatched')
        kind, deadline = self._sent[ref]
        label, separator, body = message.content.partition('\n')
        if (label != _REPLY + kind or not separator or bool(body) != (kind == 'substantive')
                or any(t is not None for t in (meta.creation, meta.sent, meta.expiry))):
            return Delivery(decision, 'unmatched')
        if ref in self._matches:
            return Delivery(decision, 'already matched', ref)
        timing = _time(deadline, trusted_interval)
        status = {'within-validity': 'on time', 'expired': 'late',
                  'time-unknown': 'timing unknown', 'no-declared-deadline': 'no deadline'}[timing]
        self._matches[ref] = Outcome(kind, status, body)
        return Delivery(decision, 'matched', ref)

    def respond(self, ref, *, consent=False, body='', trusted_interval=None):
        meta = self._received.get(ref)
        if meta is None or ref in self._closed or consent is not True:
            raise ValueError('no open request with local permission')
        if type(body) is not str or bool(body) != (meta.request == 'substantive'):
            raise ValueError('only a substantive reply needs a nonempty body')
        windows = tuple(_time(t, trusted_interval) for t in (meta.expiry, meta.response_deadline)
                        if t is not None)
        if 'expired' in (meta.validity, meta.response_validity, *windows):
            self._closed.add(ref)
            raise ValueError('response window closed')
        interval = _usable_interval(trusted_interval)
        if meta.inconsistent_time or (interval is not None and any(
                t is not None and t > interval[1] for t in (meta.creation, meta.sent))):
            self._closed.add(ref)
            raise ValueError('inconsistent timestamps')
        if 'time-unknown' in windows:
            raise ValueError('outside known response window')
        fields = (Field(1, '!', _REPLY + meta.request + '\n' + body), Field(7, '!', ref))
        record = self._peer.send(fields)
        self._closed.add(ref)
        return record

    def status(self, ref, *, trusted_interval=None):
        if ref in self._matches:
            return self._matches[ref]
        kind, deadline = self._sent[ref]
        overdue = _time(deadline, trusted_interval) == 'expired'
        return Outcome(kind, 'overdue, receipt unknown' if overdue else 'receipt unknown')
