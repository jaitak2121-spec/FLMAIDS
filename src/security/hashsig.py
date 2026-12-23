"""Standalone SLH-DSA using the OpenSSL EVP provider."""

from cffi import FFI

ffi = FFI()
ffi.cdef("""
typedef ... EVP_PKEY;
typedef ... EVP_MD_CTX;
EVP_PKEY *EVP_PKEY_Q_keygen(void *,const char *,const char *,...);
EVP_PKEY *EVP_PKEY_new_raw_public_key_ex(void*,const char*,const char*,const unsigned char*,size_t);
int EVP_PKEY_get_raw_public_key(const EVP_PKEY*,unsigned char*,size_t*);
void EVP_PKEY_free(EVP_PKEY*);
EVP_MD_CTX *EVP_MD_CTX_new(void);
void EVP_MD_CTX_free(EVP_MD_CTX*);
int EVP_DigestSignInit(EVP_MD_CTX*,void*,void*,void*,EVP_PKEY*);
int EVP_DigestVerifyInit(EVP_MD_CTX*,void*,void*,void*,EVP_PKEY*);
int EVP_DigestSign(EVP_MD_CTX*,unsigned char*,size_t*,const unsigned char*,size_t);
int EVP_DigestVerify(EVP_MD_CTX*,const unsigned char*,size_t,const unsigned char*,size_t);
""")
lib = ffi.dlopen("/opt/homebrew/opt/openssl@3/lib/libcrypto.3.dylib")
scheme = b"SLH-DSA-SHA2-192f"
null = ffi.NULL


def require(ok):
    if not ok:
        raise RuntimeError("SLH-DSA provider operation failed")


def generate():
    key = lib.EVP_PKEY_Q_keygen(null, null, scheme)
    require(key != null)
    return ffi.gc(key, lib.EVP_PKEY_free)


def public(key):
    data = ffi.new("unsigned char[128]")
    n = ffi.new("size_t *", 128)
    require(lib.EVP_PKEY_get_raw_public_key(key, data, n) == 1)
    peer = lib.EVP_PKEY_new_raw_public_key_ex(null, scheme, null, data, n[0])
    require(peer != null)
    return ffi.gc(peer, lib.EVP_PKEY_free), n[0]


def sign(key, data):
    ctx = ffi.gc(lib.EVP_MD_CTX_new(), lib.EVP_MD_CTX_free)
    require(lib.EVP_DigestSignInit(ctx, null, null, null, key) == 1)
    n = ffi.new("size_t *")
    require(lib.EVP_DigestSign(ctx, null, n, data, len(data)) == 1)
    sig = ffi.new("unsigned char[]", n[0])
    require(lib.EVP_DigestSign(ctx, sig, n, data, len(data)) == 1)
    return ffi.buffer(sig, n[0])[:]


def verify(pub, sig, data):
    ctx = ffi.gc(lib.EVP_MD_CTX_new(), lib.EVP_MD_CTX_free)
    require(lib.EVP_DigestVerifyInit(ctx, null, null, null, pub) == 1)
    if lib.EVP_DigestVerify(ctx, sig, len(sig), data, len(data)) != 1:
        raise ValueError("Signature verification failed")
