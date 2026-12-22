// Included before everything else when a lab runs under ThreadSanitizer (gymkit/cpp/__init__.py).
#pragma once
#include <version>

// GCC 11's ThreadSanitizer doesn't know pthread_cond_clockwait and pthread_*_clocklock, which wait_for and
// try_lock_for call, and reports "double lock of a mutex" in correct code. Without these macros libstdc++
// uses the older timed calls, which it does know.
#if defined(__GNUC__) && __GNUC__ < 12
#undef _GLIBCXX_USE_PTHREAD_COND_CLOCKWAIT
#undef _GLIBCXX_USE_PTHREAD_MUTEX_CLOCKLOCK
#undef _GLIBCXX_USE_PTHREAD_RWLOCK_CLOCKLOCK
#endif
