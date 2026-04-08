#include "safe-math.h"
#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>

static long parse_long_or_one(const char *text) {
  char *end = NULL;
  long value;

  errno = 0;
  value = strtol(text, &end, 10);

  if (end == text || *end != '\0' || errno == ERANGE) {
    return 1;
  }

  return value;
}

int main(void) {
  char input_a[256];
  char input_b[256];
  long a_long;
  long b_long;
  char product_char;
  int product_int;
  long product_long;

  if (scanf("%255s %255s", input_a, input_b) != 2) {
    return 0;
  }

  a_long = parse_long_or_one(input_a);
  b_long = parse_long_or_one(input_b);

  if (a_long >= CHAR_MIN && a_long <= CHAR_MAX &&
      b_long >= CHAR_MIN && b_long <= CHAR_MAX &&
      psnip_safe_char_mul(&product_char, (char) a_long, (char) b_long)) {
    printf("%ld and %ld can successfully be multiplied as chars, to produce %d.\n",
           a_long, b_long, (int) product_char);
    return 0;
  }

  if (a_long >= INT_MIN && a_long <= INT_MAX &&
      b_long >= INT_MIN && b_long <= INT_MAX &&
      psnip_safe_int_mul(&product_int, (int) a_long, (int) b_long)) {
    printf("%ld and %ld can successfully be multiplied as ints, to produce %d.\n",
           a_long, b_long, product_int);
    return 0;
  }

  if (psnip_safe_long_mul(&product_long, a_long, b_long)) {
    printf("%ld and %ld can successfully be multiplied as longs, to produce %ld.\n",
           a_long, b_long, product_long);
    return 0;
  }

  printf("%ld and %ld cannot be multiplied as longs.\n", a_long, b_long);
  return 0;
}
