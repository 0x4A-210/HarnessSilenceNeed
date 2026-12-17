cmake_minimum_required(VERSION 3.10)
project(libxml2 C)
add_library(libxml2 src/libxml2_core.c)
target_include_directories(libxml2 PUBLIC include)
