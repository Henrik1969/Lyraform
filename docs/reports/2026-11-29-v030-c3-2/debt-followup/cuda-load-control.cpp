#include <dlfcn.h>
#include <cstdio>
int main() {
    void* runtime = dlopen("libcudart.so.12", RTLD_NOW | RTLD_LOCAL);
    if (!runtime) { std::fputs(dlerror(), stderr); return 2; }
    void* blas = dlopen("libcublas.so.12", RTLD_NOW | RTLD_LOCAL);
    if (!blas) { std::fputs(dlerror(), stderr); dlclose(runtime); return 3; }
    const int r = dlclose(runtime);
    const int b = dlclose(blas);
    std::fprintf(stderr, "dlclose runtime=%d blas=%d\n", r, b);
    return r || b;
}
