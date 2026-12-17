cmake_minimum_required(VERSION 3.10)
project(libpng C)
add_library(libpng src/libpng_core.c)
target_include_directories(libpng PUBLIC include)
