#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <string.h>

#define ARRAY_SIZE (32 * 1024 * 1024)  // 32MB 数组
#define ITERATIONS 100                  // 每步长循环次数

unsigned char *array;

double run_test(int stride) {
    long long total = 0;
    int i, j;
    struct timespec start, end;
    
    // 清空数组，确保 Cache 未命中
    memset(array, 0, ARRAY_SIZE);
    
    clock_gettime(CLOCK_MONOTONIC, &start);
    
    // 以指定步长遍历数组
    for (i = 0; i < ITERATIONS; i++) {
        for (j = 0; j < ARRAY_SIZE; j += stride) {
            total += array[j];
        }
    }
    
    clock_gettime(CLOCK_MONOTONIC, &end);
    
    double elapsed = (end.tv_sec - start.tv_sec) + 
                     (end.tv_nsec - start.tv_nsec) / 1e9;
    
    // 计算访问次数
    long long accesses = (long long)ITERATIONS * (ARRAY_SIZE / stride);
    return elapsed / accesses;  // 每次访问的平均耗时（纳秒级别）
}

int main() {
    int strides[] = {1, 2, 4, 8, 16, 32, 64, 128, 256};
    int num_strides = sizeof(strides) / sizeof(strides[0]);
    int i;
    
    // 分配大数组
    array = (unsigned char *)malloc(ARRAY_SIZE);
    if (array == NULL) {
        printf("内存分配失败！\n");
        return 1;
    }
    
    printf("Stride(bytes), Time_per_access(ns)\n");
    
    for (i = 0; i < num_strides; i++) {
        double time_per_access = run_test(strides[i]);
        printf("%d, %.6f\n", strides[i], time_per_access * 1e9);
    }
    
    free(array);
    return 0;
}

