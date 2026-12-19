# I2.1 · Bulk pads versus authenticated storage with separate custody

**Matched synthetic NAS workload; capacity accounting, not a storage implementation.** Compare readable retained archives, not a pad used once to send data to another location. The target is confidentiality of stolen ciphertext and rejection of modified or misplaced records, with deliberate restoration of authenticated old versions. A rollback of the current version must not be mistaken for an authorized restore. No hardware, filesystem or throughput measurement is assumed.

## Workload and custody

Use a fully allocated 1 TiB volume (2^28 records of 4,096 bytes). All units are binary. Take two immutable copy-on-write snapshots: S0 after initial writing, S1 after changing the first quarter of the volume. Rewrite the first eighth again after S1. Then restore S0 by reading it and protecting every record anew, retaining both snapshots. Publish the restored active root only after the full write is committed. All ciphertext records, including old active records, remain available until that commit. Delete the now-unreferenced second-rewrite records afterwards. No compression, additional deduplication, abandoned writes or cover data. The two designs execute exactly this sequence.

- **Bulk pad:** every new protected record consumes independent uniform payload material of equal length. Retained ciphertext needs its matching consumed pad for every authorized future read. Reading or copying an immutable ciphertext does not constitute a new encryption. A separate authenticator must bind its volume, address and version; the [authentication requirements](../../specs/authentication/acceptance.md) motivate this separation but do not supply a storage format or a budget for repeated reads. Count the pad payload first, independently of the feasibility and cost of such an authenticator.
- **Authenticated storage:** count AES-256-GCM record protection with a separate uniform 32-byte key for each of the four write batches. Store a distinct 12-byte nonce for each record under its batch key and a 16-byte tag. Authenticate the same identity, address and version fields as above. This is a comparison profile using [RFC 5116 §§3.1, 5.1–5.2](https://www.rfc-editor.org/rfc/rfc5116.html), not an assertion that the chosen batch sizes meet a particular lifetime security target. Key/nonce usage limits, authentication attempts, manifest protection and implementation quality still need validation.
- **Both designs:** keep one complete ciphertext store and one independent ciphertext-only backup. Snapshots reference already stored immutable records; each store holds one physical copy of each distinct retained record, not three copies of unchanged data. Keep two independently located, readable whole copies of all required decryption material, separated from both ciphertext stores; either custody site can recover all its keys. These are copies, not shares or an extra pool of fresh pads. Count no persistent key or plaintext copies on the NAS or restored disk. Trusted processing temporarily holds material and plaintext while unlocked. The independence and successful retirement of all copies are assumptions, not verified device properties.

## Count each write and retained object

Let N be the initial record count, a the first rewrite count (N/4), b the second rewrite count (N/8). Count each new object once, even if its plaintext equals an older object's. At the restore commit the old active root loses its references and b objects have no remaining reference. S0 still pins all N initial objects and S1 pins the a first-rewrite objects. The restored active volume pins N new objects.

| Event | New protected records | New payload TiB | Referenced distinct records after event | Retained payload TiB per store |
| --- | ---: | ---: | ---: | ---: |
| Initial write + S0 | N | 1 | N | 1 |
| First rewrite + S1 | a | 0.25 | N+a | 1.25 |
| Second rewrite | b | 0.125 | N+a+b | 1.375 |
| Full restore before releasing old root | N | 1 | 2N+a+b | 2.375 |
| Commit, release old root and retire b objects | 0 | 0 | 2N+a | 2.25 |

The peak row includes the staged new root as part of the transaction. There are **637,534,208 fresh protected records (2.375 TiB)** over the trial. Two snapshots plus active volume are **3 TiB of logical references** at the end, comprising **603,979,776 distinct protected records (2.25 TiB)**. The fresh restore produces independent protected records containing the same plaintext as S0. The second rewrite contributes 0.125 TiB that no retained root references. The two physical ciphertext stores thus hold 4.5 TiB of payload at the end (4.75 TiB at the peak), before record metadata and storage overhead.

| Cost | Bulk pad | AES-256-GCM profile |
| --- | ---: | ---: |
| Fresh data encryption material over all writes, counted once | 2.375 TiB | 4 independent 32-byte keys = 128 B |
| Peak retained decryption material, counted once | 2.375 TiB | 128 B |
| Peak material across two custody copies | 4.75 TiB | 8 key copies = 256 B |
| End retained material, counted once | 2.25 TiB | 96 B (initial, first rewrite, restore keys) |
| End material across two custody copies | 4.5 TiB | 6 key copies = 192 B |
| Material retired from both sites | 0.25 TiB | 2 copies of second-rewrite key = 64 B |

The pad's data cost alone at the end equals the two stores' retained ciphertext payload. Its key bytes cannot be replaced by a short seed without changing the secrecy claim. Real authentication, manifests, pad references and allocation ledgers add costs; the table is not a complete system footprint. For GCM the 28 nonce/tag bytes per retained record add 15.75 GiB per store at the end (31.5 GiB across two copies). For illustration, a pad authenticator using a fresh 16-byte secret tag mask and a 16-byte public tag per record would add 9.5 GiB of mask consumption and 9 GiB of retained masks per custody site, plus 9 GiB of public tags per ciphertext store. Hash secrets and the repeated-verification bound are not counted here. These mask assumptions are not a validated storage authentication construction. See [capacity accounting](../../docs/capacity.md) for why separate material matters.

Snapshot creation by itself does not consume record-level pad or GCM nonce material (new manifest protection is excluded and unquantified). As a sensitivity check, if restore instead reactivates the *exact* original immutable ciphertext references in a new authorized manifest, no record is newly encrypted. With the same final logical references, total fresh payload is then 1.375 TiB, and final retained payload is 1.25 TiB per store (2.5 TiB across the two pad custody copies). Two batch keys remain (128 B across both sites). This alternative needs authenticated version selection and a crash-safe manifest update; it must not copy back an old encryption allocator.

### Reproduce the counts

Run this arithmetic with Python 3; it creates no data, pads, nonces or keys. Change N, a and b to test another size and rewrite fraction for the same sequence, assuming N > 0 and 0 <= b <= a <= N. Empty rewrite batches consume no key.

```python
N, a, b, B = 2**28, 2**26, 2**25, 4096
for restore_fresh in (True, False):
    r = N if restore_fresh else 0
    written = N + a + b + r
    retained = N + a + r
    batches = 1 + int(a > 0) + int(b > 0) + int(restore_fresh)
    print("fresh restore", restore_fresh)
    print("records written/retained/logical references", written, retained, 3*N)
    print("TiB payload written/retained/two copies", written*B/2**40, retained*B/2**40, 2*retained*B/2**40)
    print("GCM retained nonce/tag GiB per store", 28*retained/2**30)
    print("example pad mask GiB consumed/retained", 16*written/2**30, 16*retained/2**30)
    print("GCM key bytes across two copies peak/end", 2*32*batches, 2*32*(batches-int(b > 0)))
```

## Theft, loss and rollbacks

Each row below resets to the final full-restore state unless it says otherwise. Count **decrypted protected-record payload**, not previously unknown information: for example, the restored 1 TiB contains the same bytes as S0. Distinguish ciphertext-only access, later combination with custody material and access to trusted processing.

| Event or adversary read | Bulk pad | AES-256-GCM profile |
| --- | --- | --- |
| Thief copies either complete ciphertext store (no custody or live access) | 2.25 TiB of records captured; no extra payload information from the ideal XOR ciphertext under the conditional secrecy assumptions, subject to authenticator/metadata leakage. | Same captured records; payload secrecy depends on the computational assumptions and correct nonce use. |
| Thief copies either whole readable custody site, no ciphertext | One complete mapping of 2.25 TiB of consumed pads lets the thief decrypt matching ciphertext if obtained later. | Three retained batch keys let the thief decrypt every matching recorded object if ciphertext is obtained later. |
| Thief gets both a complete ciphertext store and one complete readable custody site | All 2.25 TiB of retained records decrypt. | All 2.25 TiB of retained records decrypt. |
| Thief gets one first-rewrite record's pad or the key for that batch, plus ciphertext store | 4 KiB for the stolen pad; no other independent pads disclosed by that value. | 0.25 TiB of retained encrypted-record payload for that batch. Later batches use independent keys. |
| Thief recorded the second rewrite before retirement and later acquires an undeleted key-material copy for that batch | Another 0.125 TiB of recorded data can decrypt with its matching material. | Another 0.125 TiB can decrypt with the old batch key. |
| Thief reads the unlocked processor while restoring or serving data | Plaintext accessible to that processor is exposed; further retained material may be accessible depending on actual trust boundaries. | Same limitation. |

Theft of authentication secrets can also enable forgery; payload pad theft alone does not imply tag forgery. Metadata (record addresses, timings, versions, snapshot structure, lengths and duplicated references) remains visible in this model and may already predict content. Exposure may accumulate across thefts at different times. Retirement helps against a later theft only if all copies have actually been removed and the attacker did not acquire them earlier. Pads that have been consumed but retained for reads cannot be retired merely because a write succeeded. Conversely, any stocked unused pad could expose future writes if stolen before use; count such inventory separately.

For the owner, losing a single ciphertext copy or a single custody copy leaves a recovery path. Losing both custody copies of a required key or pad prevents decryption of the corresponding protected object even if its ciphertext survives. Duplicate plaintext might be available under a different surviving instance, but that does not validate the inaccessible old record. Correlated backup or account access defeats the assumed independence. See the [custody failure matrix](../recovery/failure-matrix.md); no threshold reconstruction or backup system is being implemented here.

**Rollback negative control.** If a snapshot restores a pad allocator and fresh content is encrypted with the same pad range, XOR of the two ciphertexts is XOR of their plaintexts. If a GCM nonce allocator rolls back under the same key, repeat encryption with that nonce violates the uniqueness assumption and jeopardizes both secrecy and authenticity ([RFC 5116 §5.1.1](https://www.rfc-editor.org/rfc/rfc5116.html#section-5.1.1)). Replaying unchanged protected bytes is different from a fresh encryption. An old but correctly tagged block or a whole old manifest can still be valid. Both profiles require independently protected latest-state/version evidence, an authenticated snapshot manifest identifying the intended volume and records, and explicit authorized restoration. Bind verification to that manifest and fail closed on an unresolved version or state conflict. Restore the application data, not the allocation authority, current manifest anchor or nonce high-water state. A failed or uncertain reservation must not come back into circulation. These are required properties, not demonstrated by this arithmetic. The [live-copy lifecycle results](../lifecycle/live-results.md) show why a counter in a backup is insufficient.

## Decision boundary

The comparison establishes the storage/custody tradeoff for the specified update history. A bulk pad preserves a conditional, information-theoretic confidentiality possibility for payloads but requires the old pad material as long as its matching protected records must be readable. The much smaller reusable symmetric key inventory is feasible to copy without bulk transport, but it creates a computational security dependency and a larger exposure domain per key. Neither count establishes actual secure storage. Revisit for a measured write/retention workload, a reviewed storage authentication/freshness scheme and lifetime bound, real custody/erasure behavior and a recovery test with independent rollback evidence. Neither a present product nor operational use has been approved.
