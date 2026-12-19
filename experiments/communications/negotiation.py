"""C4.7 synthetic local preferences. Trusted control events, no wire protocol."""
from dataclasses import dataclass, replace


class Refused(ValueError):
    pass


def _identifier(value):
    return type(value) is bytes and len(value) == 16


@dataclass(frozen=True)
class Proposal:
    association: bytes
    initiator: str
    serial: int
    source: bytes
    target: bytes
    profile: str

    @property
    def exchange_id(self):
        return self.association, self.initiator, self.serial


@dataclass(frozen=True)
class Agreement:
    proposal: Proposal


@dataclass(frozen=True)
class Checkpoint:
    history: tuple[bytes, ...]
    issued: int = 0
    peer_serial: int = 0
    pending: Proposal | None = None
    receipt: Agreement | None = None


class Negotiator:
    """One serialized endpoint per unique association and role, provisioned once."""

    def __init__(self, association, role, bindings, initial):
        if not _identifier(association) or type(role) is not str or role not in ('A', 'B'):
            raise Refused('invalid association or role')
        self._association, self._role = association, role
        self._peer = 'B' if role == 'A' else 'A'
        self._profiles = {}
        for context, profile in bindings:
            if (not _identifier(context) or context in self._profiles or
                    type(profile) is not str or profile not in ('text/1', 'message/1')):
                raise Refused('invalid or duplicate binding')
            self._profiles[context] = profile
        if not _identifier(initial) or initial not in self._profiles:
            raise Refused('unknown initial context')
        self._head = self._live = Checkpoint((initial,))

    def checkpoint(self):
        if self._live is None:
            raise Refused('halted')
        return self._live

    def _commit(self, **changes):
        # Model one atomic local update and a separately protected latest-state witness.
        self._head = self._live = replace(self.checkpoint(), **changes)

    def restart(self, saved):
        self._live = None
        if type(saved) is not Checkpoint or saved != self._head:
            raise Refused('missing or stale checkpoint')
        self._live = self._head

    @property
    def preferred(self):
        return self.checkpoint().history[-1]

    def profile_for(self, committed_context):
        """Caller supplies the actual eligible context of a committed core delivery."""
        if not _identifier(committed_context) or committed_context not in self.checkpoint().history:
            raise Refused('unagreed context')
        return self._profiles[committed_context]

    def _target(self, context):
        if (not _identifier(context) or context not in self._profiles or
                context in self.checkpoint().history):
            raise Refused('unknown or previously selected context')
        profile = self._profiles[context]
        if self._profiles[self.preferred] == 'message/1' and profile != 'message/1':
            raise Refused('downgrade')
        return profile

    def propose(self, target, *, consent=False):
        state = self.checkpoint()
        if consent is not True or state.pending or state.issued >= 2**64 - 1:
            raise Refused('no consent, proposal outstanding or serial exhausted')
        p = Proposal(self._association, self._role, state.issued + 1,
                     self.preferred, target, self._target(target))
        self._commit(issued=p.serial, pending=p)
        return p

    def _verify_input(self, p, authenticated_peer, origin):
        # The trusted caller attests event type, origin of delivery and all event fields.
        if (type(authenticated_peer) is not str or authenticated_peer != self._peer or
                type(p) is not Proposal or not _identifier(p.association) or
                p.association != self._association or type(p.initiator) is not str or
                p.initiator != origin or type(p.serial) is not int or not 0 < p.serial < 2**64 or
                not _identifier(p.source) or p.source != self.preferred or
                type(p.profile) is not str or p.profile != self._target(p.target)):
            raise Refused('unverified, stale or incompatible exchange')

    def agree(self, proposal, *, authenticated_peer=None, consent=False):
        state = self.checkpoint()
        self._verify_input(proposal, authenticated_peer, self._peer)
        if consent is not True or proposal.serial <= state.peer_serial:
            raise Refused('no consent or stale serial')
        if state.pending and self._role == 'A':
            raise Refused('simultaneous proposal, A retains priority')
        receipt = Agreement(proposal)
        self._commit(history=state.history + (proposal.target,), pending=None,
                     peer_serial=proposal.serial, receipt=receipt)
        return receipt

    def confirm(self, receipt, *, authenticated_peer=None):
        state = self.checkpoint()
        if type(receipt) is not Agreement:
            raise Refused('expected agreement')
        p = receipt.proposal
        self._verify_input(p, authenticated_peer, self._role)
        if p != state.pending:
            raise Refused('no matching proposal')
        self._commit(history=state.history + (p.target,), pending=None)
