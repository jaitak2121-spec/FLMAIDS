#!/bin/bash
set -eu
prefix=$(brew --prefix openssl@3)
mkdir -p results/security
cc -std=c11 -Wall -Werror -O2 -dynamiclib scripts/secure_tls.c -I"$prefix/include" -L"$prefix/lib" -lssl -lcrypto -o results/security/tls.dylib
