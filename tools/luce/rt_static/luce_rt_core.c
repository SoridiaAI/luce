// Standalone static core runtime for Luce native x86-64 binaries.
// Compiled with GNU GCC (-O3 -fPIC -ftls-model=initial-exec -ffunction-sections -fdata-sections).
#define _GNU_SOURCE
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <signal.h>
#include <sys/mman.h>
#include <pthread.h>

extern char **environ;

// Process-wide globals
int32_t __luce_argc = 0;
char **__luce_argv = NULL;
char **__luce_environ = NULL;
const uint64_t __luce_arena_cap = 1048576ULL; // 1 MiB
__attribute__((weak)) uint64_t __luce_buf_empty[4] = {0, 0, 0, 0};

// RtRoot: 128 x u64 (1024 B), 64-byte aligned (std/rt/mem.luce)
__attribute__((aligned(64)))
uint64_t __luce_rt_root[128] = {0};

// Thread-local runtime state
__attribute__((aligned(16)))
_Thread_local uint64_t __luce_rt_tls[64] = {0};
_Thread_local uint64_t __luce_tls_tid = 0;
_Thread_local uint64_t __luce_arena_base = 0;
_Thread_local uint64_t __luce_arena_wm = 0;
_Thread_local void *__luce_arena_drops = NULL;
_Thread_local uint64_t __luce_heap_allocs = 0;
_Thread_local uint64_t __luce_heap_bytes = 0;
_Thread_local uint64_t __luce_heap_deadline = UINT64_MAX;
_Thread_local uint64_t __luce_buffer_copies = 0;
_Thread_local uint64_t __luce_copy_deadline = UINT64_MAX;
_Thread_local uint64_t __luce_steps_left = UINT64_MAX;
_Thread_local uint64_t __luce_active_scope = 0;
_Thread_local uint64_t __luce_fail = 0;
_Thread_local void *__luce_dead_head = NULL;
_Thread_local uint8_t __luce_draining = 0;
_Thread_local uint8_t __luce_altstack_done = 0;

// Address getters
void *luce_dev_argc_address(void) { return &__luce_argc; }
void *luce_dev_argv_address(void) { return &__luce_argv; }
void *luce_dev_environ_address(void) { return &__luce_environ; }
void *luce_dev_buf_empty_address(void) { return &__luce_buf_empty; }
void *luce_dev_arena_cap_address(void) { return (void *)&__luce_arena_cap; }
void *luce_dev_rt_root_address(void) { return &__luce_rt_root; }
void *luce_dev_rt_tls_address(void) { return &__luce_rt_tls; }
void *luce_dev_tls_tid_address(void) { return &__luce_tls_tid; }
void *luce_dev_arena_base_address(void) { return &__luce_arena_base; }
void *luce_dev_arena_wm_address(void) { return &__luce_arena_wm; }
void *luce_dev_arena_drops_address(void) { return &__luce_arena_drops; }
void *luce_dev_heap_allocs_address(void) { return &__luce_heap_allocs; }
void *luce_dev_heap_bytes_address(void) { return &__luce_heap_bytes; }
void *luce_dev_heap_deadline_address(void) { return &__luce_heap_deadline; }
void *luce_dev_buffer_copies_address(void) { return &__luce_buffer_copies; }
void *luce_dev_copy_deadline_address(void) { return &__luce_copy_deadline; }
void *luce_dev_steps_left_address(void) { return &__luce_steps_left; }
void *luce_dev_active_scope_address(void) { return &__luce_active_scope; }
void *luce_dev_fail_address(void) { return &__luce_fail; }
void *luce_dev_dead_head_address(void) { return &__luce_dead_head; }
void *luce_dev_draining_address(void) { return &__luce_draining; }

// Runtime state table matching std/rt/mem.luce STATE_*
uint64_t luce_dev_rt_state_get(uint8_t slot) {
    switch (slot) {
        case 0: return __luce_arena_base;
        case 1: return __luce_arena_wm;
        case 2: return __luce_arena_cap;
        case 3: return (uint64_t)(uintptr_t)__luce_arena_drops;
        case 4: return __luce_heap_allocs;
        case 5: return __luce_heap_deadline;
        case 9: return (uint64_t)(uint32_t)__luce_argc;
        case 10: return (uint64_t)(uintptr_t)__luce_argv;
        case 13: return __luce_heap_bytes;
        case 14: return __luce_buffer_copies;
        case 15: return __luce_copy_deadline;
        case 16: return (uint64_t)(uintptr_t)(__luce_environ ? __luce_environ : environ);
        case 17: return __luce_active_scope;
        default: return 0;
    }
}

void luce_dev_rt_state_set(uint8_t slot, uint64_t val) {
    switch (slot) {
        case 0: __luce_arena_base = val; break;
        case 1: __luce_arena_wm = val; break;
        case 3: __luce_arena_drops = (void *)(uintptr_t)val; break;
        case 4: __luce_heap_allocs = val; break;
        case 5: __luce_heap_deadline = val; break;
        case 9: __luce_argc = (int32_t)val; break;
        case 10: __luce_argv = (char **)(uintptr_t)val; break;
        case 13: __luce_heap_bytes = val; break;
        case 14: __luce_buffer_copies = val; break;
        case 15: __luce_copy_deadline = val; break;
        case 16: __luce_environ = (char **)(uintptr_t)val; break;
        case 17: __luce_active_scope = val; break;
        default: break;
    }
}

// Traps & blame
static void luce_trap_die(const char *kind, const void *site) __attribute__((noreturn));
static void luce_trap_die(const char *kind, const void *site) {
    (void)site;
    fprintf(stderr, "luce runtime trap: %s\n", kind);
    fflush(stderr);
    _exit(134);
}

void luce_dev_blame(const void *site) {
    (void)site;
}

void luce_dev_rt_trap(uint8_t code, uint64_t site) {
    (void)site;
    fprintf(stderr, "luce runtime trap: code=%u\n", (unsigned)code);
    fflush(stderr);
    _exit(134);
}

void luce_dev_trap_bounds(uint64_t idx, uint64_t len, const void *site) {
    (void)site;
    fprintf(stderr, "luce runtime trap: index out of bounds (%llu >= %llu)\n",
            (unsigned long long)idx, (unsigned long long)len);
    fflush(stderr);
    _exit(134);
}

void luce_dev_trap_bounds_check(const void *site) { luce_trap_die("bounds_check", site); }
void luce_dev_trap_arena_out_of_memory(const void *site) { luce_trap_die("arena_out_of_memory", site); }
void luce_dev_trap_heap_budget_exceeded(const void *site) { luce_trap_die("heap_budget_exceeded", site); }
void luce_dev_trap_assertion_failed(const void *site) { luce_trap_die("assertion_failed", site); }
void luce_dev_trap_division_by_zero(const void *site) { luce_trap_die("division_by_zero", site); }
void luce_dev_trap_ensures_violation(const void *site) { luce_trap_die("ensures_violation", site); }
void luce_dev_trap_requires_violation(const void *site) { luce_trap_die("requires_violation", site); }
void luce_dev_trap_integer_overflow(const void *site) { luce_trap_die("integer_overflow", site); }
void luce_dev_trap_shift_out_of_bounds(const void *site) { luce_trap_die("shift_out_of_bounds", site); }
void luce_dev_trap_utf8_boundary(const void *site) { luce_trap_die("utf8_boundary", site); }

// Cell allocator & drop drain
void *luce_dev_cell_alloc(uint64_t size, uint64_t align, const void *site) {
    if (__luce_heap_allocs >= __luce_heap_deadline) {
        luce_dev_trap_heap_budget_exceeded(site);
    }
    if (size == 0) size = 1;
    void *p = NULL;
    if (align > 16) {
        if (posix_memalign(&p, align, size) != 0) p = NULL;
    } else {
        p = malloc(size);
    }
    if (!p) luce_dev_trap_arena_out_of_memory(site);
    __luce_heap_allocs += 1;
    __luce_heap_bytes += size;
    return p;
}

void luce_dev_cell_free(void *p) {
    free(p);
}

typedef struct {
    void *ptr;
    void (*fn)(void *);
} LuceDropItem;

_Thread_local LuceDropItem *__luce_drop_buf = NULL;
_Thread_local uint64_t __luce_drop_len = 0;
_Thread_local uint64_t __luce_drop_cap = 0;
_Thread_local LuceDropItem __luce_drop_inline[64];

void luce_dev_schedule_drop(void *p, void (*fn)(void *)) {
    if (!__luce_draining) {
        __luce_draining = 1;
        fn(p);
        while (__luce_drop_len > 0) {
            __luce_drop_len--;
            LuceDropItem *arr = __luce_drop_buf ? __luce_drop_buf : __luce_drop_inline;
            LuceDropItem it = arr[__luce_drop_len];
            it.fn(it.ptr);
        }
        if (__luce_drop_buf) {
            free(__luce_drop_buf);
            __luce_drop_buf = NULL;
            __luce_drop_cap = 0;
        }
        __luce_draining = 0;
        return;
    }
    if (!__luce_drop_buf && __luce_drop_len < 64) {
        __luce_drop_inline[__luce_drop_len++] = (LuceDropItem){p, fn};
        return;
    }
    if (__luce_drop_len >= __luce_drop_cap) {
        uint64_t ncap = __luce_drop_cap ? __luce_drop_cap * 2 : 128;
        LuceDropItem *nb = (LuceDropItem *)malloc(ncap * sizeof(LuceDropItem));
        if (!nb) luce_dev_trap_arena_out_of_memory(NULL);
        if (__luce_drop_buf) {
            memcpy(nb, __luce_drop_buf, __luce_drop_len * sizeof(LuceDropItem));
            free(__luce_drop_buf);
        } else {
            memcpy(nb, __luce_drop_inline, __luce_drop_len * sizeof(LuceDropItem));
        }
        __luce_drop_buf = nb;
        __luce_drop_cap = ncap;
    }
    __luce_drop_buf[__luce_drop_len++] = (LuceDropItem){p, fn};
}

void luce_dev_cell_drop(void *p, void (*fn)(void *)) {
    luce_dev_schedule_drop(p, fn);
}

void luce_dev_schedule_clone(void *dst, void *src, void (*fn)(void *, void *)) {
    fn(dst, src);
}

// Arena drop list & restore
typedef struct LuceArenaDrop {
    struct LuceArenaDrop *next;
    uint64_t wm;
    void (*fn)(void *);
    void *obj;
} LuceArenaDrop;

void luce_dev_arena_link_drop(void *node_ptr, uint64_t wm, void (*fn)(void *), void *obj) {
    LuceArenaDrop *n = (LuceArenaDrop *)node_ptr;
    n->next = (LuceArenaDrop *)__luce_arena_drops;
    n->wm = wm;
    n->fn = fn;
    n->obj = obj;
    __luce_arena_drops = n;
}

void luce_dev_arena_restore(uint64_t wm) {
    LuceArenaDrop *cur = (LuceArenaDrop *)__luce_arena_drops;
    while (cur && cur->wm >= wm) {
        __luce_arena_drops = cur->next;
        if (cur->fn) cur->fn(cur->obj);
        cur = (LuceArenaDrop *)__luce_arena_drops;
    }
    __luce_arena_wm = wm;
}

void luce_dev_arena_foreign_exit(void) {}
void luce_dev_export_enter(void) {}
void luce_dev_export_leave(void) {}

void luce_dev_rt_run_job(uint64_t code, uint64_t env) {
    uint64_t wm = __luce_arena_wm;
    ((void (*)(uint64_t))(uintptr_t)code)(env);
    if (__luce_arena_drops != NULL) {
        luce_dev_arena_restore(wm);
    } else {
        __luce_arena_wm = wm;
    }
}

void luce_dev_rt_thread_init(void) {
    if (__luce_altstack_done) return;
    void *stk = mmap(NULL, 65536, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (stk != MAP_FAILED) {
        stack_t ss;
        ss.ss_sp = stk;
        ss.ss_flags = 0;
        ss.ss_size = 65536;
        if (sigaltstack(&ss, NULL) == 0) {
            __luce_altstack_done = 1;
        } else {
            munmap(stk, 65536);
        }
    }
}

// 3-word sret ABI thunks for str-returning std.rt functions (Luce returns 24-byte str in rax,rdx,rcx;
// legacy runtime str_* callers pass sret pointer in rdi).
__attribute__((naked)) void luce_dev_str_copy_bytes(void) {
    __asm__(
        "push %%rbx\n"
        "mov %%rdi, %%rbx\n"
        "mov %%rsi, %%rdi\n"
        "mov %%rdx, %%rsi\n"
        "mov %%rcx, %%rdx\n"
        "call luce_rt_raw_str_copy_bytes\n"
        "mov %%rax, (%%rbx)\n"
        "mov %%rdx, 8(%%rbx)\n"
        "mov %%rcx, 16(%%rbx)\n"
        "pop %%rbx\n"
        "ret\n"
        ::: "memory"
    );
}

__attribute__((naked)) void luce_dev_str_push_bytes(void) {
    __asm__(
        "push %%rbx\n"
        "mov %%rdi, %%rbx\n"
        "mov %%rsi, %%rdi\n"
        "mov %%rdx, %%rsi\n"
        "mov %%rcx, %%rdx\n"
        "mov %%r8, %%rcx\n"
        "call luce_rt_raw_str_push_bytes\n"
        "mov %%rax, (%%rbx)\n"
        "mov %%rdx, 8(%%rbx)\n"
        "mov %%rcx, 16(%%rbx)\n"
        "pop %%rbx\n"
        "ret\n"
        ::: "memory"
    );
}

__attribute__((naked)) void luce_dev_str_join(void) {
    __asm__(
        "push %%rbx\n"
        "mov %%rdi, %%rbx\n"
        "mov %%rsi, %%rdi\n"
        "mov %%rdx, %%rsi\n"
        "mov %%rcx, %%rdx\n"
        "call luce_rt_raw_str_join\n"
        "mov %%rax, (%%rbx)\n"
        "mov %%rdx, 8(%%rbx)\n"
        "mov %%rcx, 16(%%rbx)\n"
        "pop %%rbx\n"
        "ret\n"
        ::: "memory"
    );
}

__attribute__((naked)) void luce_dev_str_slice_v2(void) {
    __asm__(
        "push %%rbx\n"
        "mov %%rdi, %%rbx\n"
        "xor %%eax, %%eax\n"
        "test %%r8b, %%r8b\n"
        "setne %%al\n"
        "mov %%rsi, %%rdi\n"
        "mov %%rdx, %%rsi\n"
        "mov %%rcx, %%rdx\n"
        "mov %%eax, %%ecx\n"
        "mov %%r9, %%r8\n"
        "call luce_rt_raw_str_slice_v2\n"
        "mov %%rax, (%%rbx)\n"
        "mov %%rdx, 8(%%rbx)\n"
        "mov %%rcx, 16(%%rbx)\n"
        "pop %%rbx\n"
        "ret\n"
        ::: "memory"
    );
}

__attribute__((naked)) void luce_dev_str_char(void) {
    __asm__(
        "push %%rbx\n"
        "mov %%rdi, %%rbx\n"
        "mov %%esi, %%edi\n"
        "mov %%rdx, %%rsi\n"
        "call luce_rt_raw_str_char\n"
        "mov %%rax, (%%rbx)\n"
        "mov %%rdx, 8(%%rbx)\n"
        "mov %%rcx, 16(%%rbx)\n"
        "pop %%rbx\n"
        "ret\n"
        ::: "memory"
    );
}


// Replace an empty buffer's backing block with a fresh zeroed block of the same
// capacity, so a later zero-fill can rely on lazy zero pages instead of stores.
// Returns the new data pointer, or 0 when replacement is not safe or fails.
// The caller must only use this when the buffer length is 0.
extern void luce_dev_buf_free_sized(uint64_t addr, uint64_t cap, uint64_t elem_size);

uint64_t luce_dev_buf_rezero_empty(uint64_t data, uint64_t cap, uint64_t elem_size) {
    if (data == 0 || cap == 0 || elem_size == 0) return 0;
    if (cap >= 281474976710656ULL) return 0;
    if (elem_size > 1024ULL) return 0;
    if (cap > (UINT64_MAX - 8ULL) / elem_size) return 0;
    uint64_t bytes = cap * elem_size + 8ULL;
    // Small blocks can be recycled through the size-class cache, whose class span
    // may exceed the exact calloc size. Only replace blocks the free path returns
    // directly to the host (bytes > BUF_CACHE_CLASS_MAX = 4104).
    if (bytes <= 4104ULL) return 0;
    void *p = calloc(1, (size_t)bytes);
    if (!p) return 0;
    luce_dev_buf_free_sized(data, cap, elem_size);
    return (uint64_t)(uintptr_t)p;
}
