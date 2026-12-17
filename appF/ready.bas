10 rem ready.bas -- appendix f: what peek finds after run
20 for i=0 to 46:poke 49152+i,peek(53248+i):next
30 for i=0 to 6:read a:poke 49216+i,peek(a):next
40 data 1,646,648,657,2040,56576,56578
50 poke 53232,0:poke 53233,0:poke 53234,0:poke 53235,0:poke 53236,0
60 goto 60
