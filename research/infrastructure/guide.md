# I3.2 · What can safely come back from a backup?

**Restore only the authorized data.** A valid old archive can be the
right recovery target. Its age disqualifies it as evidence of which
keys, permissions or pad positions are current. These decisions select
further synthetic trials. No path has operational approval.

## Size the archive before choosing custody

In the [I2.1 storage comparison](storage.md), write 1 TiB, take snapshot
S0, rewrite a quarter, take S1, then rewrite the first eighth. Keep both
snapshots and the old active root until the restored S0 commits. Compare
two ciphertext stores with two separate custody sites. Each site holds
one **complete readable copy** of all required decryption material.

| Restore choice | Peak pad data per site | End pad data per site | AES-256-GCM batch keys per site, peak → end |
| --- | ---: | ---: | ---: |
| Protect every restored record anew | 2.375 TiB | 2.25 TiB | 128 → 96 B |
| Reuse exact immutable S0 references under a new authorized manifest | 1.375 TiB | 1.25 TiB | 96 → 64 B |

For fresh encryption, add 1 + ¼ + ⅛ + 1 TiB and count four independent
32-byte keys in the alternative. Only the second rewrite loses its last
reference at commit. Across custody sites that leaves **4.5 TiB of pad
data or 192 B of keys**. After fresh restore, the two ciphertext stores
together hold 4.5 TiB of payload under either protection method.

At an illustrative **2.25 TiB pad limit per site**, reject fresh restore.
Each site would be 128 GiB short at peak. Reusing references fits the
data limit only if retaining the old protection is acceptable. It cannot
rotate an exposed key. Recount on changes to writes, retention or copy
policy. Keep consumed pads solely for required reads, never for new
writes. The counts exclude manifests, ledgers and authentication overhead.
Bulk pads still need a reviewed storage authenticator for repeated reads.
GCM still needs validated lifetime limits and unique nonces per key.

## Decide who can restore

With whole copies, losing one custody site leaves the other usable.
Losing both prevents decryption of the affected records. A thief with
either site and a matching ciphertext store can read all 2.25 TiB of
retained records after fresh restore. For narrower theft, one record's
pad exposes 4 KiB with its ciphertext. The first rewrite's batch key
exposes 0.25 TiB with its ciphertext.

If one custodian must be unable to recover the key and one site may fail,
reject whole copies. Test [two-of-three custody](../recovery/failure-matrix.md)
of a separate archive key. Count distinct verified shares of one generation.
Two copies of one share count once. A common account able to read two
shares defeats separation. A second stolen share can arrive years later.
Sharing leaves the archive cipher's computational assumptions in place.

1. **Authorize the target.** An operator and independent checker verify the
   requester, custodians, sites and recovery endpoint. Check the requested
   volume, snapshot, record addresses and versions against an authenticated
   manifest and independent current history. Require explicit approval of
   an older target. Halt on conflicting or missing evidence.
2. **Contain loss.** Suspend the missing site and inventory possible
   copies. Treat uncertain access as possible theft. In the
   [lost-site procedure](../recovery/drill.md), check site, index,
   generation and share contents against independent records. Require
   two genuine sites and verify the reconstructed key in isolation.
   Never guess a pair after unexplained corruption.
3. **Check the backup.** In the [R3.2 archive drill](../recovery/restore.md),
   B+C recovered generation G1 with A absent and the primary offline.
   Authenticate before release, then verify the complete archive and
   read back both files by name and content. The 10,240-byte archive
   formed one 10,268-byte protected record per store. Edited tags, wrong
   generation bindings and an extra counter file all failed their checks.
4. **Rotate before retirement.** Replace A with D. Re-encrypt with a
   fresh G2 key, IV and generation binding. Require D+B, D+C and B+C
   each to verify both new images. If any check or cutover is uncertain,
   withhold acceptance and keep the working recovery path. Account for
   every replica. Migrate all required G1 snapshots before retiring the
   last G1 recovery material. While any still depend on G1, preserve that
   recovery path and record its continued exposure. The old key still
   opened both old images.

The drill simulated custody and two directories on one host with trusted
in-memory records. It tested neither the NAS workload nor physical
independence, durable cutover or erasure. Keep shares and current history
outside the archive. Exclude device images, communication pads, keys,
allocation and nonce counters, verification budgets and replay state.
An [authority restored with a snapshot](../lifecycle/storage-faults.md)
repeated a release, debit number and display.

## Compare the same failure within each use case

Fix the participants, workload, attacker, secrecy lifetime, acceptable
metadata, custody cost, refill interval and maximum outage before testing.
Hold these fixed across alternatives **within each row**. Reject a missed
limit. Leave unmeasured requirements open. Consider computational
alternatives only if the required secrecy model permits them.

| Protected task | Identity and authority to check | Failure that decides the trial | When to reconsider or migrate |
| --- | --- | --- | --- |
| Archive to recovery endpoint | Verify the owner, snapshot and independent custody paths | Fresh restore exceeds the example cap. One readable site defeats a two-person rule. | Trial authenticated storage with separate key custody. Reopen bulk pads only with peak capacity, verified freshness and tested recovery within the outage limit. |
| [Personal text](guide-communications.md) between two contacts | Verify both people, devices, roles and profile offline | In 60 days each direction fits 124,800 of 128,000 bytes and 720 of 768 slots. The disrupted trace misses two 3,600-second deadlines. Zero misses allowed. | Keep the capacity result only. Content-only `message/1` exceeds the cap by 10,480 bytes. Refill within 55 days or resize. Compare [Signal](properties.md) with safety numbers rechecked after changes. |
| [Emergency display](guide-communications.md) at each station | Verify dispatch and station independently. Check time and local authority again before action. | A first display at 91 seconds misses the inclusive 90-second limit and is stale. Dropping it still misses. | Reject this path until a bounded fault trial including fallback shows zero misses and zero stale displays after 364 idle days. Require trusted time. |
| [Credential delivery](guide-communications.md) to a device | Require an existing verified binding and independent installation check | A matched receipt leaves installation unknown. | Reconcile device and version before reissue. Reject self-authorizing setup. |
| [Administration](guide-remote-access.md) to a managed host, 512 slots per direction | Check host pin, authorized user and action separately | Uncertain state forces a third pad visit even for 17,352 bytes. Reject unattended recovery. | A clean final restart needs two visits. Test hybrid SSH under the same outage limit. |
| [Site tunnel](networks.md) between gateways | Verify peer keys and inner address ranges. Neither LAN is covered. | With four visits allowed, 734 slots per direction need five visits. | At 735, four suffice including reissue. Compare WireGuard with or without a separate per-pair secret. |
| [Web proxy](guide-remote-access.md) across two hops | Verify each leg. The gateway reads content. | No visit to origin B blocks both pads and a separate pre-shared key there. | Prearrange B or test authenticated remote establishment. Reject the proxy if direct origin verification is required. |

The [I3.1 OpenSSH loopback](negotiation.md) selected
`mlkem768x25519-sha256` on both peers. A compatible client also
authenticated with `curve25519-sha256`, failing a hybrid requirement.
A hybrid-only client refused that server. A wrong host pin stopped the
exchange and a wrong authorized key blocked the user after transport setup. Both
signatures were classical Ed25519. No command or recovery was tested.

On device loss or compromise, stop affected sessions, notify peers over
an independent authenticated route, revoke exposed credentials and
replace affected shared secrets. Retire both pad directions. Reverify
clean replacements and issue fresh material and contexts. Count retained
copies against past and future exposure. No migration recalls plaintext
from a compromised endpoint.

The [reference tags](../communications/structured-interop.md) use public
fixtures. Relay timing trials use symbolic verification and simulated
time. Physical entropy, persistent state, real deadlines and recovery
cost remain open. Follow [I2.1](storage.md), [I3.3](guide-communications.md)
and [I3.4](guide-remote-access.md) for offline count checks. R3.2 and
I3.1 have separate opt-in reproductions.
