10 rem recipes.bas -- appendix f: the recipes, and what each one changed
20 dim x(6):for i=0 to 6:read x(i):next
30 data 1,646,648,657,2040,56576,56578
40 k=0:gosub 900
50 poke 53280,2:gosub 900
60 poke 53281,7:gosub 900
70 poke 646,0:gosub 900
80 poke 53265,peek(53265) and 239:gosub 900
90 poke 53265,peek(53265) or 16:gosub 900
100 poke 53265,peek(53265) and 247:gosub 900
110 poke 53265,peek(53265) or 8:gosub 900
120 poke 53270,peek(53270) and 247:gosub 900
130 poke 53270,peek(53270) or 8:gosub 900
140 poke 53272,23:gosub 900
150 poke 53272,21:gosub 900
160 poke 53270,peek(53270) or 16:gosub 900
170 poke 53270,peek(53270) and 239:gosub 900
180 poke 53265,peek(53265) or 64:gosub 900
190 poke 53265,peek(53265) and 191:gosub 900
200 poke 53265,peek(53265) or 32:poke 53272,peek(53272) or 8:gosub 900
210 poke 53265,peek(53265) and 223:poke 53272,peek(53272) and 247:gosub 900
220 poke 53272,(peek(53272) and 240) or 12:gosub 900
230 poke 53272,(peek(53272) and 15) or 48:poke 648,12:gosub 900
240 poke 53272,21:poke 648,4:gosub 900
250 poke 56576,(peek(56576) and 252) or 2:gosub 900
260 poke 56576,(peek(56576) and 252) or 3:gosub 900
270 poke 2040,13:gosub 900
280 poke 53248,172:poke 53249,140:gosub 900
290 poke 53269,peek(53269) or 1:gosub 900
300 poke 53287,2:gosub 900
310 poke 53264,peek(53264) or 1:gosub 900
320 poke 53277,peek(53277) or 1:poke 53271,peek(53271) or 1:gosub 900
330 poke 53276,peek(53276) or 1:gosub 900
340 poke 53285,7:poke 53286,8:gosub 900
350 poke 53275,peek(53275) or 1:gosub 900
360 poke 53269,peek(53269) and 254:gosub 900
370 poke 53232,0:poke 53233,0:poke 53234,0:poke 53235,0:poke 53236,0
380 goto 380
900 s=49152+64*k:for i=0 to 46:poke s+i,peek(53248+i):next
910 for i=0 to 6:poke s+47+i,peek(x(i)):next:k=k+1:return
