10 rem mixed.bas -- chapter 18: the clear in machine code, from data
20 poke 53280,11:for i=1024 to 2023:poke i,16:next
30 t=ti:for i=0 to 103:read d:poke 49152+i,d:next:t0=ti-t
40 poke 53272,24:poke 53265,59
50 t=ti:sys 49152:t1=ti-t
60 t=ti:for x=0 to 319:y=int(x*199/319)
70 a=8192+(y and 248)*40+(x and 504)+(y and 7)
80 poke a,peek(a) or 2^(7-(x and 7)):next:t2=ti-t
90 dim p(7):for i=0 to 7:p(i)=2^(7-i):next
100 t=ti:for x=0 to 319:y=199-int(x*199/319)
110 a=8192+(y and 248)*40+(x and 504)+(y and 7)
120 poke a,peek(a) or p(x and 7):next:t3=ti-t
130 poke 53232,0:poke 53233,0:poke 53234,0:poke 53235,0:poke 53236,0
140 goto 140
1000 data 169,0,162,0,157,0,32,157,0,33,157,0,34,157,0,35
1010 data 157,0,36,157,0,37,157,0,38,157,0,39,157,0,40,157
1020 data 0,41,157,0,42,157,0,43,157,0,44,157,0,45,157,0
1030 data 46,157,0,47,157,0,48,157,0,49,157,0,50,157,0,51
1040 data 157,0,52,157,0,53,157,0,54,157,0,55,157,0,56,157
1050 data 0,57,157,0,58,157,0,59,157,0,60,157,0,61,157,0
1060 data 62,157,0,63,232,208,157,96
