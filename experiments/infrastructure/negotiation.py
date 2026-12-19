"""I3.1 opt-in, local OpenSSH interoperability fixture. Run as an ordinary user."""
from contextlib import contextmanager
import os
from pathlib import Path
import socket
import subprocess as sp
from tempfile import TemporaryDirectory

SSH, SSHD = '/usr/bin/ssh', '/usr/sbin/sshd'
HYBRID, CLASSIC = 'mlkem768x25519-sha256', 'curve25519-sha256'
BOTH = HYBRID + ',' + CLASSIC
ENV = {'PATH': '/usr/bin:/bin', 'LC_ALL': 'C'}


@contextmanager
def child(cmd, stream=sp.DEVNULL):
    with sp.Popen(cmd, env=ENV, stdin=stream, stdout=stream, stderr=sp.PIPE,
                  text=True, errors='replace') as proc:
        try:
            yield proc
        finally:
            if proc.poll() is None:
                proc.kill()


def exchange(root, client_list, server_list, pin, authorized):
    (root / 'known').write_text('fixture ' + (root / pin).read_text())
    settings = dict(HostKey=root / 'host', AuthorizedKeysFile=root / authorized,
                    KexAlgorithms=server_list, LogLevel='DEBUG1', PidFile='none',
                    AuthenticationMethods='publickey', PasswordAuthentication='no',
                    KbdInteractiveAuthentication='no', UsePAM='no', UseDNS='no',
                    PermitUserRC='no', PermitRootLogin='no', MaxSessions=0,
                    PermitTTY='no', DisableForwarding='yes')
    config = root / 'server.conf'
    config.write_text(''.join(f'{key} {value}\n' for key, value in settings.items()))
    options = dict(IdentityAgent='none', IdentitiesOnly='yes', PreferredAuthentications='publickey',
                   BatchMode='yes', UserKnownHostsFile=root / 'known', GlobalKnownHostsFile='/dev/null',
                   HostKeyAlias='fixture', StrictHostKeyChecking='yes', UpdateHostKeys='no',
                   ConnectTimeout=4, KexAlgorithms=client_list)
    with socket.socket() as listener:
        listener.bind(('127.0.0.1', 0))
        listener.listen(1)
        listener.settimeout(5)
        port = str(listener.getsockname()[1])
        cmd = [SSH, '-vNT', '-F', '/dev/null', '-i', root / 'user', '-p', port,
               *(f'-o{k}={v}' for k, v in options.items()), '127.0.0.1']
        with child(cmd) as client:
            conn, addr = listener.accept()
            listener.close()
            with conn:
                if addr[0] != '127.0.0.1':
                    raise RuntimeError('unexpected peer')
                with child([SSHD, '-i', '-e', '-f', config], conn) as server:
                    conn.close()
                    try:
                        c = client.communicate(timeout=3)[1]
                    except sp.TimeoutExpired:
                        client.terminate()
                        c = client.communicate(timeout=3)[1]
                    s = server.communicate(timeout=5)[1]
    return c, s


def selection(log, field):
    prefix = f'debug1: kex: {field}: '
    return [line[len(prefix):].removesuffix(' [preauth]')
            for line in log.splitlines() if line.startswith(prefix)]


def trial(root, label, client_list, server_list, expected, failure=None):
    pin = 'other.pub' if failure == 'host' else 'host.pub'
    authorized = 'other.pub' if failure == 'user' else 'user.pub'
    c, s = exchange(root, client_list, server_list, pin, authorized)
    logs = (c, s)
    selected = [selection(log, 'algorithm') for log in logs]
    signature = [selection(log, 'host key algorithm') for log in logs]
    pinned = 'is known and matches the ED25519 host key' in c
    installed = all('SSH2_MSG_NEWKEYS received' in log for log in logs)
    accepted = ('using "publickey"' in c, 'Accepted publickey for ' in s)
    refused = {'kex': 'no matching key exchange method found' in c,
               'host': 'Host key verification failed' in c and 'IDENTIFICATION HAS CHANGED' in c,
               'user': 'Permission denied (publickey)' in c and 'Failed publickey for ' in s}
    if (selected != [[expected or '(no match)']] * 2
            or signature != ([['ssh-ed25519']] * 2 if expected else [[], []])
            or pinned != (failure in (None, 'user')) or installed != pinned
            or accepted != (failure is None,) * 2
            or (failure is not None and not refused[failure])):
        raise RuntimeError(f'{label} did not reproduce the required negotiation and authentication stages')
    print(label, selected[0][0], 'host-pin', pinned, 'both-newkeys', installed,
          'user-auth', accepted[0], 'refusal', failure or 'none')


def main():
    if os.geteuid() == 0:
        raise SystemExit('run as an ordinary user')
    for exe in (SSH, SSHD):
        version = sp.check_output([exe, '-V'], env=ENV, text=True, stderr=sp.STDOUT)
        print(exe, version.strip())
    with TemporaryDirectory(prefix='otp-i31-', dir='/tmp') as tmp:
        root = Path(tmp)
        for name in ('host', 'user', 'other'):
            sp.run(['/usr/bin/ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-C', 'fixture',
                    '-f', root / name], env=ENV, check=True, timeout=10)
        trial(root, 'hybrid', BOTH, BOTH, HYBRID)
        trial(root, 'required', HYBRID, BOTH, HYBRID)
        trial(root, 'compatible', BOTH, CLASSIC, CLASSIC)
        trial(root, 'strict', HYBRID, CLASSIC, None, 'kex')
        trial(root, 'different-pin', HYBRID, BOTH, HYBRID, 'host')
        trial(root, 'unauthorized', HYBRID, BOTH, HYBRID, 'user')


if __name__ == '__main__':
    main()
