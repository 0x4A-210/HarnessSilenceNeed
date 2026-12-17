cmake_minimum_required(VERSION 3.10)
project(nghttp2 C)
add_library(nghttp2 src/nghttp2_core.c)
target_include_directories(nghttp2 PUBLIC include)
