10 rem bar.bas -- chapter 18: a bar on line 100, waited for with peek
20 print chr$(147):b=53280:d=53266:l=100:r=1:k=0:poke b,k
30 poke 53232,0:poke 53233,0:poke 53234,0:poke 53235,0:poke 53236,0
40 if peek(d)<>l then 40
50 poke b,r:poke b,k:goto 40
