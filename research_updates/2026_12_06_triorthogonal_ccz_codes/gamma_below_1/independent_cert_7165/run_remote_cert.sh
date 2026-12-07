#!/usr/bin/env bash
set -euo pipefail

exec > >(tee /tmp/remote_cert.log) 2>&1

echo "=== ENVIRONMENT ==="
uname -a
lscpu | grep -E "Model name|CPU\(s\)|Thread|Core" || true
free -h

echo "=== INSTALLING GCC ==="
if ! command -v gcc >/dev/null 2>&1; then
    sudo apt-get update -qq
    sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq gcc
fi
gcc --version | head -n 1

echo "=== COMPILING VERIFIERS (-O3 -march=native -fopenmp -Wall -Wextra -Werror) ==="
gcc -O3 -march=native -fopenmp -Wall -Wextra -Werror -o /tmp/verify_d7_exhaustive /tmp/verify_d7_exhaustive.c
gcc -O3 -march=native -fopenmp -Wall -Wextra -Werror -o /tmp/enumerate_5flats_a7 /tmp/enumerate_5flats_a7.c

echo "=== 1. SANITY CROSS-CHECK: 5-FLAT CENSUS ON BASE 75-ORBIT (k=975) ==="
/tmp/enumerate_5flats_a7 /tmp/gamma_975.txt --min5 21 --json /tmp/flats_975.json

echo "=== 2. EXHAUSTIVE 5-FLAT + KT-WT48 CENSUS ON [[7165, 1027, 7]] (k=1027) ==="
/tmp/enumerate_5flats_a7 /tmp/gamma_1027.txt --min5 21 --json /tmp/flats_1027.json

echo "=== 3. 100% EXHAUSTIVE LOSSLESS 66-BIT d>=7 + Z8 + WT<=5 PROOF ==="
/tmp/verify_d7_exhaustive /tmp/exact_gs_66.bin /tmp/exact_gl_gs.bin --shards 1 --json /tmp/verify_d7_result.json

echo "=== ALL REMOTE CERTIFICATIONS PASSED ==="
