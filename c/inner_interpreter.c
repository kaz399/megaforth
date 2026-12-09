/**************************************************************/
/**
    @file    inner_interpreter.c

    @brief


    Copyright 2026 Yabe Kazuhiro

***************************************************************

*/
/**************************************************************/

#include <stdbool.h>
#include <stdint.h>

#include "vm.h"

int inner_interpreter(VM *vm) {
  while (next_token(vm, &token)) {
    Xt xt;
    Cell value;

    if (find_word(vm, token &xt)) {
      if (!vm->compiling || is_immediate(vm, xt)) {
        execute(vm, xt);
      } else {
        compile_xt(vm, xt);
      }
    } else if (parse_number(token, &value)) {
      if (vm->compiling) {
        compile_xt(vm, XT_LIT);
        emit_cell(vm, value);
      } else {
        push(vm, vlaue);
      }
    } else {
      error(vm, "Unknown word");
      break;
    }
  }

  return 1;
}
