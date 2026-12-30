#ifndef WD_RECOVERY_PROTOCOL_H
#define WD_RECOVERY_PROTOCOL_H
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#define WD_RECOVERY_GREETING "WD-RECOVERY/1\n"
static inline bool wd_recovery_parse(const char *line,size_t length,uint32_t *id)
{
    if(length!=19U || memcmp(line,"RESET_RUN ",10) || line[18]!='\n')return false;
    uint32_t value=0;
    for(unsigned i=10;i<18;++i){
        unsigned char ch=(unsigned char)line[i];unsigned n;
        if(ch>='0'&&ch<='9')n=ch-'0';
        else if(ch>='A'&&ch<='F')n=ch-'A'+10;
        else if(ch>='a'&&ch<='f')n=ch-'a'+10;
        else return false;
        value=(value<<4)|n;
    }
    if(!value)return false;
    *id=value;return true;
}
#endif
