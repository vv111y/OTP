# R3.2 · Restore a dummy archive and replace its key

B and C restored both files from the backup with site A missing and the
primary directory offline. All three new pairs opened both replacement
images. The old key failed on the replacement and still opened both old
copies. Retirement cannot recall copies already taken.

## Isolated reproduction

Use Python 3.12.16 and Node v24.24.0 as in the 19 December 2026 trial.
Follow the [R2.2 setup](../../experiments/recovery/threshold.md) in a
fresh private offline directory outside the repository. Use exactly the
two [R2.1 pinned sources](selection.md) and local package manifest.
Copy [restore.py](../../experiments/recovery/restore.py) and
[restore.mjs](../../experiments/recovery/restore.mjs) beside the manifest.
Use no installed packages, startup hooks, existing archives or user files.
From that directory run the following commands.

```sh
sha256sum src/index.ts src/csprng.ts
python3 -I -B restore.py
```

The checker must compare both source digests with R2.1 and require a
successful exit, both file verification lines and the final G2 acceptance
line. Record counts, versions and outcomes only. Stop on any discrepancy.
The launcher uses a new temporary directory and runs Node with read access
to the fixture and write access to that run directory. The witness verifies
both pins and the local Web Crypto binding before importing the candidate.
No package manager, system archive extractor or network service is used.
The ordinary Python test suite does not exercise this opt-in drill.

## Custody, restore and cutover

1. The Python launcher builds one 10,240-byte USTAR archive from the two
   constants below. Node checks its complete SHA-256 against
   `70aa9b26e485411ed403855fc18cfdf326fb323276c4916e5f8f3c0a2f8041a7`.
   Different archive metadata also fails this fixed test vector.
2. Protect it once with a disposable random 32-byte G1 key and store two
   identical 10,268-byte images. The [I2.1](../infrastructure/storage.md)
   authenticated-storage comparison supplies the algorithm. Here one
   archive is one record. Each generation uses one [AES-256-GCM](https://www.rfc-editor.org/rfc/rfc5116.html#section-5.2)
   encryption with a 12-byte IV and a 16-byte tag. The associated data
   `synthetic-ustar/record-0/G1` binds the archive, position and generation.
   Copying the protected bytes to the backup performs no second encryption.
3. Use the [R3.1](drill.md) two-of-three policy. Check distinct share indices
   and retain a private comparison digest for each site's share and each
   generation's key. Remove the input archive and A's share from the
   available set. A+B fails. Move the primary directory aside. Check B+C
   against the inventory, combine their shares and verify the key digest.
   Authenticate the backup before releasing plaintext. Check the complete
   archive digest. Bring the primary back and check it separately.
4. Re-encrypt the recovered archive with a fresh random G2 key, a new IV
   and the G2 binding. Check that the key changed. Reconstruct separately
   from D+B, D+C and B+C and authenticate both images with each pair.
   This is key rotation as well as share replacement.
5. For each generation the launcher checks that the primary and backup
   images agree, compares the recovered archive with the original bytes
   and writes both recovered files to a new empty generation directory.
   Read back the exact names and bytes. Confirm both image inventories
   before removing both known G1 images and reporting acceptance.

## Evidence and exclusions

| Input or control | Observed result |
| --- | --- |
| `note.txt` and `sample.dat` | UTF-8 `synthetic recovery` plus LF (19 bytes) and the 256 byte values in ascending order. Both matched after each restore. |
| Extra `counter.txt` or changed note in a separate in-memory archive | Both rejected by the launcher before writing restored files. |
| Request G1 against the G2 record | Refused before reconstruction for either store. |
| G1 key with G2 image, or G2 key with G1 image | Web Crypto rejected both combinations in each store. |
| G1 key and G1 image with G2 associated data | Authentication failed in both stores. With the original G1 binding both still opened. |
| One edited G2 tag byte in each read buffer | Both refused. Stored copies stayed unchanged. |

Only the two fixed regular files enter the archive. The launcher checks
the exact ordered member list, types and payloads, then writes bytes under
its own fixed names. It never extracts provider-supplied paths. Each image
directory contains only `G1.gcm` and `G2.gcm` before retirement. Each file
contains only IV, ciphertext and tag. No filesystem snapshot, device
image, pad, communication key, allocation cursor, verifier budget, replay
map or communication state is read or restored. Key shares and trusted
generation records are separate inputs to the recovery process. Neither
is embedded in the archive or restored to the output files. Restoring
these files cannot authorize resumed communications.

## Failure boundaries

The expected generation comes from a separate trusted in-memory record.
An old authentic image alone cannot establish freshness. If a pair, image,
independent check or cutover is uncertain, withhold acceptance and resolve
the discrepancy before retiring required copies. Inventory all old versions
and replicas independently. An old snapshot still relying on G1 requires
its own migration or explicit retention decision.

These are two directories on one host and simulated custodians. The
launcher removes the entire temporary exercise on normal exit or handled
failure. It is no model of crash-safe replacement. This experiment provides
no independent custody, authenticated external inventory, durable rollback
protection, secure erasure, infrastructure-scale evidence or operational
approval.
