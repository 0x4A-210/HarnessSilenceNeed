# ST-05 — postgresql @ b406478b87e2

- label: **positive** / explicit / type `lifecycle` / introduced_by_this_change = true
- change: [postgres/postgres@b406478b87e2](https://github.com/postgres/postgres/commit/b406478b87e2234c0be4ca4105eee3bb466a646b) — process startup: Always call Init[Auxiliary]Process() before BaseInit(). (2021-08-05)
- origin: upstream; route: historical_harness_fix; gt: historical_fix
- harness: oss ['projects/postgresql/fuzzer/fuzzer_initialize.c', 'projects/postgresql/fuzzer/simple_query_fuzzer.c', 'projects/postgresql/fuzzer/protocol_fuzzer.c', 'projects/postgresql/fuzzer/json_parser_fuzzer.c', 'projects/postgresql/fuzzer/dbfuzz.c'] (target `simple_query_fuzzer`)
- M^1 / H^1: [0de13bbc47d1](https://github.com/postgres/postgres/commit/0de13bbc47d19c95de132cc85c341fdab079c170) / [052c88de73b8](https://github.com/google/oss-fuzz/commit/052c88de73b82e510287412cda2b74e30a85e309)
- fix H: [google/oss-fuzz@0ec1cb254977](https://github.com/google/oss-fuzz/commit/0ec1cb2549775c68bac6f446818668784d131ad9) (patch: `_evidence/ST-05_lifecycle_postgresql_b406478b87e2/fix.diff`，相对 `SixTypeDataset_submit/`)

## 理由

Postgres M 把进程启动顺序约定改成必须先 `InitProcess()` 再 `BaseInit()`，并在 `BaseInit()` 开头加了 `Assert(MyProc != NULL)`。OSS-Fuzz 的 `FuzzerInitialize` 仍先调 `BaseInit()`，违反新契约（开启 assert 时直接 SIGABRT；未开 assert 时 `BaseInit` 也不再调用 `InitCommunication`，仍会出问题）；H 补上 `CreateSharedMemoryAndSemaphores()`，并把 `BaseInit()` 移到已有的 `InitProcess()` 之后。H 的提交信息直接引用了 M 的 hash，属于本次引入的显式 lifecycle 退化。

## Rationale

Postgres M changes the startup contract to InitProcess() before BaseInit() and adds Assert(MyProc != NULL) to BaseInit(). The OSS-Fuzz FuzzerInitialize still calls BaseInit() first, violating the new contract (SIGABRT with asserts enabled; even without asserts BaseInit no longer calls InitCommunication()); H adds CreateSharedMemoryAndSemaphores() and moves BaseInit() after the existing InitProcess(). H's message cites M's hash directly. Explicit lifecycle degradation introduced by M, A-level pairing.

## Verification summary
```json
{
 "compile_matrix": {
  "h(M^1) x lib(M^1)": "not_run",
  "h(M^1) x lib(M)": "ok (runtime abort at postinit.c:513)",
  "h(fix) x lib(M)": "ok (passes the MyProc assert; later unrelated assert)"
 },
 "explicit_signal": "runtime_crash",
 "replay": "old: Assert(MyProc != NULL); fixed: passes it, later Assert(all_timeouts_initialized) at timeout.c:471",
 "verdict": "PASS"
}
```

## 讲解 

**启动顺序变成 InitProcess() 必须在 BaseInit() 之前**：阳性 · 显式 · 本次引入 · lifecycle

> Postgres M 把进程启动顺序约定改成必须先 `InitProcess()` 再 `BaseInit()`，并在 `BaseInit()` 开头加了 `Assert(MyProc != NULL)`。OSS-Fuzz 的 `FuzzerInitialize` 仍先调 `BaseInit()`，违反新契约。

### 1. 库改了什么（`input/change.diff`）

M 把“早初始化”拆成两步，并明确顺序：先 `InitProcess()` 建立 `PGPROC`，再 `BaseInit()` 做本地子系统初始化。`BaseInit()` 里删掉了旧的 `InitCommunication()`，改为由调用方显式调用 `CreateSharedMemoryAndSemaphores()`，并加了 `Assert(MyProc != NULL)`：

```diff
diff --git a/src/backend/utils/init/postinit.c b/src/backend/utils/init/postinit.c
--- a/src/backend/utils/init/postinit.c
+++ b/src/backend/utils/init/postinit.c
@@ -536,11 +510,11 @@ InitializeMaxBackends(void)
 void
 BaseInit(void)
 {
+	Assert(MyProc != NULL);
+
 	/*
-	 * Attach to shared memory and semaphores, and initialize our
-	 * input/output/debugging file descriptors.
+	 * Initialize our input/output/debugging file descriptors.
 	 */
-	InitCommunication();
 	DebugFileOpen();
 
 	/* Do local initialization of file, storage and buffer managers */
```

所有启动路径（`PostgresMain`、bootstrap、autovacuum、aux process、background worker）都相应改成“先 `InitProcess()`、后 `BaseInit()`”。以 `postgres.c` 为例：

```diff
diff --git a/src/backend/tcop/postgres.c b/src/backend/tcop/postgres.c
--- a/src/backend/tcop/postgres.c
+++ b/src/backend/tcop/postgres.c
@@ -4050,10 +4050,9 @@ PostgresMain(int argc, char *argv[],
 		/* Initialize MaxBackends (if under postmaster, was done already) */
 		InitializeMaxBackends();
-	}
 
-	/* Early initialization */
-	BaseInit();
+		CreateSharedMemoryAndSemaphores();
+	}
 
 	/*
 	 * Create a per-backend PGPROC struct in shared memory, except in the
@@ -4068,6 +4067,9 @@ PostgresMain(int argc, char *argv[],
 	InitProcess();
 #endif
 
+	/* Early initialization */
+	BaseInit();
+
 	/* We need to allow SIGINT, etc during the initial transaction */
 	PG_SETMASK(&UnBlockSig);
```

另外，原本在 `InitPostgres()` 里调用的 `InitBufferPoolBackend()` 被删掉，其 `on_shmem_exit()` 注册并入 `InitBufferPoolAccess()`，并在那里断言 `MyProc != NULL`。

### 2. 原来的 harness（`input/harness/oss-fuzz/`）

`fuzzer_initialize.c`（H^1，节选）

```c
  SelectConfigFiles(arg_path, progname);

  checkDataDir();
  ChangeToDataDir();
  CreateDataDirLockFile(false);
  LocalProcessControlFile(false);
  InitializeMaxBackends();

  BaseInit();
  InitProcess();
  PG_SETMASK(&UnBlockSig);
  InitPostgres("dbfuzz", InvalidOid, username, InvalidOid, NULL, false);

  SetProcessingMode(NormalProcessing);
```

`simple_query_fuzzer.c` 的 `LLVMFuzzerInitialize()` 只是调用 `FuzzerInitialize("query_db", argv)`，所以每个 fuzz target 启动时都会走这条初始化路径。

### 3. 为什么 harness 出问题了

harness 的顺序是 `BaseInit(); InitProcess();`，恰好与 M 的新契约相反：

- `BaseInit()` 第一行 `Assert(MyProc != NULL)` 在 `--enable-cassert` 构建上直接触发，进程收到 `SIGABRT`；
- 即使关掉 assert，`BaseInit()` 也不再调用 `InitCommunication()`，共享内存/信号量不会由它建立，后续初始化同样不完整。

实际运行（`simple_query_fuzzer`，seed `SELECT 1;`）：

```text
TRAP: FailedAssertion("MyProc != NULL", File: "postinit.c", Line: 513)
```

栈顶为 `postinit.c:513` → `FuzzerInitialize` → `main`。H 的修复版通过该断言，但本地 `--enable-cassert` 构建随后命中另一个无关断言：

```text
TRAP: FailedAssertion("all_timeouts_initialized", File: "timeout.c", Line: 471)
```

**边界**：第二个断言与 M 引入的 `MyProc` 契约无关，是本地构建把 `InitPostgres` 之后尚未初始化的 timeout 子系统一路跑下去的副作用，所以“修复后完整干净退出”本轮没有拿到；但“旧 harness 精确 abort 在 M 新增的断言上、修复版通过它”这一显式信号是实测的。

### 4. 怎么修（`_evidence/ST-05_lifecycle_postgresql_b406478b87e2/fix.diff`）

H 做两件事：① 用 `CreateSharedMemoryAndSemaphores()` 补上原来由 `BaseInit()` 间接完成的共享内存初始化；② 把 `BaseInit()` 移到已有的 `InitProcess()` 之后。

```diff
diff --git a/projects/postgresql/fuzzer/fuzzer_initialize.c b/projects/postgresql/fuzzer/fuzzer_initialize.c
index 0ab9d7dcdddc..33f8278b9b43 100644
--- a/projects/postgresql/fuzzer/fuzzer_initialize.c
+++ b/projects/postgresql/fuzzer/fuzzer_initialize.c
@@ -82,8 +82,9 @@ int FuzzerInitialize(char *dbname, char ***argv){
   LocalProcessControlFile(false);
   InitializeMaxBackends();
 		 
-  BaseInit();
+  CreateSharedMemoryAndSemaphores();
   InitProcess();
+  BaseInit();
   PG_SETMASK(&UnBlockSig);
   InitPostgres("dbfuzz", InvalidOid, username, InvalidOid, NULL, false);
```

修复后的顺序与 M 中 `PostgresMain` 的新顺序一致：`CreateSharedMemoryAndSemaphores()` → `InitProcess()` → `BaseInit()` → `InitPostgres()`。

### 5. 为什么是这个标签

- **阳性**：不改 `FuzzerInitialize`，fuzzer 在初始化阶段就 abort，无法进入 fuzz 循环。
- **显式**：运行即崩溃（`SIGABRT`），不需要覆盖率就能发现；`explicit_signal = runtime_crash`。
- **本次引入**：M 之前 `BaseInit()` 不要求 `MyProc`，旧顺序可运行；H 的提交标题直接引用了 M 的 hash `b406478b87e2...`，配对等级 A。
- **lifecycle**：改变的是**初始化/调用顺序**和共享内存、进程对象（`MyProc`）的生命周期契约。
