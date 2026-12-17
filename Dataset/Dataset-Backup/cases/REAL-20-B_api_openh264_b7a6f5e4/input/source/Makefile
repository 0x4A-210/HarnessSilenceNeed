CC ?= gcc
CFLAGS += -Iinclude
LIB = libopenh264.a
SRCS = src/openh264_core.c
OBJS = $(SRCS:.c=.o)
all: $(LIB)
$(LIB): $(OBJS)
	ar rcs $@ $^
%.o: %.c
	$(CC) $(CFLAGS) -c $< -o $@
clean:
	rm -f $(OBJS) $(LIB)
