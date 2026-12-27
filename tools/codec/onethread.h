// the browser decoder runs on one thread per worker, so locks have nothing to do
#pragma once
#include <mutex>
#include <condition_variable>
namespace std { struct mutex { void lock() {} void unlock() {} bool try_lock() { return true; } }; struct condition_variable { void notify_all() {} void notify_one() {} template <class L> void wait(L &) {} template <class L, class P> void wait(L &, P) {} }; }
