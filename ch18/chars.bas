10 rem chars.bas -- chapter 18: a character moved along a row, two pokes a step
20 print chr$(147):s=1424:c=0:o=81:e=32
30 poke 53232,0:poke 53233,0:poke 53234,0:poke 53235,0:poke 53236,0
40 for c=0 to 38:poke s+c+1,o:poke s+c,e:next:poke s+39,e:goto 40
