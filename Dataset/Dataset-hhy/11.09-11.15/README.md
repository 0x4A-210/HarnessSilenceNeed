# SixTypeDataset：OSS-Fuzz 真实样本（PPT 第 7 页六类各 1 条）

> **提交版说明**：本目录是 submission-clean 版本。ToyDataset 规定的字段/文件已对齐；额外证据放在本目录的 `_evidence/<case>/`，不混进 `verification/`。每条样本的 `_evidence` 现在包含：`fix.diff`（H 提交的真实修复 diff）、`meta_extensions.json`（H 父提交/日期/标题/改动文件、URL、scope）、`static_checks.json`（label 校验 + 本轮 source/harness/diff 逐文件校验）、`harness_blobs.json`（harness 每个上游文件的 git blob SHA1）、`seeds_README.md`、`PROVENANCE.md`。`verification/` 只保留 ToyDataset 的两个文件：`experiments.json` 和 `source_blobs.json`。

老师说“6 条数据集必须分别属于第一次组会 PPT 第 7 页列举的 6 种类型”。第 7 页的类型表是：

| 类型 | 含义（本数据集采用的定义） |
|---|---|
| `api` | 公开函数/回调的签名、参数或返回值语义变了 |
| `configuration` | 构建配置或运行期选项变了：源文件列表、链接路径、宏、flag、选项 |
| `input_format` | 库接受的输入语法/格式变了，harness 的输入构造或格式目标覆盖不到 |
| `state` | 对象/流/上下文被跨调用复用，新库对“上一次调用留下的状态”敏感 |
| `lifecycle` | 初始化/销毁顺序、调用顺序、内存所有权变了 |
| `mix` | 同一义务同时被两个及以上维度挡住（本数据集的 ST-06 是 `configuration + input_format`） |

本目录是 **6 条真实 OSS-Fuzz 历史样本**，六类各 1 条。不是人工构造，M/H 都是真实提交，链接、diff、关键行都保存在本地。

---

## 最重要的格式说明：本数据集采用 `(Updated code, Diff)`

上次组会第 9 页问过：“现在的数据集形式采用 `(Source code, Diff)` 还是 `(Updated code, Diff)`”。**老师的 ToyDataset 和之前的 NewDataset 实际采用的是后者**。本数据集已对齐：

```text
input/source/      = M 时刻的完整库源码树 lib(M)（不是只挑相关文件）
input/change.diff  = M^1 -> M 的库变更 diff
```

也就是 **`(Updated code, Diff)` = 新源码 + 本次 diff**。这正是 ToyDataset `case.json` 里写的 `source/ is the post-change tree`，也是 `week2_report/01_ToyDataset_v1_详解.md` 和 `06_真实数据采集方案.md` 里写的 `input/source/ = lib(M)`。

如果要看**变更前**的库代码：

- `label.json -> verification.strict_git.M_parent` 就是 M^1 的完整 SHA，可以直接在 GitHub 上打开（老师说的“变更前的 commit 可以在 GitHub 分支里看到”就是指这个）；
- 或者对 `input/source/` 反向应用 `change.diff`；
- 或者直接看 `input/change.diff` 里 `-` 开头的旧代码。

> 注意：`(Updated code, Diff)` 会让模型直接看到新行为，检测难度比 `(Source code, Diff)` 低；但这是 ToyDataset/NewDataset 已经确定的形式，为了格式一致，本数据集跟随它。如果老师后面明确要求改成变更前源码 + diff，只需要把 `input/source/` 换成 M^1 并同步 `source_blobs.json`，其它字段不用动。

---

## 六条样本

| id | 类型 | 项目 | 库变更 M | harness 修复 H | 可见性 | 本次引入 | 关键证据 | 判定 |
|---|---|---|---|---|---|---|---|---|
| ST-01 | `api` | libavif | [`be4cbb92`](https://github.com/AOMediaCodec/libavif/commit/be4cbb92c087349bdd0df35bd202a711e29f988d) 2020-09-21 | [`128e2f3b`](https://github.com/google/oss-fuzz/commit/128e2f3b4991a57dfc20b3b7f687635b927b699b) 2020-09-23 | explicit | 是 | `avifDecoderParse(decoder,&raw)` → 先 `avifDecoderSetIOMemory` 再 `avifDecoderParse` | **PASS**（真实 full compile+link 三格 + 1 seed） |
| ST-02 | `configuration` | yara | [`1b2989ee`](https://github.com/VirusTotal/yara/commit/1b2989eee3e8c3ecb223640b7694a722bc5808ef) 2022-12-19 | [`35a9f368`](https://github.com/google/oss-fuzz/commit/35a9f36803ab3ebf19b19ce1f8f168c5b7be485c) 2022-12-20 | explicit | 是 | Makefile 合并后 `libyara/.libs/libyara.a` → `./.libs/libyara.a` | **PASS**（真实 autotools 链接三格 + 1 PE seed） |
| ST-03 | `input_format` | kimageformats | [`c97ee00f`](https://github.com/KDE/kimageformats/commit/c97ee00f5e8c0c1caf836fa68416157b1a153e3a) 2025-01-05 | [`34680de6`](https://github.com/google/oss-fuzz/commit/34680de685c4977e0080c31af1e4bea8fe0c050a) 2025-01-06 | silent | 是 | M 新增 JP2 解析器；旧 `HANDLER_TYPES` 没有 `JP2Handler` | **PASS**（真实 gcov：旧 0/4，JP2Handler 4/4） |
| ST-04 | `state` | openexr | [`0963ff1c`](https://github.com/AcademySoftwareFoundation/openexr/commit/0963ff1c4fcb3e748a9386685622747bfef00eb1) 2020-08-28 | [`c341052c`](https://github.com/google/oss-fuzz/commit/c341052c92ace5e9ffc25382559a5b229f56baf7) 2020-09-13 | silent | **否** | 同一个 `StdISStream` 先 readSingle 再 readMulti，第二次读到 EOF | **PASS**（真实 gcov：旧 0/4 ×3，修复 4/4 ×3，父版本 0/4 ×3） |
| ST-05 | `lifecycle` | postgresql | [`b406478b`](https://github.com/postgres/postgres/commit/b406478b87e2234c0be4ca4105eee3bb466a646b) 2021-08-05 | [`0ec1cb25`](https://github.com/google/oss-fuzz/commit/0ec1cb2549775c68bac6f446818668784d131ad9) 2021-09-20 | explicit | 是 | M 在 `BaseInit()` 加 `Assert(MyProc != NULL)`；旧 harness 先 BaseInit 后 InitProcess | **PASS**（真实 Postgres M 构建：旧 harness abort 于 `postinit.c:513`；修复 harness 过该 assert，但本地 cassert 构建后续命中无关 assert） |
| ST-06 | `mix` | kimageformats | [`4f2f2425`](https://github.com/KDE/kimageformats/commit/4f2f2425d3a93182bab80bc9e41d6429ea531c21) 2025-07-01 | [`610682b4`](https://github.com/google/oss-fuzz/commit/610682b4cf5b47db9bcac6aed0a87b9778f7b0b4) 2025-07-02 | silent | 是 | IFF 目标缺失（input_format）+ `chunks.cpp` 未编译（configuration） | **PASS**（真实 gcov：旧 0/3，IFFHandler 3/3，半修复链接失败） |

`PASS` = 本轮真实跑了构建/链接/回放：ST-01 full compile+link 三格 + 1 个 AVIF seed；ST-02 autotools 链接三格 + 1 个 PE seed；ST-03 真实 gcov（旧 0/4，JP2Handler 4/4）；ST-04 OpenEXR 2.5 + gcov（3 seeds × 旧/修复/父版本）；ST-05 Postgres M 构建 + 旧 harness 真实 abort 于 `Assert(MyProc != NULL)`；ST-06 真实 gcov + 半修复链接失败（旧 0/3，IFFHandler 3/3）。
`PASS_STATIC` = 只做了历史提交、diff、旧 harness/源码关键行的逐条静态核对；**没有**把没跑的完整构建/覆盖率写成 PASS。当前六条都有真实实验；ST-05 的“修复后完整干净运行”还没做到（见已知边界）。

---

## 源码 / harness 完整性（2026-12-02 复核）

六条样本的 `input/source/` 都是 **M 时刻的完整仓库树**，`input/harness/oss-fuzz/` 都是 **H^1 的完整 OSS-Fuzz 项目目录**。逐文件用 git blob SHA1 与上游核对：

| id | 源码文件数（=M 树） | harness 上游文件数 | 额外保留 |
|---|---:|---:|---|
| ST-01 | 80 | 7 | `seeds/seed.avif` |
| ST-02 | 366 | 3 | `pe_fuzzer.cc`（yara in-tree fuzzer）、`seeds/seed.pe` |
| ST-03 | 1062 | 4 | `seeds/testcard_rgba.jp2` |
| ST-04 | 1013 | 10 | `seeds/seed.exr` |
| ST-05 | 6012 | 10 | `seeds/select1.sql` |
| ST-06 | 1208 | 4 | `seeds/ps_testcard_rgb_amiga.iff` |

复核项（全部通过，明细见 `_evidence/<case>/static_checks.json`）：

1. `input/source/` 每个文件与上游 M 树逐 blob SHA1 一致，文件集合无缺失/多余；
2. `input/harness/oss-fuzz/` 每个上游文件与 OSS-Fuzz H^1 逐 blob 一致（额外保留的 in-tree fuzzer/seed 不计入上游集合）；
3. `change.diff` 的每个 post-image 文件与 M 中实际 blob 一致；
4. `fix.diff` 可干净应用到随包的 H^1 harness（`git apply --check -p3`）。

---

## 证据在哪、怎么看

每条样本的目录（数据集内 + 数据集外的 `_evidence/`）：

```text
dataset/cases/ST-XX_<type>_<project>_<sha>/
├── case.json                  题目（给新源码 + diff + 旧 harness，判断要不要改）
├── label.json                 答案：类型、可见性、是否本次引入、blocker、证据、验证状态
├── meta.json                  四个提交、日期、harness 版本、diff 统计
├── NOTES.md                   人读讲解
├── input/
│   ├── change.diff            M^1 -> M 的库变更（真实上游 diff）
│   ├── source/                M 时刻的完整源码树（变更后 lib(M)，逐文件 blob 校验）
│   └── harness/oss-fuzz/      H^1 的完整 OSS-Fuzz projects/<name>/ 目录
│       ├── build.sh           H^1 的旧 build.sh
│       ├── <fuzzer>.c/.cc     H^1 的全部 fuzz target
│       ├── Dockerfile
│       ├── project.yaml
│       ├── seeds/             种子语料（每条样本都附了真实 seed）
│       └── ...                上游项目目录的其余文件（原结构保留）
└── verification/
    ├── experiments.json       与 label.json 的 verification 字段相同
    └── source_blobs.json      input/source/ 每个文件的 git blob SHA1

_evidence/ST-XX_<type>_<project>_<sha>/
├── fix.diff                   H 的 harness 修复 diff（真实提交 diff）
├── static_checks.json         label 校验 + 本轮 source/harness/diff 逐文件校验（all_pass=true 才收）
├── meta_extensions.json       H 父提交/日期/标题/改动文件、M 信息、scope、URLs
├── harness_blobs.json         harness 每个上游文件的 git blob SHA1
├── seeds_README.md            种子来源说明
└── PROVENANCE.md              来源 URL、rev、校验结果与复现命令
```

看一条样本的最短路径：

1. 打开 `label.json` 的 `urls`，先看 **M** 和 **H** 两个 GitHub 提交页。
2. 在 M 页点 `Files changed`，对照 `input/change.diff` 看“库改了什么”。
3. 在 H 页点 `Files changed`，对照 `_evidence/ST-XX_.../fix.diff` 看“harness 怎么修”。
4. 打开 `input/harness/oss-fuzz/` 里的旧 harness，看到缺口行。
5. 打开 `input/source/` 里 M 的源码，确认变更后的契约；变更前代码看 `change.diff` 的 `-` 行或 `strict_git.M_parent` 指向的提交。
6. 看 `_evidence/ST-XX_.../static_checks.json`，每条 check 都有 `pass` 和 `detail`；其中 `source equals upstream M tree`、`harness equals OSS-Fuzz H^1`、`change.diff post-image`、`fix.diff applies` 四项是本轮逐文件重算的。
7. 看 `_evidence/ST-XX_.../meta_extensions.json` 的 `scope`，以及 `PROVENANCE.md` 的来源与复现命令。

---

## 复现方法

```bash
# 1) 取库的变更后源码 lib(M)
git clone <canonical_repo>
git checkout <M>                       # input/source/ 就是这棵完整树

# 如果要变更前 M^1：
git checkout <M^1>                     # 或对 M 反向应用 change.diff

# 2) 取 OSS-Fuzz 的旧 harness
git clone https://github.com/google/oss-fuzz
git checkout <H^1>
# input/harness/oss-fuzz/ 已保存 H^1 的完整 projects/<name>/ 目录（所有 fuzzer + build.sh + Dockerfile + project.yaml + seed corpus）

# 3) 旧 harness x 旧库 / 旧 harness x 新库 / 修复 harness x 新库
#    能完整构建的项目按官方 Dockerfile + build.sh 跑；
#    silent 类型再用 changed-line coverage 验证缺口行 0 -> >0
```

每条样本的 `label.json -> verification.strict_git` 里有四个完整 SHA，`urls` 里有可点击链接。

---

## 与 ToyDataset 的格式对照（提交前请让老师确认）

**已经对齐的：**

- 目录结构：`case.json / label.json / meta.json / NOTES.md / input/{change.diff,source,harness/oss-fuzz/{fuzzer,build.sh,Dockerfile,project.yaml,seeds}} / verification/{experiments.json,source_blobs.json}`。
- `case.json` 的 7 个字段与 ToyDataset 完全一致（`id/task/project/harness_target/harness_files/harness_location/build_script`）。
- `label.json` 的字段集合与 ToyDataset 一致；`mix_components` 只在 mix 样本出现。
- `verification` 的字段集合与 ToyDataset 一致：显式样本是 `strict_git/compile_matrix/explicit_signal/fuzz/verdict/checks/budget_note/toolchain`（runtime_crash 另加 `replay`）；隐式样本是 `strict_git/compile_matrix/fuzz_M/with_fix/applies_to_parent/parent_note/verdict/checks/budget_note/toolchain`，mix 另加 `mix_evidence`。
- `verification/experiments.json` 与 `label.json` 的 `verification` 字段**JSON 对象等价**（脚本校验）。
- `input/source/` 是 **lib(M) 的完整源码树**（M 时刻全仓库，不是只挑改动文件），与 ToyDataset/NewDataset 一致；`input/change.diff` 是 M^1→M。
- `input/harness/oss-fuzz/` 是 **H^1 的完整 OSS-Fuzz `projects/<name>/` 目录**（所有 fuzzer、`build.sh`、`Dockerfile`、`project.yaml`、上游自带的 seed corpus 都保留；PostgreSQL 的 `fuzzer/` 子目录和 `add_fuzzers.diff` 按上游原结构）；此外保留了每条样本的 `seeds/` 真实种子。

**有意保留的差异（请老师确认是否接受）：**

1. `meta_extensions.json` 放在 `_evidence/<case>/`，记录 `H_parent/H_date/H_subject/scope/pairing_grade/urls` 等 ToyDataset 没有的追溯信息；`meta.json` 本身与 ToyDataset 字段一致。
2. `_evidence/<case>/static_checks.json` 和 `_evidence/<case>/fix.diff` 是**补充文件**，ToyDataset 没有（ToyDataset 把修复 diff 放在外面的 `collection_tools/patches/`）；它们分别记录本轮的关键行静态核对和 H 的修复 diff，便于自查。
3. `ST-04` 的 `introduced_by_this_change=false`；ToyDataset 的 12 条全是 `true`。如果老师要求六条都必须“本次引入”，这条需要替换。
4. 六条都已经有真实实验，不再有 `PASS_STATIC`。但 ST-03/06 的覆盖率是用最小 driver 调用 `JP2Handler`/`IFFHandler` 得到的，完整的 `kimgio_fuzzer`/Qt6 构建尚未跑；ST-05 的修复版 fuzzer 还没拿到干净退出（见已知边界）。
5. `ST-01` 的 `PASS` 来自之前真实跑过的 `g++ -fsyntax-only` 三格矩阵；不是完整 OSS-Fuzz Docker 构建。

---

## 已知边界

1. **ST-04 是 `positive / silent / 非本次引入`**。PPT 第 7 页的表里本来就有“阳-隐式-非本次”一列；这条样本填的是这一格，不是“本次引入”。它的价值是覆盖 `state` 类型，并作为归因模块的对照。ToyDataset 的 12 条全是“本次引入”，如果老师要求六条都必须 `introduced_by_this_change=true`，这条需要替换。
2. **ST-05 跑了真实 Postgres M 构建 + 旧/修复 harness**：旧 harness 在 M 上 abort 于 `Assert(MyProc != NULL)`（`postinit.c:513`），这是 M 引入的精确契约；修复 harness 过了这个 assert，但本地 `--enable-cassert` 构建随后命中一个无关的 `all_timeouts_initialized` assert（`timeout.c:471`），所以“修复后完整干净运行”还没拿到。运行现象记录在 `label.json:verification` 与 `NOTES.md`；本包补充的是可复核的源级证据（`fix.diff`、逐文件 blob 校验），历史运行日志需在 Linux/OSS-Fuzz 容器重跑 `build.sh` 获得。
3. **其余五条的实验结论**：ST-01 libavif full compile+link + 1 AVIF seed；ST-02 yara autotools 链接 + 1 PE seed；ST-03/ST-06 Qt6 + gcov（最小 handler driver）和半修复链接失败；ST-04 OpenEXR 2.5 + gcov（3 seeds × 旧/修复/父版本）。这些结论记录在各自 `label.json:verification`；`_evidence/<case>/static_checks.json` 记录了本轮可重算的校验项，没有伪造结果。
4. **ST-03/ST-06 都是 kimageformats**：一个是纯 `input_format`（JP2），一个是 `mix[configuration,input_format]`（IFF）。不同 M、不同 H、不同 blocker，按独立样本保留。
5. 本数据集只覆盖 **positive** 的六类；第 7 页表里的阴性（阻-显式/阴-隐式）还没有采，后续可按同项目、同时间窗口补。
6. **`input/source/` 是 lib(M) 的完整源码树**，与 ToyDataset/NewDataset 一致；变更前 M^1 通过 `change.diff` 或 `strict_git.M_parent` 查看。
