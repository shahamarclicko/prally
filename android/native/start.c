/* The few things Android's own kit links into every library: exit and fork hooks, and thread-local
   storage as compilers use it below Android 10. Written here so the build needs no NDK. */
typedef unsigned long size;
extern int __cxa_atexit(void (*f)(void *), void *arg, void *home);
extern void __cxa_finalize(void *home);
extern int __register_atfork(void (*before)(void), void (*parent)(void), void (*child)(void), void *home);
extern int pthread_key_create(unsigned *key, void (*drop)(void *));
extern int pthread_once(int *once, void (*f)(void));
extern void *pthread_getspecific(unsigned key);
extern int pthread_setspecific(unsigned key, const void *value);
extern void *calloc(size n, size each);
extern int posix_memalign(void **out, size align, size bytes);
extern void free(void *p);
extern void abort(void) __attribute__((noreturn));

#define HIDDEN __attribute__((visibility("hidden")))
HIDDEN void *__dso_handle = &__dso_handle;

HIDDEN int atexit(void (*f)(void)) { return __cxa_atexit((void (*)(void *))f, 0, &__dso_handle); }
HIDDEN int pthread_atfork(void (*before)(void), void (*parent)(void), void (*child)(void)) {
    return __register_atfork(before, parent, child, &__dso_handle);
}
__attribute__((destructor)) static void unload(void) { __cxa_finalize(&__dso_handle); }

/* Each thread-local variable has one of these. `number` is 0 until its first use. */
struct control { size bytes, align; size number; const void *first; };
enum { MOST = 256 };
static size used;
static int once;
static unsigned key;

static void drop_table(void *table) {
    for (int i = 0; i < MOST; i++) free(((void **)table)[i]);
    free(table);
}
static void make_key(void) { if (pthread_key_create(&key, drop_table)) abort(); }

HIDDEN __attribute__((used)) void *__emutls_get_address(struct control *c) {
    size n = __atomic_load_n(&c->number, __ATOMIC_ACQUIRE);
    if (!n) {
        pthread_once(&once, make_key);
        size mine = __atomic_add_fetch(&used, 1, __ATOMIC_ACQ_REL), none = 0;
        n = __atomic_compare_exchange_n(&c->number, &none, mine, 0, __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE) ? mine : none;
    }
    if (n >= MOST) abort();
    void **table = pthread_getspecific(key);
    if (!table) {
        table = calloc(MOST, sizeof *table);
        if (!table || pthread_setspecific(key, table)) abort();
    }
    if (!table[n]) {
        if (posix_memalign(&table[n], c->align < 16 ? 16 : c->align, c->bytes)) abort();
        const char *from = c->first;
        for (size i = 0; i < c->bytes; i++) ((volatile char *)table[n])[i] = from ? from[i] : 0;
    }
    return table[n];
}
