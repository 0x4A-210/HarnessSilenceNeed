cups-filters的build.sh存储在外部仓库：
https://github.com/OpenPrinting/fuzzing/projects/cups-filters/oss_fuzz_build.sh

OSS-Fuzz Dockerfile中动态复制build.sh：
  RUN cp $SRC/fuzzing/projects/cups-filters/oss_fuzz_build.sh $SRC/build.sh

修复内容：
1. 升级base image: base-builder -> base-builder:ubuntu-24-04
2. 添加patchelf依赖
3. 删除cups-filters 1.x的ubuntu限制注释

相关PR: #15756
外部fuzzing仓库PR: https://github.com/OpenPrinting/fuzzing/pull/55
