/* Feed little endian 11x40 half-feature windows -> 42 floats, state carried across calls. */
#include <stdio.h>
#include <string.h>
#include <stdatomic.h>
#include <math.h>
#include "gx_snpu.h"
static unsigned char cmd[3944], weight[122868], scratch[9056], tmp[4096], ops[4096];
static struct { unsigned short feats[440],state[576]; } in;
static struct { unsigned short state[576]; float prob[42]; } out;
static atomic_int done;
static int finish(int id,GX_SNPU_STATE state,void *p){atomic_store(&done,1);return 0;}
int main(int argc,char **argv){
 if(argc!=3)return 1;
 FILE *f=fopen(argv[1],"rb"),*dest=fopen(argv[2],"wb");
 if(!f||!dest||fseek(f,0x958c+0xf804,SEEK_SET)||!fread(cmd,sizeof cmd,1,f)||!fread(weight,sizeof weight,1,f))return 2;
 fclose(f);gx_snpu_init();
 GX_SNPU_TASK t={.module_id=3,.ops=ops,.data=scratch,.cmd=cmd,.tmp_mem=tmp,.weight=weight,.input=&in,.output=&out};
 while(fread(in.feats,sizeof in.feats,1,stdin)){
  done=0;memset(&out,0xff,sizeof out);
  if(gx_snpu_run_task(&t,finish,NULL))return 3;
  while(!atomic_load(&done)){}
  memcpy(in.state,out.state,sizeof in.state);
  double sum=0;for(int j=0;j<42;j++){if(!isfinite(out.prob[j])||out.prob[j]<0||out.prob[j]>1)return 4;sum+=out.prob[j];}
  if(fabs(sum-1)>0.02){fprintf(stderr,"sum=%g\n",sum);return 5;}
  if(!fwrite(out.prob,sizeof out.prob,1,dest))return 6;
 }
 gx_snpu_exit();return fclose(dest)!=0;
}
