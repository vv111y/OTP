# I2.3 · One protected administration hop

[Calculator](../../workloads/network_admin.py) · [Controls](../../tests/test_network_admin.py) · [Identity and establishment assumptions](properties.md)

Run `python3 -m workloads.network_admin` and `python3 -m unittest discover -s tests -p test_network_admin.py -v`. This is synthetic demand accounting. No connections, credentials, actual packet encoding, session measurements or security equivalence are implied.

## Shared input and output

`compare(Hop(source, destination, events, offline=True, verified=True), slots_per_direction=64)` returns one `Counts` per mode. Use `count(hop, mode, slots_per_direction=...)` for one applicable mode. Endpoints are distinct role labels identifying **where protection terminates**. Use separate hops for successive legs or different destination pairs. Count a forwarded byte once per protected leg and once as application demand across the path. Do not sum hop demands as end-user payload. Whether a mode fits a particular service requires separate review.

Each ordered `Event(kind, forward=0, reverse=0)` gives nonnegative integer **raw application bytes** after the event, from source to destination and back. Every directional tuple uses this order. An empty tuple means no setup or use. Otherwise begin with exactly one `start`, even if idle. Events have the same meaning for every alternative.

| Kind | Assumption before traffic |
| --- | --- |
| start | Establish initial pair. |
| traffic | Continue with no lifecycle change. |
| restart | Clean unattended restart. Trusted identity, pad allocation and replay history and any separate PSK survive. Reestablish computational sessions with fresh randomness. |
| rollback | Unattended restart loses confidence in pad consumption history. Halt pad service until replacement in person. Trusted computational credentials and independent fresh session state remain available by assumption. |
| change | Replace peer identity in the same role. Retire prior pair material. |
| loss | Lost device replaced with new credentials and independently verified identity. Reissue pair secrets. Count this once as a peer change, separately from restarts. |

`peer_changes` includes loss, `restarts` includes rollback. `lost_devices` and `state_losses` count those respective subsets. `verified` requires independent identity validation throughout. `offline` means physical provisioning visits are available. False identity verification refuses all nonempty traces. Missing offline access refuses pad and PSK provisioning. **All counts are requirements even on refusal.** A nonempty `refusal` means the trace cannot be served as specified. No bytes, trips or keys are claimed delivered. Successful accounting alone does not establish restart deadlines or unattended availability.

## Trip and material units

- `pad` borrows [B2.2 illustrative sizes](../../workloads/media.json). For each event and direction, split N bytes into ceil(N/4,088) fresh records, zero for no bytes. No coalescing across events, padding, retries or control traffic. `pad_data_bytes` adds eight encrypted framing bytes per record to N. `pad_auth_bytes` adds 4,165 independent authentication bytes per record. These costs exclude public headers and tags. They model hypothetical packing, **not** v1 binary transport or the C3.4 base64 expansion.
- One trip supplies a fresh complete pack for both endpoints, with S slots per direction and 4,096 data bytes plus 4,165 authentication bytes per slot. A start, change, loss or rollback begins a new pad period with one pack, forfeiting all prior capacity. Within a period keep each direction's unused slots available independently. If totals are F and R records, trips are max(1, ceil(F/S), ceil(R/S)). Additional packs count as `refill_trips`. Simultaneous exhaustion therefore needs only one refill visit. A rollback's first trip is counted in `restart_trips`, other initial visits are `pairing_trips`. This assumes a visit can occur before each shortage. `pad_supply_bytes` counts trips × 2 × S × 8,261 unique bytes including unused capacity, separate from consumed demand. Two custody copies double physical byte inventory.
- `wireguard-psk` requires one pairing trip with a fresh independent 32-byte reusable PSK on start, change or loss. `psk_bytes` counts unique secret bytes. `hybrid-ssh` and `wireguard` require no physical pair-secret visits under assumed authenticated remote public-key distribution. Zero here excludes credentials, handshake bytes, randomness, travel for device repair and other operator costs.

## ADMIN fixture

The admin client sends commands to the managed host, which returns output. SSH protects client to server. Both WireGuard alternatives terminate directly on the two hosts and still need application authorization. The hypothetical pad endpoints are those same hosts. A compromised host, logging or forwarding beyond it lies outside this hop.

| Event | Forward bytes | Reverse bytes | Fresh pad records F/R |
| --- | ---: | ---: | --- |
| start | 128 | 8,176 | 1/2 |
| restart | 64 | 4,096 | 1/2 |
| change | 256 | 4,088 | 1/1 |
| rollback | 32 | 512 | 1/1 |

Every mode faces 480/16,872 bytes, one peer change and two restarts. At S = 3, the first period needs two packs for 2/4 records. The next two periods each need one pack. Four trips supply 198,264 unique bytes. Data demand is 512/16,920 bytes and authentication demand 16,660/24,990. The PSK case needs two trips and 64 unique bytes. The two public-key-only provisioning cases need zero pair-secret trips. The pad cannot meet an unattended restart requirement after the modeled rollback without a visit. No recovery time was measured.
