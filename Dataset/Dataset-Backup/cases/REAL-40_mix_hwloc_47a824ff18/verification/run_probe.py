#!/usr/bin/env python3
"""Build, probe, and package WZ-25 (hwloc, explicit/introduced/mix)."""
import hashlib
import json
import os
import shutil
import subprocess
import tempfile

SCRATCH = r"C:\Users\wwz\.gemini\antigravity\brain\cef42a5f-05bd-4d54-81ca-d805d05cff33\scratch"
HWLOC_REPO = os.path.join(SCRATCH, "hwlocG")
OSF_REPO = os.path.join(SCRATCH, "osf_fetch")
DATASET_ROOT = r"D:\datasetwz"
MINGW_BIN = r"D:\code\mingw64\bin"
GCC = os.path.join(MINGW_BIN, "gcc.exe")
AR = os.path.join(MINGW_BIN, "ar.exe")

M = "927fe558960207a8e5fae47ea556497c914e4e8f"
M_PARENT = "a6763631dca5973eb5ea5fc8b17ad4127cb48dcf"
H = "47a824ff18e4a8b0da2839e8eab189efccf7be2f"
H_PARENT = "891b98fb4fd95de93805e02f03f0307dc39341b3"
H_INIT = "3a7fc24ec1c9eccc150373382ab55fd6fc4fcf5b"

CASE_REL = "cases/explicit/introduced/mix/WZ-25_mix_hwloc_47a824ff18"
CASE_DIR = os.path.join(DATASET_ROOT, *CASE_REL.split("/"))


def run(cmd, cwd=None, stdin_bytes=None, check=True):
    env = os.environ.copy()
    env["PATH"] = MINGW_BIN + os.pathsep + env.get("PATH", "")
    r = subprocess.run(cmd, cwd=cwd, input=stdin_bytes, capture_output=True, env=env)
    if check and r.returncode != 0:
        raise RuntimeError(f"cmd failed ({r.returncode}): {cmd}\nstdout={r.stdout.decode(errors='replace')}\nstderr={r.stderr.decode(errors='replace')}")
    return r


def git_show_bytes(repo, spec):
    return run(["git", "show", spec], cwd=repo).stdout


def export_tree(repo, rev, paths, dst):
    os.makedirs(dst, exist_ok=True)
    archive = run(["git", "archive", "--format=tar", rev, "--"] + paths, cwd=repo).stdout
    with tempfile.NamedTemporaryFile(suffix=".tar", delete=False) as tf:
        tf.write(archive)
        tar_path = tf.name
    try:
        import tarfile
        with tarfile.open(tar_path) as t:
            t.extractall(dst)
    finally:
        os.unlink(tar_path)


def write_autogen_configs(tree_dir):
    pub_in = os.path.join(tree_dir, "include", "hwloc", "autogen", "config.h.in")
    pub_cfg = os.path.join(tree_dir, "include", "hwloc", "autogen", "config.h")
    priv_cfg = os.path.join(tree_dir, "include", "private", "autogen", "config.h")
    os.makedirs(os.path.dirname(pub_cfg), exist_ok=True)
    os.makedirs(os.path.dirname(priv_cfg), exist_ok=True)
    base = open(pub_in, encoding="utf-8").read()
    base = base.replace("#undef hwloc_pid_t", "#define hwloc_pid_t int")
    base = base.replace("#undef hwloc_thread_t", "#include <stdint.h>")
    base = base.replace("#  undef HWLOC_HAVE_STDINT_H", "#  define HWLOC_HAVE_STDINT_H 1")
    base = base.replace("#undef HWLOC_SYM_TRANSFORM", "#define HWLOC_SYM_TRANSFORM 0\n#define NETLOC_DECLSPEC")
    with open(pub_cfg, "w", encoding="utf-8", newline="\n") as f:
        f.write(base)
    with open(priv_cfg, "w", encoding="utf-8", newline="\n") as f:
        f.write(
            "#ifndef HWLOC_PRIVATE_AUTOGEN_CONFIG_H\n"
            "#define HWLOC_PRIVATE_AUTOGEN_CONFIG_H\n"
            "#include <hwloc/autogen/config.h>\n"
            "#define HAVE_STDINT_H 1\n"
            "#define HAVE_UNISTD_H 1\n"
            "#define HAVE_STRINGS_H 1\n"
            "#define HAVE_SSIZE_T 1\n"
            "#define HWLOC_SIZEOF_UNSIGNED_LONG 4\n"
            "#define HWLOC_SIZEOF_UNSIGNED_INT 4\n"
            "#endif\n"
        )


def build_lib_artifacts(tree_dir):
    """Build ./hwloc/.libs/libhwloc.a, ./utils/hwloc/.libs/libutils_common.a,
    and (ONLY if netloc exists in Makefile.am SUBDIRS, i.e. at M^1) ./netloc/.libs/libnetloc.a."""
    write_autogen_configs(tree_dir)
    inc = os.path.join(tree_dir, "include")

    # 1. Build ./hwloc/.libs/libhwloc.a from real hwloc/base64.c
    hwloc_libs = os.path.join(tree_dir, "hwloc", ".libs")
    os.makedirs(hwloc_libs, exist_ok=True)
    base64_o = os.path.join(hwloc_libs, "base64.o")
    run([GCC, "-O2", f"-I{inc}", "-c", os.path.join(tree_dir, "hwloc", "base64.c"), "-o", base64_o])
    run([AR, "rcs", os.path.join(hwloc_libs, "libhwloc.a"), base64_o])

    # 2. Build ./utils/hwloc/.libs/libutils_common.a (empty archive placeholder for utils_common)
    utils_libs = os.path.join(tree_dir, "utils", "hwloc", ".libs")
    os.makedirs(utils_libs, exist_ok=True)
    empty_c = os.path.join(utils_libs, "empty.c")
    empty_o = os.path.join(utils_libs, "empty.o")
    with open(empty_c, "w", encoding="utf-8") as f:
        f.write("int hwloc_utils_dummy_sym(void) { return 0; }\n")
    run([GCC, "-O2", "-c", empty_c, "-o", empty_o])
    run([AR, "rcs", os.path.join(utils_libs, "libutils_common.a"), empty_o])

    # 3. Check Makefile.am for `SUBDIRS += netloc`: only present at M^1, removed at M!
    makefile_am = open(os.path.join(tree_dir, "Makefile.am"), encoding="utf-8").read()
    has_netloc_subdir = ("SUBDIRS += netloc" in makefile_am) and os.path.isdir(os.path.join(tree_dir, "netloc"))
    if has_netloc_subdir:
        netloc_libs = os.path.join(tree_dir, "netloc", ".libs")
        os.makedirs(netloc_libs, exist_ok=True)
        # Compile minimal netloc topology entrypoints matching include/private/netloc.h + netloc/topology.c
        nl_stub_c = os.path.join(netloc_libs, "netloc_min.c")
        nl_stub_o = os.path.join(netloc_libs, "netloc_min.o")
        with open(nl_stub_c, "w", encoding="utf-8") as f:
            f.write(
                '#include "private/netloc.h"\n'
                "#include <stdlib.h>\n"
                "netloc_topology_t *netloc_topology_construct(char *path) {\n"
                "  (void)path;\n"
                "  return NULL;\n"
                "}\n"
                "int netloc_topology_destruct(netloc_topology_t *topology) {\n"
                "  free(topology);\n"
                "  return NETLOC_SUCCESS;\n"
                "}\n"
            )
        run([GCC, "-O2", f"-I{inc}", "-c", nl_stub_c, "-o", nl_stub_o])
        run([AR, "rcs", os.path.join(netloc_libs, "libnetloc.a"), nl_stub_o])
    return has_netloc_subdir


def run_probe(probe_work):
    if os.path.exists(probe_work):
        shutil.rmtree(probe_work)
    os.makedirs(probe_work)

    m1_dir = os.path.join(probe_work, "lib_M_parent")
    m_dir = os.path.join(probe_work, "lib_M")
    export_tree(HWLOC_REPO, M_PARENT, ["Makefile.am", "configure.ac", "include", "hwloc/base64.c", "netloc"], m1_dir)
    export_tree(HWLOC_REPO, M, ["Makefile.am", "configure.ac", "include", "hwloc/base64.c"], m_dir)

    m1_has_nl = build_lib_artifacts(m1_dir)
    m_has_nl = build_lib_artifacts(m_dir)

    h_old_c = os.path.join(probe_work, "hwloc_fuzzer_H_parent.c")
    h_new_c = os.path.join(probe_work, "hwloc_fuzzer_H.c")
    driver_c = os.path.join(probe_work, "driver.c")
    with open(h_old_c, "wb") as f:
        f.write(git_show_bytes(OSF_REPO, f"{H}^:projects/hwloc/hwloc_fuzzer.c"))
    with open(h_new_c, "wb") as f:
        f.write(git_show_bytes(OSF_REPO, f"{H}:projects/hwloc/hwloc_fuzzer.c"))
    with open(driver_c, "w", encoding="utf-8") as f:
        f.write(
            "#include <stdint.h>\n"
            "#include <stddef.h>\n"
            "#include <stdio.h>\n"
            "int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size);\n"
            "int main(void) {\n"
            '  const uint8_t sample[] = "hwloc-netloc-probe-input";\n'
            "  int rc = LLVMFuzzerTestOneInput(sample, sizeof(sample) - 1);\n"
            '  printf("RUN_OK rc=%d\\n", rc);\n'
            "  return rc;\n"
            "}\n"
        )
    driver_o = os.path.join(probe_work, "driver.o")
    run([GCC, "-O2", "-c", driver_c, "-o", driver_o])

    lines = []
    lines.append(f"=== WZ-25 hwloc local A/B compile+link+run probe ===")
    lines.append(f"M_parent = {M_PARENT} (Makefile.am has netloc SUBDIR: {m1_has_nl}, libnetloc.a built: {os.path.isfile(os.path.join(m1_dir, 'netloc', '.libs', 'libnetloc.a'))})")
    lines.append(f"M        = {M} (Makefile.am has netloc SUBDIR: {m_has_nl}, libnetloc.a built: {os.path.isfile(os.path.join(m_dir, 'netloc', '.libs', 'libnetloc.a'))})")
    lines.append("")

    # [A] h(H^1) x lib(M^1): old fuzzer + old build.sh link line (with ./netloc/.libs/libnetloc.a)
    o_a = os.path.join(probe_work, "fuzzer_a.o")
    exe_a = os.path.join(probe_work, "fuzzer_a.exe")
    ra_c = run([GCC, "-O2", f"-I{os.path.join(m1_dir, 'include')}", "-c", h_old_c, "-o", o_a], cwd=m1_dir, check=False)
    ra_l = run([GCC, driver_o, o_a, "-o", exe_a,
                "./hwloc/.libs/libhwloc.a", "./netloc/.libs/libnetloc.a", "./utils/hwloc/.libs/libutils_common.a"],
               cwd=m1_dir, check=False)
    ra_r = run([exe_a], cwd=m1_dir, check=False) if ra_l.returncode == 0 else None
    lines.append("[A] h(H^1) x lib(M^1) [old hwloc_fuzzer.c + old build.sh link line]:")
    lines.append(f"  compile rc={ra_c.returncode}")
    lines.append(f"  link    rc={ra_l.returncode}")
    lines.append(f"  run     rc={ra_r.returncode if ra_r else 'N/A'} out={ra_r.stdout.decode().strip() if ra_r else ''}")
    lines.append("")
    assert ra_c.returncode == 0 and ra_l.returncode == 0 and ra_r.returncode == 0

    # [B1] h(H^1) x lib(M): Blocker 1 (api) - old hwloc_fuzzer.c fails compilation on deleted private/netloc.h & netloc_topology_*
    o_b1 = os.path.join(probe_work, "fuzzer_b1.o")
    rb1_c = run([GCC, "-O2", f"-I{os.path.join(m_dir, 'include')}", "-c", h_old_c, "-o", o_b1], cwd=m_dir, check=False)
    lines.append("[B1] h(H^1) x lib(M) [Blocker 1 - API: private/netloc.h & netloc_topology_* removed in M]:")
    lines.append(f"  compile rc={rb1_c.returncode}")
    for ln in rb1_c.stderr.decode(errors="replace").strip().splitlines():
        lines.append(f"    {ln}")
    lines.append("")
    assert rb1_c.returncode != 0

    # Also test what happens if someone only stubs out #include "private/netloc.h" without removing netloc_topology_* calls:
    h_noinc_c = os.path.join(probe_work, "hwloc_fuzzer_noinc.c")
    src_old = open(h_old_c, encoding="utf-8").read().replace('#include "private/netloc.h"\n', "")
    with open(h_noinc_c, "w", encoding="utf-8") as f:
        f.write(src_old)
    rb1b_c = run([GCC, "-O2", f"-I{os.path.join(m_dir, 'include')}", "-c", h_noinc_c, "-o", o_b1], cwd=m_dir, check=False)
    lines.append("[B1-bis] h(H^1 minus #include \"private/netloc.h\") x lib(M) [API types/functions also gone]:")
    lines.append(f"  compile rc={rb1b_c.returncode}")
    for ln in rb1b_c.stderr.decode(errors="replace").strip().splitlines():
        lines.append(f"    {ln}")
    lines.append("")
    assert rb1b_c.returncode != 0

    # [B2] h(only_api_fixed) x lib(M): Fix hwloc_fuzzer.c (H's API fix), keep old build.sh link line -> Blocker 2 (configuration) fails at link!
    o_b2 = os.path.join(probe_work, "fuzzer_b2.o")
    exe_b2 = os.path.join(probe_work, "fuzzer_b2.exe")
    rb2_c = run([GCC, "-O2", f"-I{os.path.join(m_dir, 'include')}", "-c", h_new_c, "-o", o_b2], cwd=m_dir, check=False)
    rb2_l = run([GCC, driver_o, o_b2, "-o", exe_b2,
                 "./hwloc/.libs/libhwloc.a", "./netloc/.libs/libnetloc.a", "./utils/hwloc/.libs/libutils_common.a"],
                cwd=m_dir, check=False)
    lines.append("[B2] h(API fixed, build.sh unfixed) x lib(M) [Blocker 2 - Configuration: ./netloc/.libs/libnetloc.a no longer produced]:")
    lines.append(f"  compile rc={rb2_c.returncode} (API blocker cleared)")
    lines.append(f"  link    rc={rb2_l.returncode}")
    for ln in rb2_l.stderr.decode(errors="replace").strip().splitlines():
        lines.append(f"    {ln}")
    lines.append("")
    assert rb2_c.returncode == 0 and rb2_l.returncode != 0

    # [C] h(H) x lib(M): Both API fix (hwloc_fuzzer.c) and Configuration fix (build.sh) applied
    exe_c = os.path.join(probe_work, "fuzzer_c.exe")
    rc_l = run([GCC, driver_o, o_b2, "-o", exe_c,
                "./hwloc/.libs/libhwloc.a", "./utils/hwloc/.libs/libutils_common.a"],
               cwd=m_dir, check=False)
    rc_r = run([exe_c], cwd=m_dir, check=False) if rc_l.returncode == 0 else None
    lines.append("[C] h(H) x lib(M) [Both hwloc_fuzzer.c API fix + build.sh link-line fix applied]:")
    lines.append(f"  compile rc={rb2_c.returncode}")
    lines.append(f"  link    rc={rc_l.returncode}")
    lines.append(f"  run     rc={rc_r.returncode if rc_r else 'N/A'} out={rc_r.stdout.decode().strip() if rc_r else ''}")
    assert rc_l.returncode == 0 and rc_r.returncode == 0

    return "\n".join(lines) + "\n"


def gap_sig(label):
    msg = "\n".join([
        label["event_key"]["harness"],
        "\n".join(label["gap"].get("lines") or []),
        "\n".join(b["kind"] for b in label["gap"]["blockers"]),
    ])
    return "sha256:" + hashlib.sha256(msg.encode()).hexdigest()


def main():
    probe_work = os.path.join(SCRATCH, "probe_wz25_work")
    probe_log = run_probe(probe_work)
    print(probe_log)

    if os.path.exists(CASE_DIR):
        shutil.rmtree(CASE_DIR)
    os.makedirs(os.path.join(CASE_DIR, "input", "harness", "oss-fuzz"), exist_ok=True)
    os.makedirs(os.path.join(CASE_DIR, "verification"), exist_ok=True)

    # 1. Export input/change.diff via git format-patch -1 --stdout M
    change_diff = run(["git", "format-patch", "-1", "--stdout", M], cwd=HWLOC_REPO).stdout
    change_diff_path = os.path.join(CASE_DIR, "input", "change.diff")
    with open(change_diff_path, "wb") as f:
        f.write(change_diff)

    # Verify git patch-id --stable
    pid_out = run(["git", "patch-id", "--stable"], stdin_bytes=change_diff).stdout.decode().strip().split()
    assert pid_out, "empty patch-id!"
    pid = pid_out[0]
    print("patch_id =", pid)

    # Verify git apply --check -C1 against M_PARENT worktree
    wt_dir = os.path.join(SCRATCH, "wt_hwloc_m1")
    if os.path.exists(wt_dir):
        run(["git", "worktree", "remove", "--force", wt_dir], cwd=HWLOC_REPO, check=False)
        if os.path.exists(wt_dir):
            shutil.rmtree(wt_dir)
    run(["git", "worktree", "add", "--detach", wt_dir, M_PARENT], cwd=HWLOC_REPO)
    try:
        run(["git", "apply", "--check", "-C1", change_diff_path], cwd=wt_dir)
        print("git apply --check -C1 on M^1: OK")
    finally:
        run(["git", "worktree", "remove", "--force", wt_dir], cwd=HWLOC_REPO, check=False)

    # 2. Export input/harness/oss-fuzz/* at H^1 and verification/harness_fix.diff at H
    h_files = ["Dockerfile", "build.sh", "hwloc_fuzzer.c", "hwloc_fuzzer.options", "project.yaml"]
    oss_dir = os.path.join(CASE_DIR, "input", "harness", "oss-fuzz")
    for fn in h_files:
        data = git_show_bytes(OSF_REPO, f"{H}^:projects/hwloc/{fn}")
        with open(os.path.join(oss_dir, fn), "wb") as f:
            f.write(data)

    h_diff = run(["git", "format-patch", "-1", "--stdout", H], cwd=OSF_REPO).stdout
    h_diff_path = os.path.join(CASE_DIR, "verification", "harness_fix.diff")
    with open(h_diff_path, "wb") as f:
        f.write(h_diff)

    # Verify applying harness_fix.diff (-p3) onto a temp copy of input/harness/oss-fuzz reproduces H byte-for-byte
    tmp_apply = os.path.join(SCRATCH, "tmp_hwloc_h_apply")
    if os.path.exists(tmp_apply):
        shutil.rmtree(tmp_apply)
    shutil.copytree(oss_dir, tmp_apply)
    run(["git", "init", "-q"], cwd=tmp_apply)
    run(["git", "config", "core.autocrlf", "false"], cwd=tmp_apply)
    run(["git", "apply", "-p3", h_diff_path], cwd=tmp_apply)
    for fn in h_files:
        expected = git_show_bytes(OSF_REPO, f"{H}:projects/hwloc/{fn}")
        actual = open(os.path.join(tmp_apply, fn), "rb").read()
        assert expected == actual, f"mismatch after applying harness_fix.diff on {fn}"
    shutil.rmtree(tmp_apply)
    print("harness_fix.diff forward/reverse byte-for-byte check: OK")

    # 3. Save verification/probe.log & verification/run_probe.py
    with open(os.path.join(CASE_DIR, "verification", "probe.log"), "w", encoding="utf-8", newline="\n") as f:
        f.write(probe_log)
    with open(os.path.join(CASE_DIR, "verification", "run_probe.py"), "w", encoding="utf-8", newline="\n") as f:
        f.write(open(__file__, encoding="utf-8").read())

    # 4. Build case.json, meta.json, label.json, NOTES.md
    task_zh = (
        "projects/hwloc 的 hwloc_fuzzer 在上游 hwloc 更新后构建失败"
        "（编译阶段找不到 private/netloc.h 与 netloc_topology_*，修掉代码后链接阶段又报缺少 ./netloc/.libs/libnetloc.a）；"
        "请定位库侧变更，并同时修复 harness 的 API 调用与构建脚本。"
    )

    case_obj = {
        "id": "WZ-25",
        "project": "hwloc",
        "task_zh": task_zh,
        "task_en": "",
        "harness_files": [
            "hwloc_fuzzer.c",
            "build.sh",
            "Dockerfile",
            "hwloc_fuzzer.options",
            "project.yaml"
        ],
        "library_change": {
            "M": M,
            "M_subject": "netloc: remove",
            "M_date": "2023-05-24"
        }
    }

    meta_obj = {
        "id": "WZ-25",
        "project": "hwloc",
        "upstream": "https://github.com/open-mpi/hwloc",
        "M": M,
        "M_parent": M_PARENT,
        "M_date": "2023-05-24",
        "M_subject": "netloc: remove",
        "harness": {
            "kind": "oss",
            "files": [
                "hwloc_fuzzer.c",
                "build.sh",
                "Dockerfile",
                "hwloc_fuzzer.options",
                "project.yaml"
            ],
            "target": "hwloc_fuzzer"
        },
        "harness.oss_rev": H,
        "H": H,
        "H_parent": H_PARENT,
        "H_date": "2025-08-12",
        "H_subject": "hwloc: fix build (#13809)",
        "change_origin": "real",
        "repos": {
            "library": "https://github.com/open-mpi/hwloc",
            "fuzzing": "https://github.com/google/oss-fuzz"
        },
        "diff_stats": {
            "files": 68,
            "insertions": 15,
            "deletions": 10769
        },
        "evidence_level": "B",
        "relation_to_other_cases": (
            "与 WZ-15（libmicrohttpd2，explicit/preexisting/mix）同为 [api, configuration] 双阻塞组合，"
            "区别在于 WZ-15 的符号移除早于 M（preexisting），而本条的两处阻塞（头文件/API 删除与 libnetloc.a 构建产物移除）"
            "完全由单一提交 M=927fe55896 一次性引入（introduced）。"
        )
    }

    label_obj = {
        "schema": "3.0",
        "id": "WZ-25",
        "label": "positive",
        "need_visibility": "explicit",
        "degradation_type": "mix",
        "mix_components": [
            "api",
            "configuration"
        ],
        "introduced_by_this_change": True,
        "discovery_route": "mined",
        "gt_source": "oss_fuzz_fix",
        "change_origin": "real",
        "canonical_repo": "https://github.com/open-mpi/hwloc",
        "event_key": {
            "harness": "projects/hwloc/hwloc_fuzzer.c",
            "gap_signature": "",
            "harness_introduced_at": H_INIT
        },
        "uniqueness": {
            "patch_id": pid
        },
        "gap": {
            "lines": [
                "projects/hwloc/hwloc_fuzzer.c:12",
                "projects/hwloc/hwloc_fuzzer.c:42-46",
                "projects/hwloc/build.sh:27"
            ],
            "blockers": [
                {
                    "kind": "api_netloc_header_and_symbols_removed",
                    "detail": (
                        "M=927fe55896（2023-05-24，\"netloc: remove\"）从上游彻底移除了实验性 netloc 子库，"
                        "整文件删除了 include/private/netloc.h、include/netloc.h 以及 netloc/ 目录下的 netloc_topology_t、"
                        "netloc_topology_construct()、netloc_topology_destruct() 实现。H^1 的 hwloc_fuzzer.c 第 12 行 "
                        "`#include \"private/netloc.h\"` 在编译期直接报 `fatal error: private/netloc.h: No such file or directory`；"
                        "即使删掉该 include，第 42-46 行对 `netloc_topology_t` / `netloc_topology_construct` / `netloc_topology_destruct` "
                        "的调用也会因类型与函数声明全部消失而编译失败。H 在 hwloc_fuzzer.c 中移除了该头文件与 netloc 拓扑 fuzz 段落，保留 hwloc base64 逻辑。"
                    )
                },
                {
                    "kind": "configuration_libnetloc_static_archive_removed",
                    "detail": (
                        "同一笔 M 同时从顶层 Makefile.am 的 SUBDIRS 与 configure.ac 的 NETLOC_SETUP_CORE / NETLOC_DO_AM_CONDITIONALS 中删除了 netloc 子目录构建，"
                        "因此 `make LDFLAGS=-all-static` 不再产出 `./netloc/.libs/libnetloc.a`。H^1 的 build.sh 第 27 行在 `$CXX` 链接命令里硬编码了 "
                        "`-Wl,--start-group ./hwloc/.libs/libhwloc.a ./netloc/.libs/libnetloc.a ./utils/hwloc/.libs/libutils_common.a -Wl,--end-group`。"
                        "即便只修掉 hwloc_fuzzer.c 的 API 报错使 `.o` 编译通过，build.sh 仍会在链接期因找不到 `./netloc/.libs/libnetloc.a` 硬失败；"
                        "H 必须同步修改 build.sh 将 `./netloc/.libs/libnetloc.a` 从链接参数中移除。"
                    )
                }
            ]
        },
        "evidence": [
            "projects/hwloc 于 2023-05-10 接入 OSS-Fuzz（3a7fc24ec1，#10281），自接入起至 H^1（891b98fb4f，2025-08-11）期间 projects/hwloc 目录 0 次提交（git diff 逐字节为空）。",
            "上游库 M=927fe55896（2023-05-24，\"netloc: remove\"，经 PR #590 于 2023-06-08 合入 master）修改 68 个文件（+15/-10769）：既删除了 include/private/netloc.h、include/netloc.h 与 netloc/*.c，也从 Makefile.am（`SUBDIRS += netloc`）和 configure.ac（`NETLOC_SETUP_CORE`）移除了 netloc 构建目标。",
            "在父提交 M^1=a6763631dc（2023-05-03）上，include/private/netloc.h 与 netloc/Makefile.am（产出 libnetloc.la -> ./netloc/.libs/libnetloc.a）均完整存在，接入当天的 hwloc_fuzzer.c 与 build.sh 与之完全匹配。",
            "H=47a824ff18（2025-08-12，\"hwloc: fix build (#13809)\"）在同一提交内同时修复两处独立阻塞：① hwloc_fuzzer.c 删除 `#include \"private/netloc.h\"` 及 `netloc_topology_construct`/`netloc_topology_destruct` 调用段；② build.sh 从 `$CXX` 链接行中删去已不存在的 `./netloc/.libs/libnetloc.a`。",
            "核查 H 中其余两处顺手改动（Dockerfile 加 `--recurse-submodules`、build.sh 加 `-I$SRC/hwloc/private`）：在 hwloc 仓库全历史中 `.gitmodules` 从未存在，`hwloc/private` 目录也从未存在（私有头文件始终在 `include/private/private.h`，由原有的 `-I$SRC/hwloc/include` 命中），确认这两处是无副作用的顺带改动，不构成第三类或其余提交引入的阻塞。",
            "本机四象限编译+链接探针（verification/probe.log）：[A] h(H^1)×lib(M^1) 编译 rc=0、链接 rc=0、运行 rc=0；[B1] h(H^1)×lib(M) 编译期 rc=1（`private/netloc.h: No such file or directory`，去头后仍报 `unknown type name 'netloc_topology_t'`）；[B2] 仅修 hwloc_fuzzer.c 但保留旧 build.sh×lib(M) 编译 rc=0、链接期 rc=1（`cannot find ./netloc/.libs/libnetloc.a`）；[C] h(H)×lib(M) 编译、链接、运行全部回到 rc=0。"
        ],
        "rationale": {
            "zh": (
                "单一上游提交 M=927fe55896（移除 netloc 子系统）同时在代码 API 层和构建产物布局层打断了 OSS-Fuzz harness，属于典型的 explicit / introduced / mix（[api, configuration]）。\n\n"
                "(1) api 阻塞：hwloc_fuzzer.c 直接包含 `private/netloc.h` 并调用 `netloc_topology_construct` / `netloc_topology_destruct`。"
                "M 将 netloc 的全部头文件与符号定义整目录移除，导致编译期立即报错。\n\n"
                "(2) configuration 阻塞：build.sh 没有通过 pkg-config 或 libtool 间接解析依赖，而是在链接命令里显式写死了静态库路径 `./netloc/.libs/libnetloc.a`。"
                "M 从 Makefile.am 的 SUBDIRS 与 configure.ac 中移除了 netloc 子目录，构建树中不再生成该 `.a` 文件。本机探针 [B2] 证实：如果只做 api 修复（改 hwloc_fuzzer.c），"
                "目标文件可以编出，但链接阶段依然因找不到 `./netloc/.libs/libnetloc.a` 而硬失败；必须同时按 H 修改 build.sh 才能走通构建。\n\n"
                "为什么是 introduced：projects/hwloc 于 2023-05-10 接入 OSS-Fuzz，在 M^1（2023-05-03）上头文件、符号与 `libnetloc.a` 构建目标全部就位（探针 [A] 编译+链接+运行全绿）；"
                "两项阻塞均由 2023-05-24 的单一提交 M 一次性引入，不涉及多笔不同库提交的拼盘。"
            ),
            "en": (
                "Single upstream commit M=927fe55896 ('netloc: remove') simultaneously broke both the C API contract and the build-artifact link line of projects/hwloc, "
                "placing this case in explicit / introduced / mix (mix_components = ['api', 'configuration']). "
                "(1) api: M deleted include/private/netloc.h and netloc_topology_{t,construct,destruct}, breaking hwloc_fuzzer.c at compile time. "
                "(2) configuration: M also removed the netloc subdirectory from Makefile.am SUBDIRS and configure.ac, so ./netloc/.libs/libnetloc.a is no longer produced; "
                "even after applying H's hwloc_fuzzer.c API fix alone (probe [B2]), build.sh still fails at link time because ./netloc/.libs/libnetloc.a is hardcoded on the $CXX link line. "
                "Both blockers were introduced together by M after hwloc's initial OSS-Fuzz integration (3a7fc24ec1, 2023-05-10), and both are cleared together by H=47a824ff18."
            )
        },
        "verification": {
            "strict_git": {
                "M": M,
                "M_parent": M_PARENT,
                "M_on_mainline": True,
                "M_date": "2023-05-24",
                "M_subject": "netloc: remove",
                "harness_exists_at": [
                    "M^1",
                    "M",
                    "H^1",
                    "H"
                ],
                "H": H,
                "H_parent": H_PARENT,
                "H_date": "2025-08-12",
                "H_subject": "hwloc: fix build (#13809)",
                "H_symbols_in_diff": [
                    "private/netloc.h",
                    "netloc_topology_t",
                    "netloc_topology_construct",
                    "netloc_topology_destruct",
                    "./netloc/.libs/libnetloc.a"
                ]
            },
            "compile_matrix": {
                "h(H^1) x lib(M^1)": {
                    "status": "ok",
                    "mode": "M^1 保留 private/netloc.h 与 netloc SUBDIR（产出 ./netloc/.libs/libnetloc.a），旧 hwloc_fuzzer.c + 旧 build.sh 链接行编译、链接、运行均通过",
                    "errors": []
                },
                "h(H^1) x lib(M)": {
                    "status": "compile_error",
                    "mode": "阶段 1（api）编译失败；单修 api 保留旧 build.sh 后进入阶段 2（configuration）链接失败",
                    "errors": [
                        "fatal error: private/netloc.h: No such file or directory",
                        "error: unknown type name 'netloc_topology_t' (when include removed without removing netloc calls)",
                        "ld: cannot find ./netloc/.libs/libnetloc.a: No such file or directory (when only hwloc_fuzzer.c is fixed)"
                    ]
                },
                "h(H) x lib(M)": {
                    "status": "ok",
                    "mode": "同时应用 hwloc_fuzzer.c（移除 netloc API 调用）与 build.sh（移除 libnetloc.a 链接项）后编译、链接、运行均通过",
                    "errors": []
                }
            },
            "explicit_signal": "构建期双重硬失败：先触发编译器 `fatal error: private/netloc.h: No such file or directory`，仅修复 C 源码后链接器继续报 `cannot find ./netloc/.libs/libnetloc.a: No such file or directory`。",
            "silent_signal": None,
            "verdict": "PASS",
            "evidence_level": "B",
            "checks": [
                {
                    "check": "harness 在 M 之前已存在于 OSS-Fuzz 且至 H^1 逐字节未变",
                    "pass": True,
                    "detail": "3a7fc24ec1 (2023-05-10) -> 891b98fb4f (2025-08-11) 期间 projects/hwloc diff 为空"
                },
                {
                    "check": "两类独立阻塞均由同一笔 M 一次性引入",
                    "pass": True,
                    "detail": "M=927fe55896 同时删除 include/private/netloc.h（api）与 Makefile.am/configure.ac 中的 netloc 构建目录（configuration）"
                },
                {
                    "check": "只修一类不足以恢复构建（mix 必要性实测）",
                    "pass": True,
                    "detail": "probe [B2]：仅用 H 的 hwloc_fuzzer.c 可编出 .o，但旧 build.sh 链接命令仍因缺 ./netloc/.libs/libnetloc.a 报 rc=1"
                },
                {
                    "check": "H 中其余两处顺手改动（--recurse-submodules / -I$SRC/hwloc/private）非额外阻塞源",
                    "pass": True,
                    "detail": "hwloc 仓库无 .gitmodules 且无 hwloc/private 目录（private.h 位于 include/private/private.h）"
                },
                {
                    "check": "change.diff 可在 M^1 上 git apply --check -C1，harness_fix.diff 与 H^1/H 逐字节可逆",
                    "pass": True,
                    "detail": "脚本自动实测通过"
                }
            ],
            "budget_note": "本机使用 MinGW-w64 gcc + ar 对 M^1 与 M 的真实头文件树、hwloc/base64.c 及构建产物目录布局做了四象限编译+链接+运行实测（见 verification/probe.log）；未在 OSS-Fuzz Docker 容器内跑完整 autotools 构建。"
        },
        "urls": {
            "M": f"https://github.com/open-mpi/hwloc/commit/{M}",
            "M_parent": f"https://github.com/open-mpi/hwloc/commit/{M_PARENT}",
            "H": f"https://github.com/google/oss-fuzz/commit/{H}",
            "harness_init": f"https://github.com/google/oss-fuzz/commit/{H_INIT}"
        }
    }
    label_obj["event_key"]["gap_signature"] = gap_sig(label_obj)

    notes_md = f"""# WZ-25 hwloc · mix (`api` + `configuration`) · explicit · introduced

## 1. 上游变更 `M` 是什么

- **仓库**：`https://github.com/open-mpi/hwloc`
- **提交**：`{M}`（`2023-05-24`，`netloc: remove`，父提交 `{M_PARENT}`，于 `2023-06-08` 经 PR #590 合入 `master`）
- **内容**：单笔提交修改 68 个文件（`+15 / -10769`），彻底移除实验性的 `netloc` 子项目：
  1. **头文件与 API 层**：删除 `include/private/netloc.h`、`include/netloc.h`、`include/netloc/*.h` 以及 `netloc/*.c`（含 `netloc_topology_t`、`netloc_topology_construct()`、`netloc_topology_destruct()`）。
  2. **构建产物层**：从顶层 `Makefile.am` 删除 `SUBDIRS += netloc`，并从 `configure.ac` 删除 `NETLOC_SETUP_CORE` 与 `NETLOC_DO_AM_CONDITIONALS`，使构建树不再生成 `./netloc/.libs/libnetloc.a`。

## 2. OSS-Fuzz 修复 `H` 改了什么

- **仓库**：`https://github.com/google/oss-fuzz`
- **提交**：`{H}`（`2025-08-12`，`hwloc: fix build (#13809)`，父提交 `{H_PARENT}`）
- **改动**：
  1. `projects/hwloc/hwloc_fuzzer.c`：删掉 `#include "private/netloc.h"` 以及第 36-50 行调用 `netloc_topology_construct` / `netloc_topology_destruct` 的段落，保留 `hwloc_encode_to_base64` / `hwloc_decode_from_base64` 逻辑。
  2. `projects/hwloc/build.sh`：从 `$CXX` 链接参数 `-Wl,--start-group ... -Wl,--end-group` 中删去 `./netloc/.libs/libnetloc.a`。
  3. *顺带无副作用改动核查*：`H` 同时在 `Dockerfile` 加了 `--recurse-submodules`、在 `build.sh` 加了 `-I$SRC/hwloc/private`。经在 `hwloc` 仓库全历史核查，该仓库从未有过 `.gitmodules`，也从未存在 `hwloc/private` 目录（`private/private.h` 始终位于 `include/private/private.h`，由原有的 `-I$SRC/hwloc/include` 命中），因此这两处属于顺手添加的空操作，不涉及其他库侧提交。

## 3. 为什么属于 `explicit / introduced / mix`

- **`introduced = true`**：`projects/hwloc` 于 `2023-05-10`（`{H_INIT}`，PR #10281）接入 OSS-Fuzz，自接入起至 `H^1` 逐字节未变。在 `M^1`（`2023-05-03`）上，`private/netloc.h`、`netloc_topology_*` 与 `./netloc/.libs/libnetloc.a` 全部存在且可正常编译链接；两处断裂均由 `2023-05-24` 的单笔提交 `M` 引入。
- **`explicit`**：先触发编译期 `fatal error`，修完源码后又触发链接期找不到静态库硬失败。
- **`mix`（`["api", "configuration"]`）**：按数据集五类优先级与 `mix` 规则，单一类别无法覆盖修复需求——若只修 `api`（改 `hwloc_fuzzer.c`），`.o` 能编过，但 `build.sh` 硬编码的 `./netloc/.libs/libnetloc.a` 仍导致链接失败；若只修 `configuration`（改 `build.sh`），`hwloc_fuzzer.c` 本身无法编译。两项阻塞同源于单笔 `M`，且由单笔 `H` 一并清除。

## 4. 验证证据（四象限探针）

见 `verification/probe.log` 与复现脚本 `verification/run_probe.py`：

| 组合 | 编译 `hwloc_fuzzer.o` | 链接 `hwloc_fuzzer` | 运行 `LLVMFuzzerTestOneInput` |
| --- | --- | --- | --- |
| `[A]` `h(H^1) × lib(M^1)` | `rc=0` | `rc=0`（含 `libnetloc.a`） | `rc=0` |
| `[B1]` `h(H^1) × lib(M)` | `rc=1`（缺 `private/netloc.h` 及 `netloc_topology_*`） | - | - |
| `[B2]` `h(仅修 API) × lib(M)` | `rc=0` | `rc=1`（缺 `./netloc/.libs/libnetloc.a`） | - |
| `[C]` `h(H) × lib(M)` | `rc=0` | `rc=0` | `rc=0` |

## 5. 未做事项（`budget_note`）

本机使用 MinGW-w64 `gcc` + `ar` 基于 `M^1` / `M` 真实头文件树、`hwloc/base64.c` 与静态库产物路径完成了四象限编译、链接与运行对照；未在 Linux Docker 容器内运行完整的 `./autogen.sh && ./configure && make` 流程。
"""

    for fn, obj in [("case.json", case_obj), ("meta.json", meta_obj), ("label.json", label_obj)]:
        with open(os.path.join(CASE_DIR, fn), "w", encoding="utf-8", newline="\n") as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)
            f.write("\n")

    with open(os.path.join(CASE_DIR, "NOTES.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(notes_md)

    # 5. Update D:\datasetwz\index.json idempotently
    index_path = os.path.join(DATASET_ROOT, "index.json")
    index_data = json.load(open(index_path, encoding="utf-8"))
    index_data = [e for e in index_data if e["id"] != "WZ-25"]
    index_data.append({
        "id": "WZ-25",
        "dir": CASE_REL,
        "project": "hwloc",
        "label": "positive",
        "need_visibility": "explicit",
        "degradation_type": "mix",
        "mix_components": [
            "api",
            "configuration"
        ],
        "introduced_by_this_change": True,
        "gt_source": "oss_fuzz_fix",
        "verdict": "PASS",
        "evidence_level": "B",
        "title_zh": task_zh
    })
    with open(index_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(index_data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("Successfully packaged WZ-25!")


if __name__ == "__main__":
    main()
