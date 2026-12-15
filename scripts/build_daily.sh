#!/bin/bash
# Preserve the original CLI, add a local scoring target in the ignored checkout.
set -eu
bash scripts/build_fedtree.sh
cd data/FedTree
if ! grep -q 'DailyScore' src/FedTree/CMakeLists.txt; then
cat >> src/FedTree/CMakeLists.txt <<'EOF'

add_executable(DailyScore "${PROJECT_SOURCE_DIR}/../../scripts/daily_score.cpp")
target_link_libraries(DailyScore FedTree)
EOF
fi
cmake -S . -B build
cmake --build build --target DailyScore -j 3
