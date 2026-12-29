/* Prototype only: caller supplies zeroed state, normalized 42-way posteriors.
 * Greedy CTC collapse, not the vendor's forward score. No global storage. */
typedef struct { unsigned pos, previous, age; } Stream;
void bridge(Stream *s, const float *p, float *scores) {
    unsigned top=0;
    scores[0]=scores[1]=0;
    for(unsigned i=0;i<42;i++) {
        if(!(p[i]>=0 && p[i]<=1)) { s->pos=s->age=s->previous=0; return; }
        if(p[i]>p[top]) top=i;
    }
    if(s->pos && ++s->age>=25) s->pos=0;
    if(p[top]<0.5f) { s->pos=s->previous=0; return; }
    if(s->previous==top+1) return;
    s->previous=top+1;
    if(top==41) return;
    if(top==16) { s->pos=1; s->age=0; return; }
    if((s->pos==1 && top==26) || (s->pos==2 && (top==29 || top==10)) ||
       (s->pos==3 && top==12) || (s->pos==4 && top==38)) ++s->pos;
    else {
        if(s->pos==5 && top==2) scores[0]=1.0f;
        s->pos=0;
    }
}
