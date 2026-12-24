"""OpenSSL policy binding. No fallback on connection or verification failure."""

import os
import socket
import struct
from functools import lru_cache
from time import perf_counter, thread_time_ns

from cffi import FFI

from src.security.base import SUITES, Stream

ffi = FFI()
ffi.cdef("""
typedef ... SSL_CTX;
typedef ... SSL;
SSL_CTX *configure(const char*,const char*,const char*,const char*,const char*,const char*);
typedef ... SSL_SESSION;
int tickets(SSL_CTX*,const unsigned char*);
SSL_SESSION *snapshot(SSL*);
void SSL_SESSION_free(SSL_SESSION*);
int SSL_session_reused(SSL*);
SSL *connect_peer(SSL_CTX*,int,int,const char*,const char*,const char*,const char*,SSL_SESSION*,int);
unsigned long long volume(SSL*);
int SSL_read(SSL*,void*,int);
int SSL_write(SSL*,const void*,int);
void SSL_free(SSL*);
void SSL_CTX_free(SSL_CTX*);
""")


@lru_cache
def library():
    return ffi.dlopen("results/security/tls.dylib")


class Context:
    def __init__(self, root, name, identity, anchor="ca", resume=False):
        self.resume = resume
        self.ticket = ffi.NULL
        self.name = name
        self.spec = tuple(item.encode() for item in SUITES[name])
        if name == "S0":
            return
        lib = library()
        folder = root / SUITES[name][2]
        c = lib.configure(
            *(
                bytes(folder / path)
                for path in (identity + ".crt", identity + ".key", anchor + ".crt")
            ),
            *self.spec,
        )
        if c == ffi.NULL:
            raise ConnectionError("Cannot configure " + name)
        self.handle = ffi.gc(c, lib.SSL_CTX_free)
        if resume and not lib.tickets(c, os.urandom(16)):
            raise ConnectionError("Ticket setup")

    def open(self, sock, run, site, server, start=1):
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        for flag in (socket.SO_RCVTIMEO, socket.SO_SNDTIMEO):
            sock.setsockopt(socket.SOL_SOCKET, flag, struct.pack("ll", 30, 0))
        if self.name == "S0":
            return Stream(sock, run, site, server, start)
        return Secure(sock, run, site, server, start, self)


class Secure(Stream):
    def __init__(self, sock, run, site, server, start, context):
        super().__init__(sock, run, site, server, start)
        lib = self.lib = library()
        peer = f"client{site}.local" if server else "server.local"
        sig = context.spec[2]
        kind = {b"mldsa65": b"ML-DSA-65", b"mldsa87": b"ML-DSA-87"}.get(sig, b"EC")
        t = perf_counter()
        s = lib.connect_peer(
            context.handle,
            sock.fileno(),
            server,
            peer.encode(),
            *context.spec[:2],
            kind,
            context.ticket,
            int(context.resume and start > 1),
        )
        if s == ffi.NULL:
            sock.close()
            raise ConnectionError(
                "TLS negotiation or certificate validation failed for " + peer
            )
        self.write_ns = self.read_ns = 0
        self.session = ffi.gc(s, lib.SSL_free)
        self.context = context
        self.reused = bool(lib.SSL_session_reused(s))
        self.handshake = perf_counter() - t

    def write(self, data):
        start = thread_time_ns()
        if self.lib.SSL_write(self.session, data, len(data)) != len(data):
            raise ConnectionError("TLS write failed")

        self.write_ns += thread_time_ns() - start

    def read(self, n):
        buf = ffi.new("char[]", min(n, 16384))
        start = thread_time_ns()
        size = self.lib.SSL_read(self.session, buf, min(n, 16384))
        self.read_ns += thread_time_ns() - start
        if size <= 0:
            raise ConnectionError("TLS read failed")
        return ffi.buffer(buf, size)[:]

    def close(self):
        self.count = self.lib.volume(self.session)
        if self.context.resume and not self.server:
            saved = self.lib.snapshot(self.session)
            if saved == ffi.NULL:
                raise ConnectionError("No resumable TLS 1.3 ticket")
            self.context.ticket = ffi.gc(saved, self.lib.SSL_SESSION_free)
        ffi.release(self.session)
        super().close()
