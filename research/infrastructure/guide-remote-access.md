# I3.4 · Which remote access paths merit another trial?

**Reject pure pads for unattended administration after loss of trusted
state.** Even the 17,352-byte administration trace needs a person to
reissue material. If computational protection is acceptable, test hybrid
SSH against the same recovery deadline. The existing loopback checked
negotiation and authentication only. No path has deployment approval.

Before comparing, name the endpoints, authorized people and actions,
secrecy lifetime, recorder and endpoint threats, and acceptable metadata
exposure. Set limits on visits, material in custody, time between refills
and outage after each fault. Require verified identity at every hop.
Reject a missed limit and leave unmeasured requirements open.

## Choose the service and check identity

| Service | Candidates and required checks | Where protection ends |
| --- | --- | --- |
| [Administration](network-admin.md) | For SSH verify the host against an independent pin and the user against the host's authorized keys. Check permission for the requested action separately. | Client to managed host. A host-to-host tunnel still needs application authentication and authorization. Logs and onward connections are separate exposures. |
| [Routed site traffic](site-tunnel.md) | Compare WireGuard with and without an independent pre-shared key (PSK). Verify static peer keys and allowed inner address ranges. A PSK adds a possession check. | West to east gateway. Neither LAN is covered. A gateway key identifies no individual operator. SSH here compares a stream only. |
| [Forwarded web traffic](onward-web.md) | Verify user–gateway and gateway–origin bindings separately. Reject this proxy model if the user must directly authenticate the origin or hide content from the gateway. | The gateway reads requests and replies and starts a separate hop to A or B. No arbitrary origin support for SSH or WireGuard is assumed. |

For a hypothetical pad on any leg,
[verify both devices and roles offline](../provisioning/ceremony.md).
Require fresh independent single-use data and authentication pools per
direction, bounded verification attempts and protected replay history.
[Ideal content secrecy](../../docs/foundations.md)
assumes uniform secret material. None of these comparisons hides traffic
timing, volume and endpoints from a network observer.

**If hybrid SSH is required, check the actual selection.** In the
[I3.1 OpenSSH 10.0p2 loopback](negotiation.md), both peers selected
`mlkem768x25519-sha256` when offered first on both sides. A client allowing
`curve25519-sha256` also authenticated against a classical-only server.
That result fails a hybrid requirement. A hybrid-only client refused that
server. With hybrid selected, a wrong host pin caused verification failure
before both peers confirmed NEWKEYS. Changing only the authorized key
left the transport established, but the server refused the user. Both
signatures were classical Ed25519. The fixture staged both trust lists
and exercised no commands, workload transfer or recovery.

## Budget every pair

The [I2.2 matched traces](networks.md) count required visits and unique
secret bytes supplied across each trace, including unused capacity and
refused demand. Each visit supplies one pair. Two endpoint copies double
the bytes loaded. Hybrid SSH and ordinary WireGuard each need **zero
offline pair-secret visits and bytes** given authenticated remote key
distribution. This excludes credentials, handshakes and device repair.

| Pair | Application bytes forward / reverse | Pad visits (pairing + refill + reissue) | Pad bytes supplied | WireGuard PSK visits / bytes |
| --- | ---: | ---: | ---: | ---: |
| Client → host | 480 / 16,872 | 2 + 0 + 1 | 25,377,792 | 2 / 64 |
| West → east | 7,000,000 / 8,000,000 | 3 + 2 + 1 | 50,755,584 | 3 / 96 |
| User → gateway | 10,089 / 24,530 | 1 + 0 + 0 | 8,459,264 | 1 / 32 |
| Gateway → A | 7,089 / 16,353 | 1 + 0 + 0 | 8,459,264 | 1 / 32 |
| Gateway → B, visit unavailable | 3,000 / 8,177 | 1 + 0 + 0 | 8,459,264 | 1 / 32 |

One pack supplies 512 slots each way at 4,096 data plus 4,165
authentication bytes per slot. [Count records](network-admin.md) by
rounding each event up separately per direction at 4,088 payload bytes.
The model omits binary encoding expansion, retries and control traffic.
One reusable 32-byte PSK suffices per initial or replacement pair.
For ten independent copies of the administration trace, budget 30 visits
and 253,777,920 unique pad bytes versus 20 visits and 640 PSK bytes.
Each pair sees one peer change, one clean restart and one uncertain restart.

Web demand totals 34,619 application bytes or 69,238 byte-hops. The three
pairs require three visits and 25,377,792 pad bytes or 96 PSK bytes.
**Both modes refuse B** without a visit. Unused capacity at A cannot
help. Reconsider if B can be provisioned before first use. If B cannot
be verified, every mode refuses it.

## Restart, loss and migration

1. **Classify the restart.** Resume pad accounting only with trusted
   allocation, replay and verification debit records. On uncertainty halt
   affected pairs and require fresh issuance. The
   [rollback control](../lifecycle/storage-faults.md) repeated a release,
   debit number and display. A clean final restart cuts administration
   visits to two. At the sites it replaces a reissue with a refill,
   leaving six visits. SSH and both WireGuard modes assume intact
   credentials, any required PSK and fresh independent session randomness.
   No recovery time was measured.
2. **Contain loss or compromise.** An attacker controlling an endpoint can
   read plaintext and exercise its privileges. Stop affected sessions, notify
   peers over an independent authenticated route, revoke exposed credentials and
   establish clean replacement endpoints. Reverify identities and replace
   affected PSKs. Retire both pad directions and issue new batches and
   contexts. A lost copy may expose matching past and future records.
   Neither rekeying nor reissue recalls plaintext. Count the lost east
   gateway once among the two site identity changes.
3. **Reassess before switching.** Recount after peer churn, traffic growth
   or missed visits. With a four-visit site cap, 734 slots each way still
   require five visits. At 735, four supply 48,574,680 bytes. The required
   reissue remains. For bounded access between known peers, reconsider
   pads if long-lived content warrants the custody cost and in-person
   refill and reissue fit the outage limit. Reopen unattended pad trials
   only with evidence of recovery within the deadline without intervention,
   reuse or weaker identity checks.
4. **Review changes in trust.** In the [I1.2 recorder scenario](properties.md),
   authentication held during the exchange. Later failure of curve assumptions
   leaves SSH's ML-KEM contribution. Ordinary WireGuard loses its Diffie–Hellman
   barrier. A secret PSK adds a symmetric barrier, but its later disclosure
   removes that protection across sessions sharing it. Recheck
   establishment and authentication separately after policy, software or
   evidence changes. If no candidate
   meets the required secrecy model, leave the requirement unmet.

## Reproduce the counts offline

Run from the repository root. The prior loopback observations are separate.

```sh
python3 -m workloads.networks
for name in network_admin site_tunnel onward_web networks
do
    python3 -m unittest discover -s tests -p "test_${name}.py" -v || exit 1
done
```
