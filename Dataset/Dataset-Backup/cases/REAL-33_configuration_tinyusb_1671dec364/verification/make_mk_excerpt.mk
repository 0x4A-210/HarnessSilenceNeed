tinyusb test/fuzz/make.mk @ M=853cbff468cd (2026-08-12)

# ---------------------------------------
# Common make definition for all examples
# ---------------------------------------

#-------------- TOP and EXAMPLE_PATH ------------

# Set TOP to be the path to get from the current directory (where make was
# invoked) to the top of the tree. $(lastword $(MAKEFILE_LIST)) returns
# the name of this makefile relative to where make was invoked.
THIS_MAKEFILE := $(lastword $(MAKEFILE_LIST))

# strip off /tools/top.mk to get for example ../../..
# and Set TOP to an absolute path
TOP = $(abspath $(subst make.mk,../..,$(THIS_MAKEFILE)))
