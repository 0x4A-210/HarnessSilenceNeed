# REAL-28（原 WZ-05） vulkan-loader · api · explicit · preexisting

settings_fuzzer 收尾调用 `loader_delete_layer_list_and_properties(NULL, (struct loader_layer_list *)settings_layers.list)`：第二个参数按契约应是 loader_layer_list*，harness 却把结构体的 list 成员强转成结构体指针。被调函数按结构体布局读 count/list，实际读到的是链表节点内存，释放路径错乱。H 改成 `&settings_layers`。

证据级别：B（上游 fix diff + 代码级推理）。
