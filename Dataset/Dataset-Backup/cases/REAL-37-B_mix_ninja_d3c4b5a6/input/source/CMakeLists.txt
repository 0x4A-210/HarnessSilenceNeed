cmake_minimum_required(VERSION 3.10)
project(ninja C)
add_library(ninja src/ninja_core.c)
target_include_directories(ninja PUBLIC include)
