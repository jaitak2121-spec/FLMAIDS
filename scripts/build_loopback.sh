#!/bin/bash
set -eu
prefix=$(brew --prefix openssl@3)
mkdir -p results/validation
c++ -std=c++17 -O2 scripts/loopback.cpp -I"$prefix/include" -L"$prefix/lib" -lssl -lcrypto -o results/validation/loopback
