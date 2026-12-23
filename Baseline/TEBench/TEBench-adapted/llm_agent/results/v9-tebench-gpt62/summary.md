# Dataset-v9 TEBench 静态更新判断评测报告（`v9-tebench-gpt62`）

- **评测模型**：`codex-ccmax/gpt-6.2-sol`（OpenCode 纯静态模式，严格只读 `case.json` + `input/`，零标签泄露）
- **完成情况**：有效完成 **48 / 48**（失败/超时：0）
- **更新时间**：2026-12-16 17:44:37 +0800

## 1. 总体指标与课题组基线对照

- **混淆矩阵**（有效样本 48 条）：TP=14、FP=6、TN=18、FN=10
- **总体**：Acc = **66.7%** | FPR（误报率）= **25.0%** | FNR（漏报率）= **41.7%**
- **阳性（需要更新）**：P = **70.0%** | R = **58.3%** | F1 = **63.6%**
- **阴性（无需更新）**：P = **64.3%** | R = **75.0%** | F1 = **69.2%**

| 方法（Dataset-v9 48条开发集） | Acc (%) | 阳 P (%) | 阳 R (%) | 阳 F1 (%) | 阴 P (%) | 阴 R (%) | 阴 F1 (%) | 误报率 FPR (%) | 漏报率 FNR (%) | 均耗时 (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| TEBench 启发式移植路线 1.5（clang AST） | — | 60.0 | 50.0 | 54.5 | — | — | — | 33.3 | 50.0 | — |
| **TEBench 风格纯模型（codex-ccmax/gpt-6.2-sol, n=48）** | **66.7** | **70.0** | **58.3** | **63.6** | **64.3** | **75.0** | **69.2** | **25.0** | **41.7** | **223.6** |
| 课题组 scheme-v8（Claude Opus 5.5, 单次） | 79.2 | 88.9 | 66.7 | 76.2 | ≈73.3 | ≈91.7 | ≈81.5 | 8.3 | 33.3 | 193.0 |
| 课题组 scheme-v8（Codex gpt-6-sol, 2次均值） | 82.3 | 84.5 | 79.2 | 81.7 | ≈80.4 | ≈85.4 | ≈82.8 | 14.6 | 20.8 | 371.0 |

## 2. 四象限与分组结果

### 四象限分布

| 象限 | 有效样本数 | 判对数 | 准确率 / 召回或特异度 (%) |
| --- | ---: | ---: | ---: |
| 阳·显式 | 12 | 7 | 58.3% |
| 阳·隐式 | 12 | 7 | 58.3% |
| 阴·显式 | 12 | 8 | 66.7% |
| 阴·隐式 | 12 | 10 | 83.3% |

### 按退化类型（6 类）

| 退化类型 | 样本数 | Acc (%) | TP | FP | TN | FN |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `api` | 8 | 62.5% | 3 | 2 | 2 | 1 |
| `configuration` | 8 | 75.0% | 2 | 0 | 4 | 2 |
| `input_format` | 8 | 87.5% | 3 | 0 | 4 | 1 |
| `state` | 8 | 50.0% | 2 | 2 | 2 | 2 |
| `lifecycle` | 8 | 62.5% | 2 | 1 | 3 | 2 |
| `mix` | 8 | 62.5% | 2 | 1 | 3 | 2 |

### 按阳性引入时机（`introduced` vs `preexisting`）

| 分组 | 样本数 | 判对数 | 召回率 (%) |
| --- | ---: | ---: | ---: |
| `introduced` | 12 | 12 | 100.0% |
| `preexisting` | 12 | 2 | 16.7% |

## 3. 预测演化类别与成本统计

| 模型自报类别 | 总预测数 | GT 阳性数 | GT 阴性数 |
| --- | ---: | ---: | ---: |
| `breaking` | 8 | 8 | 0 |
| `missing` | 12 | 6 | 6 |
| `none` | 28 | 10 | 18 |

- **耗时**：均耗时 `223.6 s`，总串行等效耗时 `10730.5 s`
- **成本与 Token**：总费用 **\$0.0000**（均 **\$0.0000/条**），总步数 `292`（均值 `6.1`），Reasoning tokens `0`，New input `849,063`，Cache read `3,198,693`，Output `50,634`，重试 `1` 次

## 4. 逐样本明细

| ID | Project | GT | Visibility | Type | Pred | Category | Correct | Dur (s) | Cost (USD) | Status |
| --- | --- | --- | --- | --- | --- | --- | :---: | ---: | ---: | --- |
| `V3-01` | zlib | pos | explicit | api | pos | breaking | ✅ | 193.2 | 0.0000 | ok |
| `V3-02` | c-ares | pos | explicit | configuration | pos | breaking | ✅ | 168.1 | 0.0000 | ok |
| `V3-03` | jq | pos | explicit | configuration | neg | none | ❌ | 76.7 | 0.0000 | ok |
| `V3-04` | json-c | pos | explicit | api | pos | breaking | ✅ | 227.4 | 0.0000 | ok |
| `V3-05` | libucl | pos | explicit | lifecycle | neg | none | ❌ | 130.1 | 0.0000 | ok |
| `V3-06` | mbedtls | pos | explicit | mix | pos | breaking | ✅ | 53.8 | 0.0000 | ok |
| `V3-07` | lz4 | pos | explicit | input_format | neg | none | ❌ | 154.0 | 0.0000 | ok |
| `V3-08` | unbound | pos | explicit | mix | neg | none | ❌ | 105.6 | 0.0000 | ok |
| `V3-09` | pcre2 | pos | silent | configuration | pos | missing | ✅ | 126.2 | 0.0000 | ok |
| `V3-10` | libyaml | pos | silent | api | neg | none | ❌ | 130.2 | 0.0000 | ok |
| `V3-11` | utf8proc | pos | silent | input_format | pos | missing | ✅ | 98.5 | 0.0000 | ok |
| `V3-12` | nlohmann-json | pos | silent | configuration | neg | none | ❌ | 89.6 | 0.0000 | ok |
| `V3-13` | flac | pos | explicit | state | neg | none | ❌ | 288.3 | 0.0000 | ok |
| `V3-14` | xz | pos | silent | state | neg | none | ❌ | 107.4 | 0.0000 | ok |
| `V3-15` | zstd | pos | silent | input_format | pos | missing | ✅ | 279.1 | 0.0000 | ok |
| `V3-16` | json-c | pos | silent | state | pos | missing | ✅ | 202.3 | 0.0000 | ok |
| `V3-17` | libpng | pos | silent | lifecycle | neg | none | ❌ | 133.2 | 0.0000 | ok |
| `V3-18` | libxml2 | pos | silent | lifecycle | pos | breaking | ✅ | 450.1 | 0.0000 | ok |
| `V3-19` | utf8proc | neg | explicit | mix | pos | missing | ❌ | 124.0 | 0.0000 | ok |
| `V3-20` | pugixml | neg | explicit | api | pos | missing | ❌ | 141.0 | 0.0000 | ok |
| `V3-21` | jansson | neg | explicit | api | pos | missing | ❌ | 231.5 | 0.0000 | ok |
| `V3-22` | cjson | neg | explicit | lifecycle | neg | none | ✅ | 141.2 | 0.0000 | ok |
| `V3-23` | libyaml | neg | explicit | input_format | neg | none | ✅ | 221.6 | 0.0000 | ok |
| `V3-24` | libcbor | neg | explicit | input_format | neg | none | ✅ | 251.5 | 0.0000 | ok |
| `V3-25` | cmark | neg | explicit | configuration | neg | none | ✅ | 439.8 | 0.0000 | ok |
| `V3-26` | lz4 | neg | explicit | state | pos | missing | ❌ | 220.3 | 0.0000 | ok |
| `V3-27` | miniz | neg | explicit | lifecycle | neg | none | ✅ | 189.4 | 0.0000 | ok |
| `V3-28` | zstd | neg | explicit | configuration | neg | none | ✅ | 287.6 | 0.0000 | ok |
| `V3-29` | tinyxml2 | neg | explicit | mix | neg | none | ✅ | 187.9 | 0.0000 | ok |
| `V3-30` | md4c | neg | silent | mix | neg | none | ✅ | 343.4 | 0.0000 | ok |
| `V3-31` | libxml2 | neg | silent | api | neg | none | ✅ | 181.7 | 0.0000 | ok |
| `V3-32` | fmt | neg | silent | configuration | neg | none | ✅ | 258.1 | 0.0000 | ok |
| `V3-33` | zstd | neg | silent | configuration | neg | none | ✅ | 410.9 | 0.0000 | ok |
| `V3-34` | tinyobjloader | neg | silent | input_format | neg | none | ✅ | 272.1 | 0.0000 | ok |
| `V3-35` | libspng | neg | silent | input_format | neg | none | ✅ | 173.5 | 0.0000 | ok |
| `V3-36` | expat | neg | silent | state | pos | missing | ❌ | 323.0 | 0.0000 | ok |
| `V3-37` | jansson | neg | silent | lifecycle | pos | missing | ❌ | 421.0 | 0.0000 | ok |
| `V3-38` | pugixml | neg | silent | mix | neg | none | ✅ | 182.3 | 0.0000 | ok |
| `V3-39` | cjson | neg | silent | lifecycle | neg | none | ✅ | 200.9 | 0.0000 | ok |
| `V3-40` | cmark | neg | silent | api | neg | none | ✅ | 186.8 | 0.0000 | ok |
| `V3-41` | libyaml | neg | silent | state | neg | none | ✅ | 276.7 | 0.0000 | ok |
| `V3-42` | zlib | neg | explicit | state | neg | none | ✅ | 350.0 | 0.0000 | ok |
| `V3-43` | expat | pos | silent | api | pos | missing | ✅ | 266.8 | 0.0000 | ok |
| `V3-44` | libspng | pos | silent | mix | neg | none | ❌ | 236.0 | 0.0000 | ok |
| `V3-45` | nghttp2 | pos | silent | mix | pos | missing | ✅ | 365.2 | 0.0000 | ok |
| `V3-46` | nlohmann-json | pos | explicit | input_format | pos | breaking | ✅ | 310.3 | 0.0000 | ok |
| `V3-47` | postgresql | pos | explicit | lifecycle | pos | breaking | ✅ | 277.3 | 0.0000 | ok |
| `V3-48` | binutils-gas | pos | explicit | state | pos | breaking | ✅ | 245.1 | 0.0000 | ok |
