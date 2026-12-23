# Dataset-v9 TEBench 静态更新判断评测报告（`v9-tebench-gpt6`）

- **评测模型**：`codex-ccmax/gpt-6-sol`（OpenCode 纯静态模式，严格只读 `case.json` + `input/`，零标签泄露）
- **完成情况**：有效完成 **48 / 48**（失败/超时：0）
- **更新时间**：2026-12-16 19:08:41 +0800

## 1. 总体指标与课题组基线对照

- **混淆矩阵**（有效样本 48 条）：TP=13、FP=3、TN=21、FN=11
- **总体**：Acc = **70.8%** | FPR（误报率）= **12.5%** | FNR（漏报率）= **45.8%**
- **阳性（需要更新）**：P = **81.2%** | R = **54.2%** | F1 = **65.0%**
- **阴性（无需更新）**：P = **65.6%** | R = **87.5%** | F1 = **75.0%**

| 方法（Dataset-v9 48条开发集） | Acc (%) | 阳 P (%) | 阳 R (%) | 阳 F1 (%) | 阴 P (%) | 阴 R (%) | 阴 F1 (%) | 误报率 FPR (%) | 漏报率 FNR (%) | 均耗时 (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| TEBench 启发式移植路线 1.5（clang AST） | — | 60.0 | 50.0 | 54.5 | — | — | — | 33.3 | 50.0 | — |
| **TEBench 风格纯模型（codex-ccmax/gpt-6-sol, n=48）** | **70.8** | **81.2** | **54.2** | **65.0** | **65.6** | **87.5** | **75.0** | **12.5** | **45.8** | **240.0** |
| 课题组 scheme-v8（Claude Opus 5.5, 单次） | 79.2 | 88.9 | 66.7 | 76.2 | ≈73.3 | ≈91.7 | ≈81.5 | 8.3 | 33.3 | 193.0 |
| 课题组 scheme-v8（Codex gpt-6-sol, 2次均值） | 82.3 | 84.5 | 79.2 | 81.7 | ≈80.4 | ≈85.4 | ≈82.8 | 14.6 | 20.8 | 371.0 |

## 2. 四象限与分组结果

### 四象限分布

| 象限 | 有效样本数 | 判对数 | 准确率 / 召回或特异度 (%) |
| --- | ---: | ---: | ---: |
| 阳·显式 | 12 | 8 | 66.7% |
| 阳·隐式 | 12 | 5 | 41.7% |
| 阴·显式 | 12 | 10 | 83.3% |
| 阴·隐式 | 12 | 11 | 91.7% |

### 按退化类型（6 类）

| 退化类型 | 样本数 | Acc (%) | TP | FP | TN | FN |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `api` | 8 | 87.5% | 3 | 0 | 4 | 1 |
| `configuration` | 8 | 75.0% | 2 | 0 | 4 | 2 |
| `input_format` | 8 | 75.0% | 2 | 0 | 4 | 2 |
| `state` | 8 | 37.5% | 1 | 2 | 2 | 3 |
| `lifecycle` | 8 | 87.5% | 3 | 0 | 4 | 1 |
| `mix` | 8 | 62.5% | 2 | 1 | 3 | 2 |

### 按阳性引入时机（`introduced` vs `preexisting`）

| 分组 | 样本数 | 判对数 | 召回率 (%) |
| --- | ---: | ---: | ---: |
| `introduced` | 12 | 11 | 91.7% |
| `preexisting` | 12 | 2 | 16.7% |

## 3. 预测演化类别与成本统计

| 模型自报类别 | 总预测数 | GT 阳性数 | GT 阴性数 |
| --- | ---: | ---: | ---: |
| `breaking` | 7 | 7 | 0 |
| `missing` | 6 | 3 | 3 |
| `none` | 32 | 11 | 21 |
| `stale` | 3 | 3 | 0 |

- **耗时**：均耗时 `240.0 s`，总串行等效耗时 `11518.7 s`
- **成本与 Token**：总费用 **\$0.0000**（均 **\$0.0000/条**），总步数 `302`（均值 `6.3`），Reasoning tokens `0`，New input `740,788`，Cache read `3,420,320`，Output `53,760`，重试 `0` 次

## 4. 逐样本明细

| ID | Project | GT | Visibility | Type | Pred | Category | Correct | Dur (s) | Cost (USD) | Status |
| --- | --- | --- | --- | --- | --- | --- | :---: | ---: | ---: | --- |
| `V3-01` | zlib | pos | explicit | api | pos | breaking | ✅ | 408.7 | 0.0000 | ok |
| `V3-02` | c-ares | pos | explicit | configuration | pos | breaking | ✅ | 331.6 | 0.0000 | ok |
| `V3-03` | jq | pos | explicit | configuration | neg | none | ❌ | 262.8 | 0.0000 | ok |
| `V3-04` | json-c | pos | explicit | api | pos | breaking | ✅ | 319.1 | 0.0000 | ok |
| `V3-05` | libucl | pos | explicit | lifecycle | pos | stale | ✅ | 318.5 | 0.0000 | ok |
| `V3-06` | mbedtls | pos | explicit | mix | pos | breaking | ✅ | 308.1 | 0.0000 | ok |
| `V3-07` | lz4 | pos | explicit | input_format | neg | none | ❌ | 291.1 | 0.0000 | ok |
| `V3-08` | unbound | pos | explicit | mix | neg | none | ❌ | 339.0 | 0.0000 | ok |
| `V3-09` | pcre2 | pos | silent | configuration | pos | missing | ✅ | 378.0 | 0.0000 | ok |
| `V3-10` | libyaml | pos | silent | api | neg | none | ❌ | 269.5 | 0.0000 | ok |
| `V3-11` | utf8proc | pos | silent | input_format | neg | none | ❌ | 259.2 | 0.0000 | ok |
| `V3-12` | nlohmann-json | pos | silent | configuration | neg | none | ❌ | 301.3 | 0.0000 | ok |
| `V3-13` | flac | pos | explicit | state | neg | none | ❌ | 214.5 | 0.0000 | ok |
| `V3-14` | xz | pos | silent | state | neg | none | ❌ | 198.9 | 0.0000 | ok |
| `V3-15` | zstd | pos | silent | input_format | pos | missing | ✅ | 167.2 | 0.0000 | ok |
| `V3-16` | json-c | pos | silent | state | neg | none | ❌ | 154.3 | 0.0000 | ok |
| `V3-17` | libpng | pos | silent | lifecycle | neg | none | ❌ | 147.9 | 0.0000 | ok |
| `V3-18` | libxml2 | pos | silent | lifecycle | pos | stale | ✅ | 318.8 | 0.0000 | ok |
| `V3-19` | utf8proc | neg | explicit | mix | pos | missing | ❌ | 209.8 | 0.0000 | ok |
| `V3-20` | pugixml | neg | explicit | api | neg | none | ✅ | 132.3 | 0.0000 | ok |
| `V3-21` | jansson | neg | explicit | api | neg | none | ✅ | 129.3 | 0.0000 | ok |
| `V3-22` | cjson | neg | explicit | lifecycle | neg | none | ✅ | 157.7 | 0.0000 | ok |
| `V3-23` | libyaml | neg | explicit | input_format | neg | none | ✅ | 239.2 | 0.0000 | ok |
| `V3-24` | libcbor | neg | explicit | input_format | neg | none | ✅ | 270.2 | 0.0000 | ok |
| `V3-25` | cmark | neg | explicit | configuration | neg | none | ✅ | 192.8 | 0.0000 | ok |
| `V3-26` | lz4 | neg | explicit | state | pos | missing | ❌ | 186.7 | 0.0000 | ok |
| `V3-27` | miniz | neg | explicit | lifecycle | neg | none | ✅ | 320.6 | 0.0000 | ok |
| `V3-28` | zstd | neg | explicit | configuration | neg | none | ✅ | 278.5 | 0.0000 | ok |
| `V3-29` | tinyxml2 | neg | explicit | mix | neg | none | ✅ | 148.1 | 0.0000 | ok |
| `V3-30` | md4c | neg | silent | mix | neg | none | ✅ | 113.8 | 0.0000 | ok |
| `V3-31` | libxml2 | neg | silent | api | neg | none | ✅ | 260.2 | 0.0000 | ok |
| `V3-32` | fmt | neg | silent | configuration | neg | none | ✅ | 283.3 | 0.0000 | ok |
| `V3-33` | zstd | neg | silent | configuration | neg | none | ✅ | 237.3 | 0.0000 | ok |
| `V3-34` | tinyobjloader | neg | silent | input_format | neg | none | ✅ | 178.4 | 0.0000 | ok |
| `V3-35` | libspng | neg | silent | input_format | neg | none | ✅ | 182.1 | 0.0000 | ok |
| `V3-36` | expat | neg | silent | state | pos | missing | ❌ | 149.4 | 0.0000 | ok |
| `V3-37` | jansson | neg | silent | lifecycle | neg | none | ✅ | 257.5 | 0.0000 | ok |
| `V3-38` | pugixml | neg | silent | mix | neg | none | ✅ | 255.5 | 0.0000 | ok |
| `V3-39` | cjson | neg | silent | lifecycle | neg | none | ✅ | 259.2 | 0.0000 | ok |
| `V3-40` | cmark | neg | silent | api | neg | none | ✅ | 165.3 | 0.0000 | ok |
| `V3-41` | libyaml | neg | silent | state | neg | none | ✅ | 174.0 | 0.0000 | ok |
| `V3-42` | zlib | neg | explicit | state | neg | none | ✅ | 257.5 | 0.0000 | ok |
| `V3-43` | expat | pos | silent | api | pos | stale | ✅ | 184.7 | 0.0000 | ok |
| `V3-44` | libspng | pos | silent | mix | neg | none | ❌ | 113.2 | 0.0000 | ok |
| `V3-45` | nghttp2 | pos | silent | mix | pos | missing | ✅ | 236.5 | 0.0000 | ok |
| `V3-46` | nlohmann-json | pos | explicit | input_format | pos | breaking | ✅ | 329.5 | 0.0000 | ok |
| `V3-47` | postgresql | pos | explicit | lifecycle | pos | breaking | ✅ | 265.6 | 0.0000 | ok |
| `V3-48` | binutils-gas | pos | explicit | state | pos | breaking | ✅ | 362.1 | 0.0000 | ok |
