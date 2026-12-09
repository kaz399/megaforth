/**************************************************************/
/**
    @file    vm.h

    @brief


    Copyright 2026 Yabe Kazuhiro

***************************************************************

*/
/**************************************************************/
#ifndef __VM_H__
#define __VM_H__

#include <stdbool.h>
#include <stdint.h>

#define VM_NAME_MAX (32)
#define VM_STACK_SIZE_DS (1024)
#define VM_STACK_SIZE_RS (1024)
#define VM_MEMORY_SIZE (65536)
#define VM_DICT_SIZE (1024)

typedef uint32_t Cell;
typedef uint32_t Xt; // 実行トークン
typedef uint32_t Addr;

typedef struct {
  char name[VM_NAME_MAX];
  uint32_t flags;
  uint32_t kind;
  Cell body;
} Word;

typedef struct {
  Cell ds[VM_STACK_SIZE_DS];
  Cell rs[VM_STACK_SIZE_DS];

  uint32_t sp;
  uint32_t rp;
  Addr ip;

  uint8_t memory[VM_MEMORY_SIZE];
  Addr here;

  Word dict[VM_DICT_SIZE];
  uint32_t dict_count;

  bool compiling;
  Xt current_word;

  const char *source;
  uint32_t source_lenght;
  uint32_t source_pos;
} VM;

#endif /* __VM_H__ */

