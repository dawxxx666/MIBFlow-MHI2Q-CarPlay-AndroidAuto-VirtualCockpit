/*
 * mibflow_slot - the cluster-screen slot (MIBFlow 2.5.0).
 *
 *   mibflow_slot <port> <program> [args...]
 *
 * Binds and listens on 127.0.0.1:<port> WITHOUT SO_REUSEADDR and then becomes <program>
 * (execv). The listening socket is inherited (no FD_CLOEXEC), so the port stays taken for as
 * long as the last copy of that descriptor is open: normally the lifetime of <program>. The
 * kernel closes it when the process ends for any reason - there is nothing to "recover".
 * Both cluster renderers (CarPlay and Android Auto) are started only through this program
 * with the same port, so the second one cannot start while the first one holds it.
 *
 * Fail closed: when the port cannot be taken for ANY reason, <program> is not started.
 *
 * Exit codes: 75 = slot busy (EADDRINUSE), 76 = slot error (program not started),
 *             64 = usage, 127 = exec failed (the port is released by the exit).
 * Nobody ever accept()s on the socket; it is loopback-only.
 *
 * Original MIBFlow code, GPL-3.0.
 */
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/types.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>

#define EX_BUSY  75
#define EX_SLOT  76
#define EX_USAGE 64
#define EX_EXEC  127

static int fail(int code, const char *what)
{
    fprintf(stderr, "mibflow_slot: %s: %s\n", what, strerror(errno));
    return code;
}

int main(int argc, char **argv)
{
    struct sockaddr_in sa;
    char *end = NULL;
    long port;
    int fd, flags;

    if (argc < 3) {
        fprintf(stderr, "usage: mibflow_slot <port> <program> [args...]\n");
        return EX_USAGE;
    }
    port = strtol(argv[1], &end, 10);
    if (end == argv[1] || *end != '\0' || port < 1024 || port > 65535) {
        fprintf(stderr, "mibflow_slot: bad port '%s'\n", argv[1]);
        return EX_USAGE;
    }

    fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0) return fail(EX_SLOT, "socket");
    /* 0..2 are the renderer's stdio; a slot descriptor there could be closed or reused */
    if (fd <= 2) {
        int hi = fcntl(fd, F_DUPFD, 3);
        if (hi < 0) return fail(EX_SLOT, "fcntl(F_DUPFD)");
        close(fd);
        fd = hi;
    }

    memset(&sa, 0, sizeof(sa));
    sa.sin_family = AF_INET;
    sa.sin_port = htons((unsigned short)port);
    sa.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    if (bind(fd, (struct sockaddr *)&sa, sizeof(sa)) < 0) {
        if (errno == EADDRINUSE) {
            fprintf(stderr, "mibflow_slot: port %ld busy; %s not started\n", port, argv[2]);
            return EX_BUSY;
        }
        return fail(EX_SLOT, "bind");
    }
    if (listen(fd, 1) < 0) return fail(EX_SLOT, "listen");

    flags = fcntl(fd, F_GETFD);
    if (flags < 0) return fail(EX_SLOT, "fcntl(F_GETFD)");
    if (fcntl(fd, F_SETFD, flags & ~FD_CLOEXEC) < 0) return fail(EX_SLOT, "fcntl(F_SETFD)");
    flags = fcntl(fd, F_GETFD);
    if (flags < 0 || (flags & FD_CLOEXEC)) {
        fprintf(stderr, "mibflow_slot: descriptor would not survive exec\n");
        return EX_SLOT;
    }

    execv(argv[2], argv + 2);
    return fail(EX_EXEC, argv[2]);
}
