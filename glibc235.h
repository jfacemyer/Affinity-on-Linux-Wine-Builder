/* Bind glibc 2.38's C23 strtol and scanf variants (__isoc23_*, which
 * _GNU_SOURCE selects whatever -std says) to the older symbols, so the
 * host libraries run on glibc 2.35 (Ubuntu 22.04, Debian 12). The only
 * difference is that the old ones do not read a 0b binary prefix.
 * x86_64 only: the host side of a new-WoW64 build is 64-bit. */
#ifdef __x86_64__
__asm__(".symver __isoc23_strtol, strtol@GLIBC_2.2.5");
__asm__(".symver __isoc23_strtoul, strtoul@GLIBC_2.2.5");
__asm__(".symver __isoc23_strtoll, strtoll@GLIBC_2.2.5");
__asm__(".symver __isoc23_strtoull, strtoull@GLIBC_2.2.5");
__asm__(".symver __isoc23_strtoimax, strtoimax@GLIBC_2.2.5");
__asm__(".symver __isoc23_strtoumax, strtoumax@GLIBC_2.2.5");
__asm__(".symver __isoc23_wcstol, wcstol@GLIBC_2.2.5");
__asm__(".symver __isoc23_wcstoul, wcstoul@GLIBC_2.2.5");
__asm__(".symver __isoc23_wcstoll, wcstoll@GLIBC_2.2.5");
__asm__(".symver __isoc23_wcstoull, wcstoull@GLIBC_2.2.5");
__asm__(".symver __isoc23_wcstoimax, wcstoimax@GLIBC_2.2.5");
__asm__(".symver __isoc23_wcstoumax, wcstoumax@GLIBC_2.2.5");
__asm__(".symver __isoc23_fscanf, __isoc99_fscanf@GLIBC_2.7");
__asm__(".symver __isoc23_scanf, __isoc99_scanf@GLIBC_2.7");
__asm__(".symver __isoc23_sscanf, __isoc99_sscanf@GLIBC_2.7");
__asm__(".symver __isoc23_vfscanf, __isoc99_vfscanf@GLIBC_2.7");
__asm__(".symver __isoc23_vscanf, __isoc99_vscanf@GLIBC_2.7");
__asm__(".symver __isoc23_vsscanf, __isoc99_vsscanf@GLIBC_2.7");
__asm__(".symver __isoc23_fwscanf, __isoc99_fwscanf@GLIBC_2.7");
__asm__(".symver __isoc23_wscanf, __isoc99_wscanf@GLIBC_2.7");
__asm__(".symver __isoc23_swscanf, __isoc99_swscanf@GLIBC_2.7");
__asm__(".symver __isoc23_vfwscanf, __isoc99_vfwscanf@GLIBC_2.7");
__asm__(".symver __isoc23_vwscanf, __isoc99_vwscanf@GLIBC_2.7");
__asm__(".symver __isoc23_vswscanf, __isoc99_vswscanf@GLIBC_2.7");
#endif
