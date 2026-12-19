from dataclasses import dataclass

from experiments.communications.negotiation import Checkpoint, Negotiator, Refused
from experiments.communications.requests import Delivery, Requests
from reference.communications.message import Metadata, _deadline, _usable_interval


@dataclass(frozen=True)
class Recovery:
    mapping: Checkpoint
    revision: int


@dataclass(frozen=True)
class Observation:
    result: str
    simulated_effect: bool = False


@dataclass
class _Action:
    context: bytes
    meta: Metadata
    outcome: str = 'pending'
    veto: str | None = None


class Coordinator:
    def __init__(self, association, role, pairs, initial, *, limit):
        pairs = tuple(pairs)
        bindings = [(p.context_id, p.profile) for p in pairs]
        self._control = Negotiator(association, role, bindings, initial)
        direction = 0 if role == 'A' else 1
        self._text = {p.context_id: (p.a, p.b)[direction] for p in pairs if p.profile == 'text/1'}
        self._requests = {p.context_id: Requests(p, direction, limit=limit)
                          for p in pairs if p.profile == 'message/1'}
        self._retired, self._seen = set(), set()
        self._actions, self._sent = {}, {}
        self._revision = 0
        self._live = True

    def checkpoint(self):
        return Recovery(self._control.checkpoint(), self._revision)

    def restart(self, saved):
        self._live = False
        if type(saved) is not Recovery or saved.revision != self._revision:
            raise Refused('missing or stale workflow')
        self._control.restart(saved.mapping)
        for action in self._actions.values():
            if action.outcome == 'intent':
                action.outcome = 'uncertain'
                self._revision += 1
        self._live = True

    def _eligible(self, context):
        if not self._live:
            raise Refused('halted')
        profile = self._control.profile_for(context)
        if context in self._retired:
            raise Refused('retired')
        return profile

    def retire(self, context):
        self._eligible(context)
        self._retired.add(context)
        self._revision += 1

    def propose(self, target, *, consent=False):
        self._eligible(self._control.preferred)
        return self._control.propose(target, consent=consent)

    def agree(self, proposal, *, authenticated_peer=None, consent=False):
        self._eligible(self._control.preferred)
        return self._control.agree(proposal, authenticated_peer=authenticated_peer, consent=consent)

    def confirm(self, receipt, *, authenticated_peer=None):
        self._eligible(self._control.preferred)
        self._control.confirm(receipt, authenticated_peer=authenticated_peer)

    def ask(self, content, kind, *, deadline=None, expiry=None):
        context = self._control.preferred
        if self._eligible(context) != 'message/1':
            raise Refused('structured context required')
        self._revision += 1
        ref, record = self._requests[context].ask(content, kind, deadline=deadline, expiry=expiry)
        self._sent[ref] = context
        return ref, record

    def status(self, ref, *, trusted_interval=None):
        if not self._live:
            raise Refused('halted')
        return self._requests[self._sent[ref]].status(ref, trusted_interval=trusted_interval)

    def receive(self, context, record, *, trusted_interval=None):
        profile = self._eligible(context)
        self._revision += 1
        if profile == 'text/1':
            d = self._text[context].receive(record, trusted_interval=trusted_interval)
            return Delivery(d, 'presented' if d.reason == 'accepted' else 'refused')
        delivery = self._requests[context].receive(record, trusted_interval=trusted_interval)
        if delivery.event != 'requested':
            return delivery
        message = delivery.decision.presentation
        if message.content in self._seen:
            return Delivery(delivery.decision, 'duplicate logical request')
        self._seen.add(message.content)
        self._actions[delivery.reference] = _Action(context, message.metadata)
        return delivery

    def _lookup(self, ref):
        if ref not in self._actions:
            raise Refused('no actionable request')
        action = self._actions[ref]
        self._eligible(action.context)
        return action

    def _window(self, action, trusted_interval):
        meta = action.meta
        interval = _usable_interval(trusted_interval)
        validity = _deadline(meta.expiry, interval, 'no-declared-expiry')
        if action.veto:
            raise Refused(action.veto)
        if 'expired' in (meta.validity, validity):
            action.veto = 'expired'
        elif meta.inconsistent_time or (interval and any(
                t is not None and t > interval[1] for t in (meta.creation, meta.sent))):
            action.veto = 'inconsistent time'
        if action.veto:
            self._revision += 1
            raise Refused(action.veto)
        return validity

    def respond(self, ref, *, consent=False, body='', trusted_interval=None):
        action = self._lookup(ref)
        self._window(action, trusted_interval)
        self._revision += 1
        return self._requests[action.context].respond(
            ref, consent=consent, body=body, trusted_interval=trusted_interval)

    def outcome(self, ref):
        return self._lookup(ref).outcome

    def act(self, ref, *, consent=False, trusted_interval=None, interrupt=None):
        action = self._lookup(ref)
        if interrupt not in (None, 'before effect', 'after effect'):
            raise ValueError('unknown interruption')
        validity = self._window(action, trusted_interval)
        if consent is not True or validity != 'within-validity' or action.outcome != 'pending':
            raise Refused('no permission, known validity or pending action')
        self._revision += 1
        action.outcome = 'intent'
        if interrupt == 'before effect':
            self._live = False
            return Observation('interrupted')
        simulated_effect = True
        if interrupt == 'after effect':
            self._live = False
            return Observation('interrupted', simulated_effect)
        action.outcome = 'committed'
        return Observation('committed', simulated_effect)
