CC ?= gcc
CFLAGS += -Iinclude
LIB = libdnsmasq.a
SRCS = src/dnsmasq_core.c
OBJS = $(SRCS:.c=.o)
all: $(LIB)
$(LIB): $(OBJS)
	ar rcs $@ $^
%.o: %.c
	$(CC) $(CFLAGS) -c $< -o $@
clean:
	rm -f $(OBJS) $(LIB)
