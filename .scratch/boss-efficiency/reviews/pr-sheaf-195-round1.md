# PR sheaf#195, round 1 (Opus fallback, fresh agent), head 8d03fbc

Codex was out until 23:38: the Codex follow-up is owed. Verdict: **GO on 8d03fbc**. Reviewer ran `tests/test_hub_lifecycle.py`: 31 passed, 1 skipped; edited nothing.

## Citations
- VERIFIED `/usr/include/asm-generic/siginfo.h:174-185`: SI_USER 0, SI_KERNEL 0x80, SI_QUEUE -1, SI_TIMER..SI_SIGIO -2..-5, SI_TKILL -6, SI_DETHREAD -7, SI_ASYNCNL -60 (glibc bits/siginfo-consts.h the same).
- VERIFIED kernel/signal.c (torvalds master): SEND_SIG_NOINFO gives SI_USER, SEND_SIG_PRIV gives SI_KERNEL, kill_pgrp passes the special info, prepare_kill_siginfo sets SI_TKILL for a thread target and SI_USER otherwise, do_rt_sigqueueinfo rejects only kernel-reserved codes for another process.
- VERIFIED CPython 3.14 Modules/signalmodule.c: after EINTR past the deadline the loop breaks and calls fill_siginfo on an unfilled `si`.
- VERIFIED FreeBSD sys/sys/signal.h: SI_USER 0x10001 (differs from Linux).
- NOT FOUND (not opened): drivers/tty/n_tty.c isig(); Ctrl-C giving SI_KERNEL is measured here (pty, 128), not read from source.

## Findings (all Low, none blocks)
1. A real stop sent with `rt_sigqueueinfo` and a custom negative si_code outside -1..-6 (-7, -60, others) is now logged and ignored; before it stopped. No ordinary sender does this. A fix of "si_code <= 0" would let the seen 3.14 garbage (negative) through, so the narrow set stays.
2. Linux si_code values are used where `BLOCKS` is a capability test; on FreeBSD (unsupported, SPEC 14.2) every kill reads 0x10001 and would be dropped. macOS has no sigtimedwait.
3. Garbage can still pass if it equals an allowed code; every value that passes now also passed before, so the hole only narrows. A stale earlier real siginfo in the frame slot could replay after a delivered signal that did not end the hub.
4. The real-senders test uses `sender.SI_*`, so a wrong constant would pass its own test. (The literals are in the test ids and the PR table.)
5. Nit: the comment says tgkill and pidfd_send_signal give SI_USER; the kernel gives SI_TKILL for a thread-scoped send. Both are accepted.

## Disposition
No production change after this GO: findings 1-5 are not applied, because a comment or constant edit would need another round on a new head. They are open as follow-up (suggested: one ticket, "sender.py: platform gate and literals in the twin test").
