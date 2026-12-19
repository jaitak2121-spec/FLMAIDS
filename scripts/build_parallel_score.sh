#!/bin/bash
# Score only the 120- and 40-tree prefixes of the local FedTree control.
set -eu
base="$PWD/data/FedTree"
dest="$PWD/results/parallel_bagging"
mkdir -p "$dest"
sed '/SyncArray<float_type> margins;/i\
        if (ensemble.trees.size()!=120 \&\& ensemble.trees.size()!=40) { ensemble.trees.pop_back(); continue; }
' scripts/daily_score.cpp > "$dest/paired_score.cpp"
prefix=$(brew --prefix)
omp=$(brew --prefix libomp)
/usr/bin/c++ -std=gnu++11 -O3 -DNDEBUG -D_VSTD=std -Xpreprocessor -fopenmp \
 -DELPP_FEATURE_PERFORMANCE_TRACKING -DELPP_NO_LOG_TO_FILE -DELPP_STL_LOGGING -DELPP_THREAD_SAFE \
 -DTHRUST_DEVICE_SYSTEM=THRUST_DEVICE_SYSTEM_OMP -DTHRUST_HOST_SYSTEM=THRUST_HOST_SYSTEM_CPP \
 -I"$prefix/include" -I"$base/include" -I"$base/build" -I"$base/thrust" -I"$omp/include" \
 "$dest/paired_score.cpp" -o "$dest/PairedScore" -Wl,-rpath,"$base/build/lib" \
 "$base/build/lib/libFedTree.dylib" "$prefix/lib/libntl.dylib" "$omp/lib/libomp.dylib"
