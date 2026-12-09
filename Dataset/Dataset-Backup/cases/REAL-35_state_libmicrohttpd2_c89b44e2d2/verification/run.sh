set -u
cd /mnt/d/fuzz-work/wz
COMMON="-DHAVE_CONFIG_H -Drestrict=__restrict__ -I mhd2_mp1/src/incl_priv -I mhd2_mp1/src/incl_priv/config -I mhd2_mp1/src/include"
echo "### env"; clang++ --version | head -2
echo "### [A] M^1 = 9f8d567 (dbda6df^, 2025-12-24 之前) —— 期望 PASS"
clang++ -std=c++17 -fsyntax-only $COMMON -I mhd2_tmo/src/mhd2 tmo/probe.cc > tmo/a.err 2>&1; echo "rc=$?"
grep -E "error:" tmo/a.err | head -4
echo "### [B] M = dbda6df (2025-12-24, 超时数据搬进 mhd_ConnTimeoutData) —— 期望 FAIL"
clang++ -std=c++17 -fsyntax-only $COMMON -I mhd2/src/mhd2 tmo/probe.cc > tmo/b.err 2>&1; echo "rc=$?"
grep -E "error:" tmo/b.err | head -4
echo "### [C] 函数改名：mhd_stream_is_timeout_expired -> mhd_conn_is_timeout_expired"
grep -rn "mhd_stream_is_timeout_expired" mhd2_tmo/src/mhd2/*.h 2>/dev/null | head -3
echo "   --- M 之后 ---"
grep -rn "mhd_conn_is_timeout_expired" mhd2/src/mhd2/*.h 2>/dev/null | head -3
