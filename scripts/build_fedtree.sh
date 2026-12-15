#!/bin/bash
set -eu
if [ ! -d data/FedTree ]; then
  git clone https://github.com/Xtra-Computing/FedTree.git data/FedTree
  git -C data/FedTree checkout ba4ea5eb4a75742a8b1bc986868e3d310260dc97
  git -C data/FedTree submodule update --init thrust
fi
cd data/FedTree
test "$(git rev-parse HEAD)" = ba4ea5eb4a75742a8b1bc986868e3d310260dc97
python3 ../../scripts/instrument.py
prefix=$(brew --prefix)
omp=$(brew --prefix libomp)
cmake -S . -B build -DCMAKE_CXX_FLAGS=-D_VSTD=std -DDISTRIBUTED=OFF -DNTL_PATH="$prefix" -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
 -DOpenMP_C_FLAGS="-Xpreprocessor -fopenmp -I$omp/include" -DOpenMP_CXX_FLAGS="-Xpreprocessor -fopenmp -I$omp/include" \
 -DOpenMP_C_LIB_NAMES=omp -DOpenMP_CXX_LIB_NAMES=omp -DOpenMP_omp_LIBRARY="$omp/lib/libomp.dylib"
cmake --build build --target FedTree-train -j 4
