// Test-only dlopen boundary. No CUDA entrypoints: injected allocation failure
// must occur after both handles are acquired and before device execution.
#include <cstdio>
#include <cstdlib>

#ifndef FLOWPARALLEL_FAULT_LIBRARY_NAME
#error Test library identity is required
#endif

namespace {
void record(const char* event) {
    const char* path = std::getenv("FLOWPARALLEL_FAULT_LIBRARY_TRACE");
    if (!path) std::abort();
    auto* file = std::fopen(path, "a");
    if (!file) std::abort();
    const bool failed = std::fprintf(file, "%s %s\n", event,
                                     FLOWPARALLEL_FAULT_LIBRARY_NAME) < 0;
    const int closed = std::fclose(file);
    if (failed || closed != 0) std::abort();
}
__attribute__((constructor)) void loaded() { record("open"); }
__attribute__((destructor)) void unloaded() { record("close"); }
}
