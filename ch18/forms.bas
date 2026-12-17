10 rem forms.bas -- chapter 18: what a poke costs, form by form
20 i=0:t=0:b=53280:c=1:c%=1
30 a=0:d=0:e=0:f=0:g=0:h=0:j=0:k=0:l=0:m=0
40 n=0:o=0:p=0:q=0:r=0:s=0:u=0:w=0:x=0:y=0
50 z1=53280:z2=1
60 t=ti:for i=1 to 100:next:r0=ti-t
70 t=ti:for i=1 to 100:poke 53280,1:next:r1=ti-t
80 t=ti:for i=1 to 100:poke b,c:next:r2=ti-t
90 t=ti:for i=1 to 100:poke b,c%:next:r3=ti-t
100 t=ti:for i=1 to 100:poke z1,z2:next:r4=ti-t
110 print chr$(147)"forms.bas: 100 of each, in jiffies"
120 print "an empty loop  ";r0
130 print "poke 53280,1   ";r1
140 print "poke b,c       ";r2
150 print "poke b,c%      ";r3
160 print "poke z1,z2     ";r4
170 poke 53232,0:poke 53233,0:poke 53234,0:poke 53235,0:poke 53236,0
180 goto 180
