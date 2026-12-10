/* SPDX-License-Identifier: LGPL-2.1-or-later OR (GPL-2.0-or-later WITH eCos-exception-2.0) */
/*
  This file is part of GNU libmicrohttpd.
  Copyright (C) 2016-2025 Karlson2k (Evgeny Grin)

  GNU libmicrohttpd is free software; you can redistribute it and/or
  modify it under the terms of the GNU Lesser General Public
  License as published by the Free Software Foundation; either
  version 2.1 of the License, or (at your option) any later version.

  GNU libmicrohttpd is distributed in the hope that it will be useful,
  but WITHOUT ANY WARRANTY; without even the implied warranty of
  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU
  Lesser General Public License for more details.

  Alternatively, you can redistribute GNU libmicrohttpd and/or
  modify it under the terms of the GNU General Public License as
  published by the Free Software Foundation; either version 2 of
  the License, or (at your option) any later version, together
  with the eCos exception, as follows:

    As a special exception, if other files instantiate templates or
    use macros or inline functions from this file, or you compile this
    file and link it with other works to produce a work based on this
    file, this file does not by itself cause the resulting work to be
    covered by the GNU General Public License. However the source code
    for this file must still be made available in accordance with
    section (3) of the GNU General Public License v2.

    This exception does not invalidate any other reasons why a work
    based on this file might be covered by the GNU General Public
    License.

  You should have received copies of the GNU Lesser General Public
  License and the GNU General Public License along with this library;
  if not, see <https://www.gnu.org/licenses/>.
*/

/**
 * @file src/include/mhd_sys_options.h
 * @brief  additional automatic macros for mhd_config.h
 * @author Karlson2k (Evgeny Grin)
 *
 * This file includes mhd_config.h and adds automatic macros based on values
 * in mhd_config.h, compiler built-in macros and commandline-defined macros
 * (but not based on values defined in other headers). Works also as a guard
 * to prevent double inclusion of mhd_config.h
 *
 * This file must be included always before other headers as this header
 * defines macros that control behaviour of other included headers.
 */

#ifndef MHD_SYS_OPTIONS_H
#define MHD_SYS_OPTIONS_H 1

#if defined(MICROHTTPD2_H) || defined(MICROHTTPD2_PORTABILITY_H)
#  error the header "mhd_sys_options.h" must be included before any other header
#endif

#ifndef HAVE_CONFIG_H
#  ifndef _MSC_VER
#    error HAVE_CONFIG_H must be defined
#  endif
#endif

#ifdef _WIN64
/* workaround for some broken compilers */
#  ifndef _WIN32
#    define _WIN32 1
#  endif
#endif

#include "mhd_config.h"

#ifdef HAVE_ATTR_VISIBILITY_DEFAULT
#  define MHD_VISIBILITY_EXTERN __attribute__((visibility ("default")))
#else
#  define MHD_VISIBILITY_EXTERN         /* empty */
#endif

#if !defined(_WIN32) || \
  (!defined(DLL_EXPORT)     /* Defined by libtool for shared version */ \
  && !defined(MHD_W32DLL) /* Defined by MS VS projects for MHD DLL */)
#  define MHD_EXPORTED  /* empty */
#else
#  define MHD_EXPORTED __declspec(dllexport)
#endif

#if defined(HAVE_ATTR_USED) \
  && (defined(PIC) || defined(DLL_EXPORT) || defined(MHD_W32DLL))
/* Used externally, only for functions in shared library */
#  define MHD_EXTERN_USED __attribute__((used))
#else
#  define MHD_EXTERN_USED       /* empty */
#endif

#if defined(HAVE_ATTR_EXTERN_VISIBLE) \
  && (defined(PIC) || defined(DLL_EXPORT) || defined(MHD_W32DLL))
#  define mhd_EXTERNALLY_ACCESSIBLE __attribute__ ((externally_visible))
#else
#  define mhd_EXTERNALLY_ACCESSIBLE     /* empty */
#endif

#if defined(MHD_EXTERN_) && defined(BUILDING_MHD_LIB)
#  undef MHD_EXTERN_
#endif /* MHD_EXTERN_ && BUILDING_MHD_LIB */

#ifndef MHD_EXTERN_
#  ifdef BUILDING_MHD_LIB
/* Building MHD itself */
#    define MHD_EXTERN_ \
            extern MHD_VISIBILITY_EXTERN MHD_EXPORTED \
            mhd_EXTERNALLY_ACCESSIBLE MHD_EXTERN_USED
#  else  /* ! BUILDING_MHD_LIB */
/* Test or example code, using MHD as a library */
#    define MHD_EXTERN_ extern
#  endif /* ! BUILDING_MHD_LIB */
#endif  /* ! MHD_EXTERN_ */

#ifdef HAVE_ATTR_VISIBILITY_HIDDEN
/* To be used with internal non-static functions, that can be potentially used
 * externally via function pointers */
#  define MHD_VISIBILITY_HIDDEN __attribute__((visibility ("hidden")))
#else
/* To be used with internal non-static functions, that can be potentially used
 * externally via function pointers */
#  define MHD_VISIBILITY_HIDDEN         /* empty */
#endif

#ifdef HAVE_ATTR_VISIBILITY_INTERNAL
/* To be used with internal non-static functions */
#  define MHD_VISIBILITY_INTERNAL __attribute__((visibility ("internal")))
#else
/* To be used with internal non-static functions */
#  define MHD_VISIBILITY_INTERNAL MHD_VISIBILITY_HIDDEN
#endif

/* To be used with internal non-static functions */
#define MHD_INTERNAL MHD_VISIBILITY_INTERNAL

#ifdef HAVE_ATTR_PURE
#  define MHD_FN_PURE_ __attribute__((pure))
#else
#  define MHD_FN_PURE_  /* empty */
#endif

#ifdef HAVE_ATTR_CONST
#  define MHD_FN_CONST_ __attribute__((const))
#else
#  define MHD_FN_CONST_ MHD_FN_PURE_
#endif

#ifdef HAVE_ATTR_WARN_UNUSED_RES
#  define MHD_FN_MUST_CHECK_RESULT_ __attribute__ ((warn_unused_result))
#else
#  define MHD_FN_MUST_CHECK_RESULT_     /* empty */
#endif

#ifdef HAVE_ATTR_RET_NONNULL
#  define MHD_FN_RETURNS_NONNULL_ __attribute__ ((returns_nonnull))
#else
#  define MHD_FN_RETURNS_NONNULL_       /* empty */
#endif

#ifdef HAVE_ATTR_NONNULL_NUM
#  define MHD_FN_PAR_NONNULL_(param_num) __attribute__ ((nonnull (param_num)))
#else
#  define MHD_FN_PAR_NONNULL_(param_num)        /* empty */
#endif

#ifdef HAVE_ATTR_NONNULL
#  define MHD_FN_PAR_NONNULL_ALL_ __attribute__ ((nonnull))
#else
#  define MHD_FN_PAR_NONNULL_ALL_       /* empty */
#endif

#ifdef HAVE_ATTR_NONNULL_IF_NONZERO
#  define MHD_FN_PAR_NONNULL_IF_NONZERO_(ptr_num, size_num) \
          __attribute__ ((nonnull_if_nonzero (ptr_num, size_num)))
#else
#  define MHD_FN_PAR_NONNULL_IF_NONZERO_(ptr_num, size_num)     /* empty */
#endif

#ifdef HAVE_ATTR_ACCESS_READ
#  define MHD_FN_PAR_IN_(param_num) \
          __attribute__ ((access (read_only,param_num)))
#else
#  define MHD_FN_PAR_IN_(param_num)     /* empty */
#endif

#ifdef HAVE_ATTR_ACCESS_READ_SIZE
#  define MHD_FN_PAR_IN_SIZE_(param_num, size_num) \
          __attribute__ ((access (read_only,param_num,size_num)))
#else
#  define MHD_FN_PAR_IN_SIZE_(param_num, size_num)      /* empty */
#endif

#ifdef HAVE_ATTR_ACCESS_READ_WRITE
#  define MHD_FN_PAR_OUT_(param_num) \
          __attribute__ ((access (write_only,param_num)))
#else
#  define MHD_FN_PAR_OUT_(param_num)    /* empty */
#endif

#ifdef HAVE_ATTR_ACCESS_WRITE
#  define MHD_FN_PAR_OUT_SIZE_(param_num, size_num) \
          __attribute__ ((access (write_only,param_num,size_num)))
#else
#  define MHD_FN_PAR_OUT_SIZE_(param_num, size_num)     /* empty */
#endif

#ifdef HAVE_ATTR_ACCESS_READ_WRITE
#  define MHD_FN_PAR_INOUT_(param_num) \
          __attribute__ ((access (read_write,param_num)))
#else
#  define MHD_FN_PAR_INOUT_(param_num)  /* empty */
#endif

#ifdef HAVE_ATTR_ACCESS_READ_WRITE_SIZE
#  define MHD_FN_PAR_INOUT_SIZE_(param_num, size_num) \
          __attribute__ ((access (read_write,param_num,size_num)))
#else
#  define MHD_FN_PAR_INOUT_SIZE_(param_num, size_num)   /* empty */
#endif

#ifdef HAVE_ATTR_FD_ARG_READ
#  define MHD_FN_PAR_FD_READ_(param_num) \
          __attribute__ ((fd_arg_read (param_num)))
#else
#  define MHD_FN_PAR_FD_READ_(param_num)        /* empty */
#endif

#ifdef HAVE_ATTR_NULL_TERM_STR
#  define MHD_FN_PAR_CSTR_(param_num) \
          __attribute__ ((null_terminated_string_arg (param_num)))
#else
#  define MHD_FN_PAR_CSTR_(param_num)   /* empty */
#endif

#ifdef HAVE_FUNC_PARAM_ARR_STATIC_FIXED
#  define MHD_FN_PAR_FIX_ARR_SIZE_(size)  static (size)
#else
#  define MHD_FN_PAR_FIX_ARR_SIZE_(size)  size
#endif

#ifdef HAVE_FUNC_PARAM_ARR_STATIC_VAR
#  define MHD_FN_PAR_DYN_ARR_SIZE_(size)  static (size)
#else
#  define MHD_FN_PAR_DYN_ARR_SIZE_(size)  1
#endif

#ifdef HAVE_ATTR_FUNC_ASSUME_ALIGNED
#  define mhd_FN_RET_ALIGNED(align) __attribute__((assume_aligned (align)))
#else
#  define mhd_FN_RET_ALIGNED(align)     /* empty */
#endif

#ifdef HAVE_ATTR_FUNC_ALLOC_SIZE
/**
 * Indicates that returned pointer points to object with the size specified
 * by parameter number @a param_num.
 */
#  define mhd_FN_RET_SIZED(param_num) __attribute__((alloc_size (param_num)))
#else
/**
 * Indicates that returned pointer points to object with the size specified
 * by parameter number @a param_num.
 */
#  define mhd_FN_RET_SIZED(param_num)   /* empty */
#endif

#ifdef HAVE_ATTR_FUNC_MALLOC
/**
 * Indicates that returned pointer is unique and does not alias any other
 * pointers.
 */
#  define mhd_FN_RET_UNALIASED __attribute__((malloc))
#else
/**
 * Indicates that returned pointer is unique and does not alias any other
 * pointers.
 */
#  define mhd_FN_RET_UNALIASED  /* empty */
#endif

#ifdef HAVE_ATTR_FUNC_MALLOC_DEALLOC
/**
 * Indicates that function creates the object that must be destructed by
 * another function @a destructor.
 */
#  define mhd_FN_OBJ_CONSTRUCTOR(destructor) \
          __attribute__((malloc (destructor)))
#else
/**
 * Indicates that function creates the object that must be destructed by
 * another function @a destructor.
 */
#  define mhd_FN_OBJ_CONSTRUCTOR(destructor)    /* empty */
#endif

#ifdef HAVE_ATTR_ENUM_EXTNS_CLOSED
#  define MHD_FIXED_ENUM_ __attribute__((enum_extensibility (closed)))
#else
#  define MHD_FIXED_ENUM_       /* empty */
#endif

#ifdef HAVE_ATTR_FLAG_ENUM
#  define MHD_FLAGS_ENUM_ __attribute__((flag_enum))
#else
#  define MHD_FLAGS_ENUM_       /* empty */
#endif /* MHD_FLAGS_ENUM_ */

#define MHD_FIXED_FLAGS_ENUM_ MHD_FIXED_ENUM_ MHD_FLAGS_ENUM_

/* 'inline' and 'restrict' are defined in mhd_config.h if needed */
#define MHD_INLINE inline

#define MHD_RESTRICT restrict

#ifdef BUILDING_MHD_LIB
#  define MHD_FIXED_ENUM_APP_SET_ /* empty */ /* handle unknown values set by the app */
#else
#  define MHD_FIXED_ENUM_APP_SET_ MHD_FIXED_ENUM_
#endif

#ifdef BUILDING_MHD_LIB
#  define MHD_FLAGS_ENUM_APP_SET_ MHD_FLAGS_ENUM_
#else
#  define MHD_FLAGS_ENUM_APP_SET_ MHD_FLAGS_ENUM_
#endif

#ifdef BUILDING_MHD_LIB
#  define MHD_FIXED_FLAGS_ENUM_APP_SET_ MHD_FLAGS_ENUM_ /* handle unknown values set by the app */
#else
#  define MHD_FIXED_FLAGS_ENUM_APP_SET_ MHD_FIXED_FLAGS_ENUM_
#endif

#ifdef BUILDING_MHD_LIB
#  define MHD_FIXED_ENUM_MHD_SET_ MHD_FIXED_ENUM_
#else
#  define MHD_FIXED_ENUM_MHD_SET_ /* empty */ /* enum can be extended in next MHD versions */
#endif

#ifdef BUILDING_MHD_LIB
#  define MHD_FLAGS_ENUM_MHD_SET_ MHD_FLAGS_ENUM_
#else
#  define MHD_FLAGS_ENUM_MHD_SET_ MHD_FLAGS_ENUM_
#endif

#ifdef BUILDING_MHD_LIB
#  define MHD_FIXED_FLAGS_ENUM_MHD_SET_ MHD_FIXED_FLAGS_ENUM_
#else
#  define MHD_FIXED_FLAGS_ENUM_MHD_SET_ MHD_FLAGS_ENUM_ /* enum can be extended in next MHD versions */
#endif

#ifdef BUILDING_MHD_LIB
#  define MHD_FIXED_ENUM_MHD_APP_SET_ /* empty */ /* handle unknown values set by the app */
#else
#  define MHD_FIXED_ENUM_MHD_APP_SET_ /* empty */ /* enum can be extended in next MHD versions */
#endif

#ifdef BUILDING_MHD_LIB
#  define MHD_FLAGS_ENUM_MHD_APP_SET_ MHD_FLAGS_ENUM_
#else
#  define MHD_FLAGS_ENUM_MHD_APP_SET_ MHD_FLAGS_ENUM_
#endif

#ifdef BUILDING_MHD_LIB
#  define MHD_FIXED_FLAGS_ENUM_MHD_APP_SET_ MHD_FLAGS_ENUM_ /* handle unknown values set by the app */
#else
#  define MHD_FIXED_FLAGS_ENUM_MHD_APP_SET_ MHD_FLAGS_ENUM_ /* enum can be extended in next MHD versions */
#endif

// TODO: support warnings mute
#ifdef HAVE_ENUM_BASE_TYPE_WARNLESS
#  define mhd_USE_ENUM_BASE_T   1
#endif
#ifdef mhd_USE_ENUM_BASE_T
#  define mhd_ENUM_BASE_T(fixed_type) : fixed_type
#else
#  define mhd_ENUM_BASE_T(fixed_type) /* empty */
#endif

/**
 * Automatic string with the name of the current function
 */
#if defined(HAVE___FUNC__)
#  define MHD_FUNC_       __func__
#  define MHD_HAVE_MHD_FUNC_ 1
#elif defined(HAVE___FUNCTION__)
#  define MHD_FUNC_       __FUNCTION__
#  define MHD_HAVE_MHD_FUNC_ 1
#elif defined(HAVE___PRETTY_FUNCTION__)
#  define MHD_FUNC_       __PRETTY_FUNCTION__
#  define MHD_HAVE_MHD_FUNC_ 1
#else
#  define MHD_FUNC_       "**name unavailable**"
#  ifdef MHD_HAVE_MHD_FUNC_
#    undef MHD_HAVE_MHD_FUNC_
#  endif /* MHD_HAVE_MHD_FUNC_ */
#endif

/* Some platforms (FreeBSD, Solaris, W32) allow to override
   default FD_SETSIZE by defining it before including
   headers. */
#ifdef FD_SETSIZE
/* FD_SETSIZE defined in command line or in mhd_config.h */
#elif defined(_WIN32) || defined(__CYGWIN__)
/* Platform with WinSock and without overridden FD_SETSIZE */
#  ifdef _WIN64
#    define FD_SETSIZE 4096 /* Override default small value (64) */
#  else
#    define FD_SETSIZE 1024 /* Override default small value (64) */
#  endif
#else  /* !FD_SETSIZE && !W32 */
/* System default value of FD_SETSIZE is used */
#  define MHD_FD_SETSIZE_IS_DEFAULT_ 1
#endif /* !FD_SETSIZE && !W32 */

#if defined(HAVE_LINUX_SENDFILE) || defined(HAVE_FREEBSD_SENDFILE) || \
  defined(HAVE_DARWIN_SENDFILE)
/* Have any supported sendfile() function. */
#  define mhd_USE_SENDFILE 1
#endif /* HAVE_LINUX_SENDFILE || HAVE_FREEBSD_SENDFILE
          || HAVE_DARWIN_SENDFILE */

#if defined(mhd_THREADS_KIND_POSIX) || defined(mhd_THREADS_KIND_W32)
#  ifndef MHD_SUPPORT_THREADS
#    define MHD_SUPPORT_THREADS 1
#  endif
#endif /* mhd_THREADS_KIND_POSIX || mhd_THREADS_KIND_W32 */

#if defined(_WIN32) && !defined(__CYGWIN__)
/**
 * Defined if the platform is native W32.
 * Not define on Cygwin.
 */
#  define mhd_W32_NATIVE        1
#endif
/**
 * Macro to drop 'const' qualifier from pointer.
 * Try to avoid compiler warning.
 * To be used *only* to deal with broken external APIs, which require non-const
 * pointer to unmodifiable data.
 * Must not be used to transform pointers for internal MHD needs.
 */
#ifdef HAVE_UINTPTR_T
#  define mhd_DROP_CONST(ptr)  ((void *) ((uintptr_t) ((const void *) (ptr))))
#elif defined(HAVE_INTPTR_T)
#  define mhd_DROP_CONST(ptr)  ((void *) ((intptr_t) ((const void *) (ptr))))
#else
#  define mhd_DROP_CONST(ptr)  ((void *) ((const void *) (ptr)))
#endif

/**
 * Cast signed integer to pointer
 */
#if defined(HAVE_INTPTR_T)
#  define mhd_INT_TO_PTR(i)  ((void *) ((intptr_t) (i)))
#else
#  define mhd_INT_TO_PTR(i)  ((void *) (i))
#endif

/**
 * Cast unsigned integer to pointer
 */
#if defined(HAVE_UINTPTR_T)
#  define mhd_UINT_TO_PTR(i)  ((void *) ((uintptr_t) (i)))
#else
#  define mhd_UINT_TO_PTR(i)  ((void *) (i))
#endif

/**
 * Cast a pointer to an integer
 *
 * The result type is platform-dependent and may be signed.
 */
#if defined(HAVE_UINTPTR_T)
#  define mhd_PTR_TO_INT(p)  ((uintptr_t)    ((const void*)(p)))
#elif defined(HAVE_INTPTR_T)
#  define mhd_PTR_TO_INT(p)  ((intptr_t)     ((const void*)(p)))
#elif (0 != SIZEOF_VOIDP) && (SIZEOF_VOIDP == SIZEOF_UNSIGNED_LONG)
#  define mhd_PTR_TO_INT(p)  ((unsigned long)((const void*)(p)))
#elif (0 != SIZEOF_VOIDP) && (SIZEOF_VOIDP == SIZEOF_UNSIGNED_INT)
#  define mhd_PTR_TO_INT(p)  ((unsigned int) ((const void*)(p)))
#else
#  define mhd_PTR_TO_INT(p)  ((unsigned long long)((const void*)(p)))
#endif


/* *************************************************************** *
 *     Macros to enable various features in the system headers     *
 * *************************************************************** */


#if defined(OS390)
#  define _OPEN_THREADS
#  define _OPEN_SYS_SOCK_IPV6
#  define _OPEN_MSGQ_EXT
#  define _LP64
#endif

#if defined(_WIN32) && !defined(__CYGWIN__)
/* Declare POSIX-compatible names */
#  define _CRT_DECLARE_NONSTDC_NAMES 1
/* Do not warn about POSIX name usage */
#  define _CRT_NONSTDC_NO_WARNINGS 1
#  ifndef _WIN32_WINNT
#    define _WIN32_WINNT 0x0600
#  else /* _WIN32_WINNT */
#    if _WIN32_WINNT < 0x0501
#      error "Headers for Windows XP or later are required"
#    endif /* _WIN32_WINNT < 0x0501 */
#  endif /* _WIN32_WINNT */
#  ifndef WIN32_LEAN_AND_MEAN
/* Do not include unneeded parts of W32 headers. */
#    define WIN32_LEAN_AND_MEAN 1
#  endif /* !WIN32_LEAN_AND_MEAN */
#endif /* _WIN32 && ! __CYGWIN__ */

#if defined(__MINGW32__)
#  ifndef __USE_MINGW_ANSI_STDIO
#    define __USE_MINGW_ANSI_STDIO 0 /* Force use native printf, the code is well-adapted */
#  endif
#endif

#if defined(__VXWORKS__) || defined(__vxworks) || defined(OS_VXWORKS)
#  define RESTRICT __restrict__
#endif /* __VXWORKS__ || __vxworks || OS_VXWORKS */

#if defined(__linux__) && \
  (defined(HAVE_SENDFILE64) || defined(HAVE_LSEEK64) || defined(HAVE_PREAD64))
#  if !defined(_LARGEFILE64_SOURCE)
/* On Linux, special macro is required to enable definitions of some xxx64 functions */
#    define _LARGEFILE64_SOURCE 1
#  endif
#endif

#ifdef HAVE_C11_GMTIME_S
/* Special macro is required to enable C11 definition of gmtime_s() function */
#  define __STDC_WANT_LIB_EXT1__ 1
#endif /* HAVE_C11_GMTIME_S */

#if defined(__sun) || defined(__illumos__)
#  ifndef _REENTRANT
#    define _REENTRANT  1 /* Could be optional, given that POSIX_C_SOURCE is defined */
#  endif
#endif

#ifndef _MSC_FULL_VER
#  define mhd_DATA_TRUNCATION_RUNTIME_CHECK_DISABLE /* empty */
#  define mhd_DATA_TRUNCATION_RUNTIME_CHECK_RESTORE /* empty */
#else  /* _MSC_FULL_VER */
#  define mhd_DATA_TRUNCATION_RUNTIME_CHECK_DISABLE \
          __pragma(runtime_checks("c", off))
#  define mhd_DATA_TRUNCATION_RUNTIME_CHECK_RESTORE \
          __pragma(runtime_checks("c", restore))
#endif /* _MSC_FULL_VER */


/* *************************************************************** *
 *             Additional automatic configuration macros           *
 * *************************************************************** */


/* Ensure that exactly one of the two macros is always defined */
#if defined(NDEBUG) && defined(_DEBUG)
#  error Both _DEBUG and NDEBUG are defined
#elif !defined(_DEBUG) && !defined(NDEBUG)
#  ifndef DEBUG /* Used by some toolchains */
#    define NDEBUG 1 /* Use NDEBUG by default */
#  else  /* DEBUG */
#    define _DEBUG 1 /* Non-standard macro */
#  endif /* DEBUG */
#endif /* !_DEBUG && !NDEBUG */

#if !defined(MHD_CC_OPTIMISE_FOR_SIZE) \
  && !defined(MHD_CC_OPTIMISE_FOR_SPEED)
#  if defined(__OPTIMIZE_SIZE__) || defined(__OPTIMISE_SPACE)
#    define MHD_CC_OPTIMISE_FOR_SIZE   1
#  elif defined(__OPTIMIZE__) || defined(__OPTIMISE_TIME)
#    define MHD_CC_OPTIMISE_FOR_SPEED   1
#  endif /* __OPTIMIZE__ */
#elif defined(MHD_CC_OPTIMISE_FOR_SIZE) && defined(MHD_CC_OPTIMISE_FOR_SPEED)
#  error MHD_CC_OPTIMISE_FOR_SIZE and MHD_CC_OPTIMISE_FOR_SPEED both defined.
#endif

#if defined(MHD_FAVOR_FAST_CODE) && defined(MHD_FAVOR_SMALL_CODE)
#  error MHD_FAVOR_FAST_CODE and MHD_FAVOR_SMALL_CODE are both defined.
#  error Cannot favor speed and size at the same time.
#endif /* MHD_FAVOR_FAST_CODE && MHD_FAVOR_SMALL_CODE */

/* Define MHD_FAVOR_FAST_CODE to force fast code path or
   define MHD_FAVOR_SMALL_CODE to choose compact code path */
#if !defined(MHD_FAVOR_FAST_CODE) && !defined(MHD_FAVOR_SMALL_CODE)
/* Try to guess automatically user preferences */
#  if defined(MHD_CC_OPTIMISE_FOR_SPEED)
#    define MHD_FAVOR_FAST_CODE         1
#  elif defined(MHD_CC_OPTIMISE_FOR_SIZE)
#    define MHD_FAVOR_SMALL_CODE        1
#  endif /* __OPTIMIZE__ */
#endif /* !MHD_FAVOR_FAST_CODE && !MHD_FAVOR_SMALL_CODE */

#if !defined(MHD_FAVOR_FAST_CODE) && !defined(MHD_FAVOR_SMALL_CODE)
/* Use faster code by default */
#  define MHD_FAVOR_FAST_CODE 1
#endif /* !MHD_FAVOR_FAST_CODE && !MHD_FAVOR_SMALL_CODE */

#if defined(MHD_FAVOR_SMALL_CODE) && defined(mhd_static_inline)
#  undef mhd_static_inline
#  define mhd_static_inline static inline /* give compiler more freedom */
#endif

#ifndef MHD_ASAN_ACTIVE
#  ifdef __SANITIZE_ADDRESS__
#    define MHD_ASAN_ACTIVE 1
#  elif defined(__has_feature)
#    if __has_feature (address_sanitizer)
#      define MHD_ASAN_ACTIVE 1
#    endif /* __has_feature(address_sanitizer) */
#  endif /* __has_feature */
#endif /* ! MHD_ASAN_ACTIVE */

#if defined(MHD_ASAN_ACTIVE) && defined(HAVE_SANITIZER_ASAN_INTERFACE_H) && \
  (defined(FUNC_PTRCOMPARE_CAST_WORKAROUND_WORKS) || \
  (defined(FUNC_ATTR_PTRCOMPARE_WORKS) && \
  defined(FUNC_ATTR_PTRSUBTRACT_WORKS)) || \
  defined(FUNC_ATTR_NOSANITIZE_WORKS))
#  ifndef MHD_ASAN_POISON_ACTIVE
/* User ASAN poisoning could be used */
#    warning User memory poisoning is not active
#  endif /* ! MHD_ASAN_POISON_ACTIVE */
#else  /* ! (MHD_ASAN_ACTIVE && HAVE_SANITIZER_ASAN_INTERFACE_H &&
           (FUNC_ATTR_PTRCOMPARE_WORKS || FUNC_ATTR_NOSANITIZE_WORKS))   */
#  ifdef MHD_ASAN_POISON_ACTIVE
#    error User memory poisoning is active, but conditions are not suitable
#  endif /* MHD_ASAN_POISON_ACTIVE */
#endif /* ! (MHD_ASAN_ACTIVE && HAVE_SANITIZER_ASAN_INTERFACE_H &&
           (FUNC_ATTR_PTRCOMPARE_WORKS || FUNC_ATTR_NOSANITIZE_WORKS))   */

#if !defined(mhd_W32_NATIVE)
/**
 * Indicate that suppression of SIGPIPE is required for some network
 * system calls.
 */
#  define mhd_SEND_SPIPE_SUPPRESS_NEEDED     1
#endif

#ifndef NDEBUG
#  ifndef MHD_NO_TLS_DEBUG_MESSAGES
#    ifndef mhd_USE_TLS_DEBUG_MESSAGES
/**
 * Enable debugging output on TLS library (if possible)
 */
#      define mhd_USE_TLS_DEBUG_MESSAGES    1
#    endif
#  endif
#endif

/* Manual overrides for debug-printing */

#ifndef MHD_USE_TRACE_POLLING_FDS
/* Use debug-print for FDs polling */
/* #  define MHD_USE_TRACE_POLLING_FDS 1 */
#endif

#ifndef MHD_USE_TRACE_CONN_ADD_CLOSE
/* Use debug-print for adding and closing of the connections */
/* #  define MHD_USE_TRACE_CONN_ADD_CLOSE 1 */
#endif

#ifndef MHD_USE_TRACE_SUSPEND_RESUME
/* Use debug-print for suspending and resuming of the requests */
/* #  define MHD_USE_TRACE_SUSPEND_RESUME 1 */
#endif

#ifndef MHD_AUTH_DIGEST_DEF_TIMEOUT
#  define MHD_AUTH_DIGEST_DEF_TIMEOUT 90
#endif /* ! MHD_AUTH_DIGEST_DEF_TIMEOUT */
#ifndef MHD_AUTH_DIGEST_DEF_MAX_NC
#  define MHD_AUTH_DIGEST_DEF_MAX_NC 1000
#endif /* ! MHD_AUTH_DIGEST_DEF_MAX_NC */

#ifdef MHD_SUPPORT_HTTP2
/* Note: HTTP/1.x support is mandatory in the current code */

/**
 * Defined if more than one HTTP protocol family is supported by this build
 * and therefore the protocol kind of the handles must be detected in run-time.
 */
#  define mhd_MULTI_HTTP_VER_BUILD            1
#endif /* MHD_SUPPORT_HTTP2 */

#ifndef mhd_HAVE_TLS_THREAD_CLEANUP
#  ifdef MHD_SUPPORT_OPENSSL
/**
 * If defined then mhd_tls_thread_cleanup() is a real function.
 * If not defined then mhd_tls_thread_cleanup() is an empty macro
 */
#    define mhd_HAVE_TLS_THREAD_CLEANUP         1
#  endif
#endif

#ifdef MHD_SUPPORT_HTTPS
#  ifdef MHD_SUPPORT_ACME
#    ifdef MHD_SUPPORT_GNUTLS
#      ifdef HAVE_GNUTLS_HANDSHAKE_SET_HOOK_FUNCTION
/**
 * Indicate that ACME ALPN challenge support is available in the GnuTLS backend
 */
#        define mhd_HAVE_GNUTLS_ACME      1
/* define MHD_FORCE_USE_MHD_CLIENTHELLO_BODY_PARSE to always use MHD internal
   parser for ClientHello body instead of all TLS backend parsers */
/* define MHD_FORCE_USE_GNUTLS_MHD_CLIENTHELLO_BODY_PARSE to use MHD internal
   parser for ClientHello body instead of GnuTLS parser */
#        if defined(MHD_FORCE_USE_MHD_CLIENTHELLO_BODY_PARSE) \
  && !defined(MHD_FORCE_USE_GNUTLS_MHD_CLIENTHELLO_BODY_PARSE)
/**
 * Use MHD internal parser for ClientHello body instead of GnuTLS parser
 */
#          define MHD_FORCE_USE_GNUTLS_MHD_CLIENTHELLO_BODY_PARSE 1
#        endif
#        if !defined(HAVE_GNUTLS_EXT_RAW_PARSE) || \
  defined(MHD_FORCE_USE_GNUTLS_MHD_CLIENTHELLO_BODY_PARSE)
#          ifndef mhd_HAVE_TLS_MHD_CLIENTHELLO_BODY_PARSE
/**
 * MHD internal parser for ClientHello body is available
 */
#            define mhd_HAVE_TLS_MHD_CLIENTHELLO_BODY_PARSE  1
#          endif /* ! mhd_HAVE_TLS_MHD_CLIENTHELLO_BODY_PARSE */
#        else  /* HAVE_GNUTLS_EXT_RAW_PARSE
                  && ! MHD_FORCE_USE_GNUTLS_MHD_CLIENTHELLO_BODY_PARSE */
/**
 * Use GnuTLS parser for ClientHello body
 */
#          define mhd_USE_GNUTLS_EXT_RAW_PARSE 1
#        endif /* HAVE_GNUTLS_EXT_RAW_PARSE
                  && ! MHD_FORCE_USE_GNUTLS_MHD_CLIENTHELLO_BODY_PARSE */
#      endif /* HAVE_GNUTLS_HANDSHAKE_SET_HOOK_FUNCTION */
#    endif /* MHD_SUPPORT_GNUTLS */
#    ifdef MHD_SUPPORT_OPENSSL
#      ifndef MHD_NO_OPENSSL_ACME_ALPN
/**
 * Indicate that ACME ALPN challenge support is available in the OpenSSL backend
 */
#        define mhd_HAVE_OPENSSL_ACME      1
/* define MHD_FORCE_USE_MHD_CLIENTHELLO_BODY_PARSE to always use MHD internal
   parser for ClientHello body instead of all TLS backend parsers */
/* define MHD_FORCE_USE_OPENSSL_MHD_CLIENTHELLO_BODY_PARSE to use MHD internal
   parser for ClientHello body instead of OpenSSL parser */
#        if defined(MHD_FORCE_USE_MHD_CLIENTHELLO_BODY_PARSE) \
  && !defined(MHD_FORCE_USE_OPENSSL_MHD_CLIENTHELLO_BODY_PARSE)
/**
 * Use MHD internal parser for ClientHello body instead of OpenSSL parser
 */
#          define MHD_FORCE_USE_OPENSSL_MHD_CLIENTHELLO_BODY_PARSE 1
#        endif
#        ifndef MHD_FORCE_USE_OPENSSL_MHD_CLIENTHELLO_BODY_PARSE
#          define mhd_USE_OPENSSL_CLIENT_HELLO_GET0_EXT 1
#        endif /* ! MHD_FORCE_USE_OPENSSL_MHD_CLIENTHELLO_BODY_PARSE */
#        ifndef mhd_USE_OPENSSL_CLIENT_HELLO_GET0_EXT
#          ifndef mhd_HAVE_TLS_MHD_CLIENTHELLO_BODY_PARSE
#            define mhd_HAVE_TLS_MHD_CLIENTHELLO_BODY_PARSE  1
#          endif /* ! mhd_HAVE_TLS_MHD_CLIENTHELLO_BODY_PARSE */
#        endif /* MHD_FORCE_USE_OPENSSL_MHD_CLIENTHELLO_BODY_PARSE */
#      endif /* MHD_NO_OPENSSL_ACME_ALPN */
#    endif /* MHD_SUPPORT_OPENSSL */
#  else  /* ! MHD_SUPPORT_ACME */
#    ifdef MHD_FORCE_USE_MHD_CLIENTHELLO_BODY_PARSE
#      undef MHD_FORCE_USE_MHD_CLIENTHELLO_BODY_PARSE
#    endif
#    ifdef MHD_FORCE_USE_GNUTLS_MHD_CLIENTHELLO_BODY_PARSE
#      undef MHD_FORCE_USE_GNUTLS_MHD_CLIENTHELLO_BODY_PARSE
#    endif
#    ifdef MHD_FORCE_USE_OPENSSL_MHD_CLIENTHELLO_BODY_PARSE
#      undef MHD_FORCE_USE_OPENSSL_MHD_CLIENTHELLO_BODY_PARSE
#    endif
#  endif /* ! MHD_SUPPORT_ACME */
#endif /* MHD_SUPPORT_HTTPS */

#if defined(MHD_SUPPORT_HTTPS) && defined(MHD_SUPPORT_ACME) && \
  (defined(mhd_HAVE_GNUTLS_ACME) || defined(mhd_HAVE_OPENSSL_ACME))
/**
 * Have support for ACME ALPN challenge
 * @warning If MHD_SUPPORT_ACME is enabled but this macros is not defined then
 *          application API for ACME ALPN is available but it will fail
 *          at runtime
 */
#  define mhd_HAVE_TLS_ACME  1
#endif


/* Eclipse parse compatibility */
#ifdef __CDT_PARSER__
#  undef MHD_NORETURN_
#  define MHD_NORETURN_ __attribute__((__noreturn__))
#  undef mhd_FALLTHROUGH
#  define mhd_FALLTHROUGH ((void) 0)
#  undef _Atomic
#  define _Atomic /* empty */
#  undef MHD_HAVE_C_CONSTEXPR
#  if defined(__STDC_VERSION__) && (__STDC_VERSION__ >= 202311)
#    define bool    _Bool
#    define true    1
#    define false   0
#  elif defined __has_include
#    if __has_include (<stdbool.h>)
#      define HAVE_STDBOOL_H    1
#    endif
#  endif
#  define mhd_ENUM_BASE_T(base) /* nothing */
#  if ((__STDC_VERSION__ + 0) >= 202311)
#    define alignof _Alignof
#  endif
#  define __auto_type auto
#endif

/* Avoid interference with third-party headers */
#ifdef HAVE_CONFIG_H
#  undef HAVE_CONFIG_H
#endif

#endif /* MHD_SYS_OPTIONS_H */
