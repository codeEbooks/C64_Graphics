10 rem bitmap.bas -- chapter 18: chapter 11's picture from basic
20 poke 53280,11:for i=1024 to 2023:poke i,16:next
30 poke 53272,24:poke 53265,59
40 t=ti:for i=8192 to 16191:poke i,0:next:t1=ti-t
50 t=ti:for x=0 to 319:y=int(x*199/319)
60 a=8192+(y and 248)*40+(x and 504)+(y and 7)
70 poke a,peek(a) or 2^(7-(x and 7)):next:t2=ti-t
80 dim p(7):for i=0 to 7:p(i)=2^(7-i):next
90 t=ti:for x=0 to 319:y=199-int(x*199/319)
100 a=8192+(y and 248)*40+(x and 504)+(y and 7)
110 poke a,peek(a) or p(x and 7):next:t3=ti-t
120 poke 53232,0:poke 53233,0:poke 53234,0:poke 53235,0:poke 53236,0
130 goto 130
