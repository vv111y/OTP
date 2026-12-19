# I3.1 · Hybrid SSH on an isolated loopback

On 19 December 2026 the local client and server both reported
`mlkem768x25519-sha256`, exchanged new transport keys and accepted a
disposable user key. A second run with the same client preference and a
classical-only server authenticated using `curve25519-sha256`. **A successful
login alone cannot identify the negotiated exchange.**

## Reproduce

Run the [opt-in fixture](../../experiments/infrastructure/negotiation.py)
from the repository root in an isolated, disposable Linux environment
as an ordinary account eligible for local public-key authentication.

```sh
python3 -m experiments.infrastructure.negotiation
```

Both `/usr/bin/ssh` and `/usr/sbin/sshd` reported OpenSSH_10.0p2
Debian-7+deb13u4 with OpenSSL 3.5.10 (1 Dec 2026). The fixture used
`/usr/bin/ssh-keygen` and Python 3.12.16. An unavailable binary, locked
account or changed diagnostic format can prevent reproduction. Do not
change system access controls to obtain a passing result. Stop on any
exception or missing row. The normal offline Python suite does not run
this local socket experiment.

The driver creates temporary Ed25519 host, user and control keys in a
private directory. It uses the invoking non-root account locally, a
fixture-only host alias and pin, an explicit identity and a private list
of authorized keys. Child processes receive only a fixed path and locale.
The client ignores ambient SSH configuration, agents and known hosts.
Each run accepts one TCP connection on an ephemeral IPv4 loopback port
and closes the listener before starting [sshd in inetd mode](https://man.openbsd.org/sshd.8)
on the connected socket. The server reads only the generated configuration
for this trial. No password, PAM, shell, command, subsystem or forwarding
session is used. The driver terminates an idle client after three seconds.
Only versions and checked outcomes are printed. Raw diagnostics stay in
process memory. Normal cleanup removes the temporary directory without
demonstrating secure erasure.

## What each endpoint observed

H denotes `mlkem768x25519-sha256` and C denotes `curve25519-sha256`.
H,C is an explicit ordered offer. The experiment does not infer a default
from [OpenSSH release notes](https://www.openssh.org/txt/release-10.0).
Each row starts a new connection.

| Case | Client | Server | Agreed exchange | Host pin matches | Both received NEWKEYS | User authenticated |
| --- | --- | --- | --- | --- | --- | --- |
| Preferred | H,C | H,C | H | Yes | Yes | Yes |
| Required | H | H,C | H | Yes | Yes | Yes |
| Compatible | H,C | C | C | Yes | Yes | Yes |
| Required, incompatible | H | C | No match | Unreached | No | Unreached |
| Different host pin | H | H,C | H | No | No | Unreached |
| Different authorized key | H | H,C | H | Yes | Yes | No |

The fixture checks both peers' selected algorithm lines. It removes the
server's trailing `[preauth]` annotation before comparing the names.
Both reported `ssh-ed25519` for the host key whenever the exchange
algorithms matched. The client separately confirmed the trusted host key.
Both peers must report receipt of NEWKEYS and successful public-key
authentication for a positive result. A timeout or disconnect alone
cannot pass a refusal check.

The compatibility row selected C from the common offer on the first
connection. There was no reconnection or silent change of policy. The
incompatible row reported no matching key exchange method. Changing only
the host pin from the required case produced a host key verification
failure despite H selection. Changing only the authorized user key instead
completed the transport exchange, then the server refused the offered
public key and the client reported permission denied.

## Decision boundary

For an [administration comparison](networks.md) requiring H, count the
compatible C session as a failure of that requirement even though user
authentication passed. Check the exchange, the independently verified host
identity and the authorized user credential separately. The [protocol
comparison](properties.md) treats Ed25519 signatures separately from
hybrid establishment. The [hypothetical evidence correction](../evidence/revisions.md)
does not change these recorded observations.

The same process staged both trust lists. No independent identity ceremony,
remote deployment, application authorization, transfer of the I2.2
workload, unattended restart or recovery from compromise was measured.
These observations demonstrate local interoperability only.
