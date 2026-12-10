set -u
cd /mnt/d/fuzz-work/wz
INC="-DHAVE_CONFIG_H -Drestrict=__restrict__ -I mhd2_mp1/src/incl_priv -I mhd2_mp1/src/incl_priv/config -I mhd2_mp1/src/mhd2 -I mhd2_mp1/src/include"
echo "### env"; clang++ --version | head -2
echo "### M^1 = a0d3319 (2025-12-29)，H(2025-12-30) 之前最后一次 src/ 变更"
echo
echo "### [A] M^1 的 mhd_send.h —— 期望 FAIL"
clang++ -std=c++17 -fsyntax-only $INC mhd2probe/probe.cc > mhd2probe/a.err 2>&1; echo "rc=$?"
grep -E "error:" mhd2probe/a.err | head -6
echo
echo "### [B] 4c39a98^ 的 mhd_send.h（声明仍在）—— 期望 PASS"
clang++ -std=c++17 -fsyntax-only -I mhd2probe/old $INC mhd2probe/probe.cc > mhd2probe/b.err 2>&1; echo "rc=$?"
grep -E "error:" mhd2probe/b.err | head -6
