/* Bare Cortex-M4 diagnostics for U701 and U2202. No device or flash writes.
   No live communications, profile import, watchdog refresh or output path. */
#include <stdint.h>
#include <stddef.h>
#include "monitor.h"
#include "pin_contract.h"

#if ROLE != 701 && ROLE != 2202
#error "choose an inhibited target"
#endif

#define READ32(a) (*(const volatile uint32_t *)(uintptr_t)(a))
#define READ16(a) (*(const volatile uint16_t *)(uintptr_t)(a))
#define HOLD 0x444c4f48u
#define VERSION 0x00010001u

extern const uint32_t _crc, _stack;
uint32_t diagnostics(void);
static volatile struct report {
    uint32_t state, role, silicon, flash_kib, package, uid[3], csr, options, clock;
    uint32_t crc, tests, allowed;
} mail __attribute__((section(".mail")));

__attribute__((noreturn)) static void stop(uint32_t reason) {
    mail.allowed=0;
    mail.state=reason;
    for (;;) __asm volatile("wfi");
}
__attribute__((noreturn)) void trap(void) { stop(10); }
__attribute__((noreturn)) void reset(void);

/* GCC range designator fills all unused entries, including reserved vectors. */
__attribute__((section(".vectors"),used)) const uintptr_t vectors[128]={
    [0]=(uintptr_t)&_stack,[1]=(uintptr_t)reset,[2 ... 127]=(uintptr_t)trap
};
__attribute__((section(".descriptor"),used)) const uint32_t descriptor[8]={
    HOLD,VERSION,ROLE,PIN_TAG,16000000u,HSE_HZ,0u,0u
};

void reset(void) {
    __asm volatile("cpsid i");
    mail=(struct report){.role=ROLE};
    mail.silicon=READ32(0xe0042000u);
    mail.flash_kib=READ16(0x1fff75e0u);
    mail.package=READ16(0x1fff7500u)&31u;
    for (unsigned i=0;i<3;i++) mail.uid[i]=READ32(0x1fff7590u+4u*i);
    mail.csr=READ32(0x40021094u);
    mail.options=READ32(0x40022020u);
    mail.clock=READ32(0x40021008u);
    if ((mail.silicon&4095u)!=0x469u || mail.flash_kib!=512u || mail.package!=0u) stop(1);
    if (!(mail.uid[0]|mail.uid[1]|mail.uid[2]) ||
        (mail.uid[0]&mail.uid[1]&mail.uid[2])==UINT32_MAX) stop(2);
    if ((mail.options&0x3cd907ffu)!=0x3cc904aau) stop(3);
    if (mail.csr&0x60000000u) stop(4);
    if ((mail.clock&0xffu)!=5u) stop(5);
    const volatile uint32_t *d=descriptor;
    if (d[0]!=HOLD || d[1]!=VERSION || d[2]!=ROLE || d[3]!=PIN_TAG ||
        d[4]!=16000000u || d[5]!=HSE_HZ || d[6] || d[7]) stop(6);
    mail.crc=crc32c((const uint8_t *)0x08000000u,(uintptr_t)&_crc-0x08000000u);
    if (mail.crc!=_crc) stop(7);
    mail.tests=diagnostics();
    if (mail.tests!=0xffu || authorized_w()) stop(8);
    stop(HOLD);
}

/* Fixed freestanding runtime. Avoid hosted libc and system calls. */
void *memset(void *d,int c,size_t count) {
    uint8_t *p=d;
    while (count--) *p++=(uint8_t)c;
    return d;
}
void *memcpy(void *d,const void *s,size_t count) {
    uint8_t *p=d;
    const uint8_t *q=s;
    while (count--) *p++=*q++;
    return d;
}
