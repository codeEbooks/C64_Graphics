10 rem codes2.bas -- appendix f: the 256 screen codes, lower case and capitals
20 poke 53280,12:poke 53281,1:poke 646,0:poke 53272,23
30 print chr$(147)" screen code = row + column":h$="0123456789abcdef"
40 for i=0 to 15:d=asc(mid$(h$,i+1,1)) and 63
50 poke 1149+2*i,d:poke 1185+40*i,d:poke 1186+40*i,48
60 for j=0 to 15:poke 1189+40*i+2*j,16*i+j:next:next
70 poke 53232,0:poke 53233,0:poke 53234,0:poke 53235,0:poke 53236,0
80 goto 80
