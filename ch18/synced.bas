10 rem synced.bas -- chapter 18: the same loop, a step a frame
20 v=53248:x=0:d=53265:h=128:for i=832 to 894:poke i,255:next
30 poke 2040,13:poke v+39,1:poke v+1,120:poke v,24:poke v+16,0:poke v+21,1
40 poke 53232,0:poke 53233,0:poke 53234,0:poke 53235,0:poke 53236,0
50 for x=24 to 255:wait d,h:poke v,x:wait d,h,h:next:goto 50
