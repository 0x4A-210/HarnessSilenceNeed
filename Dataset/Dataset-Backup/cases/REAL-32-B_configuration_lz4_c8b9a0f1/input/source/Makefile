CC ?= gcc
CFLAGS += -Iinclude
LIB = liblz4.a
SRCS = src/lz4_core.c
OBJS = $(SRCS:.c=.o)
all: $(LIB)
$(LIB): $(OBJS)
	ar rcs $@ $^
%.o: %.c
	$(CC) $(CFLAGS) -c $< -o $@
clean:
	rm -f $(OBJS) $(LIB)
