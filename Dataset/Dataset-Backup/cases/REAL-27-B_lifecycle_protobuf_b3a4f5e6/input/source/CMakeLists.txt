cmake_minimum_required(VERSION 3.10)
project(protobuf C)
add_library(protobuf src/protobuf_core.c)
target_include_directories(protobuf PUBLIC include)
