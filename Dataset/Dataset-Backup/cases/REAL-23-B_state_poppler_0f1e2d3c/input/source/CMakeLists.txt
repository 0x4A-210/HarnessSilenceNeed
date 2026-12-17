cmake_minimum_required(VERSION 3.10)
project(poppler C)
add_library(poppler src/poppler_core.c)
target_include_directories(poppler PUBLIC include)
