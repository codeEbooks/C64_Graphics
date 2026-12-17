10 rem ctrl.bas -- appendix f: what print does with each code
20 dim r$(1):r$(0)=chr$(147)+chr$(146)+chr$(142)+chr$(9)
30 r$(1)=chr$(147)+chr$(18)+chr$(14)+chr$(8)
40 for m=0 to 1:for n=0 to 64:p=n-96*(n>31)
50 poke 212,0:poke 216,0:print r$(m);:poke 646,16
60 for i=0 to 6:poke 1431+i,i+1:next:poke 1024,1
70 poke 781,10:poke 782,10:poke 783,0:sys 65520
80 if n<64 then print chr$(p);
90 a=49152+1040*m+16*n:restore:for i=0 to 7:read b
100 poke a+i,peek(b):next:data 646,199,53272,657,214,211,212,216
110 poke a+8,peek(1024):for i=0 to 6:poke a+9+i,peek(1431+i):next:next:next
120 s=51712:for p=32 to 255:if p>127 and p<160 then next
130 poke 212,0:print chr$(19)chr$(146)chr$(p);:poke s+p,peek(1024)
140 poke 212,0:print chr$(19)chr$(18)chr$(p);:poke s+256+p,peek(1024):next
150 poke 53232,0:poke 53233,0:poke 53234,0:poke 53235,0:poke 53236,0
160 goto 160
