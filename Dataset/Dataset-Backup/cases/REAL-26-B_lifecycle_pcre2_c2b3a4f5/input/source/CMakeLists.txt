cmake_minimum_required(VERSION 3.10)
project(pcre2 C)
add_library(pcre2 src/pcre2_core.c)
target_include_directories(pcre2 PUBLIC include)
