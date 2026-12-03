#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#import <objc/runtime.h>

#include <fcntl.h>
#include <stdatomic.h>
#include <sys/mman.h>
#include <sys/time.h>
#include <unistd.h>
#include "gdextension_interface.h"

/*
 * Godot 4.7.2's Metal driver returns zero for viewport GPU queries.
 * Measure each submission to Godot's graphics queue using Metal completion times.
 * The shared file holds one fixed-size record per command buffer.
 */
enum { capacity = 262144 };
typedef struct {
    uint64_t submitted_us;
    double gpu_start;
    double gpu_end;
} Sample;

typedef struct {
    _Atomic uint64_t count;
    Sample samples[capacity];
} SampleFile;

static SampleFile *output;
static IMP commit_original;
static __weak id<MTLCommandQueue> graphics_queue;
static Class observed_class;
static SEL commit_selector;

static uint64_t wall_microseconds(void) {
    struct timeval value;
    gettimeofday(&value, NULL);
    return (uint64_t)value.tv_sec * 1000000 + value.tv_usec;
}

static void capture_commit(id<MTLCommandBuffer> buffer, SEL selector) {
    if (buffer.commandQueue == graphics_queue) {
        uint64_t index = atomic_fetch_add_explicit(&output->count, 1, memory_order_relaxed);
        if (index < capacity) {
            output->samples[index].submitted_us = wall_microseconds();
            [buffer addCompletedHandler:^(id<MTLCommandBuffer> completed) {
                if (completed.status == MTLCommandBufferStatusCompleted && completed.GPUStartTime > 0.0) {
                    output->samples[index].gpu_start = completed.GPUStartTime;
                    output->samples[index].gpu_end = completed.GPUEndTime;
                }
            }];
        }
    }
    ((void (*)(id, SEL))commit_original)(buffer, selector);
}

static void start_probe(void *userdata, GDExtensionInitializationLevel level) {
    if (level != GDEXTENSION_INITIALIZATION_SCENE) {
        return;
    }

    const char *filename = getenv("VEIL_METAL_SAMPLES");
    const char *address = getenv("VEIL_METAL_QUEUE");
    if (!filename || !*filename || !address || !*address) {
        return;
    }

    @autoreleasepool {
        graphics_queue = (__bridge id<MTLCommandQueue>)(void *)(uintptr_t)strtoull(address, NULL, 10);
        if (!graphics_queue) {
            return;
        }
        MTLCommandBufferDescriptor *descriptor = [MTLCommandBufferDescriptor new];
        descriptor.retainedReferences = NO;
        id<MTLCommandBuffer> example = [graphics_queue commandBufferWithDescriptor:descriptor];
        observed_class = object_getClass(example);
        commit_selector = @selector(commit);
        Method method = class_getInstanceMethod(observed_class, commit_selector);
        if (!method) {
            return;
        }

        int fd = open(filename, O_RDWR | O_CREAT | O_TRUNC, 0600);
        if (fd < 0) {
            return;
        }
        if (ftruncate(fd, sizeof(SampleFile)) != 0) {
            close(fd);
            return;
        }
        void *mapping = mmap(NULL, sizeof(SampleFile), PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
        close(fd);
        if (mapping == MAP_FAILED) {
            return;
        }
        output = mapping;
        commit_original = method_getImplementation(method);
        class_replaceMethod(observed_class, commit_selector, (IMP)capture_commit, method_getTypeEncoding(method));
    }
}

static void end_probe(void *userdata, GDExtensionInitializationLevel level) {
    if (level == GDEXTENSION_INITIALIZATION_SCENE && commit_original) {
        Method method = class_getInstanceMethod(observed_class, commit_selector);
        class_replaceMethod(observed_class, commit_selector, commit_original, method_getTypeEncoding(method));
    }
}

__attribute__((visibility("default")))
GDExtensionBool veil_metal_timing(GDExtensionInterfaceGetProcAddress get_proc,
                                GDExtensionClassLibraryPtr library,
                                GDExtensionInitialization *initialization) {
    initialization->minimum_initialization_level = GDEXTENSION_INITIALIZATION_SCENE;
    initialization->userdata = NULL;
    initialization->initialize = start_probe;
    initialization->deinitialize = end_probe;
    return true;
}
