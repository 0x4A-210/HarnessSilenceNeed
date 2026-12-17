cmake_minimum_required(VERSION 3.10)
project(curl C)
add_library(curl src/curl_core.c)
target_include_directories(curl PUBLIC include)
