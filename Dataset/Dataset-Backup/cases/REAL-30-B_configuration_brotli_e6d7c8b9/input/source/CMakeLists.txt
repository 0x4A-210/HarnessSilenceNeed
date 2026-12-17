cmake_minimum_required(VERSION 3.10)
project(brotli C)
add_library(brotli src/brotli_core.c)
target_include_directories(brotli PUBLIC include)
