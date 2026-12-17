; vic.inc -- the VIC-II's registers, and the few other addresses the book's
; programs touch. Every chapter folder has its own copy.
VIC          = $d000
SP0X         = $d000          ; sprite 0 X, low eight bits (sprite n: $d000 + 2n)
SP0Y         = $d001          ; sprite 0 Y (sprite n: $d001 + 2n)
MSIGX        = $d010          ; the ninth bit of every sprite's X
CTRL1        = $d011          ; RST8 ECM BMM DEN RSEL YSCROLL
RASTER       = $d012          ; the line, bits 0-7: beam (read), compare (write)
LPX          = $d013          ; light pen X
LPY          = $d014          ; light pen Y
SPENA        = $d015          ; sprite enable
CTRL2        = $d016          ; - - RES MCM CSEL XSCROLL
SPEXPY       = $d017          ; sprite Y expansion
MEMPTR       = $d018          ; VM13-VM10 CB13-CB11 -
IRR          = $d019          ; interrupt latch
IMR          = $d01a          ; interrupt enable
SPPRIO       = $d01b          ; sprite-to-background priority
SPMC         = $d01c          ; sprite multicolour
SPEXPX       = $d01d          ; sprite X expansion
SSCOLL       = $d01e          ; sprite-sprite collision
SBCOLL       = $d01f          ; sprite-background collision
BORDER       = $d020
BACKGROUND   = $d021          ; background colour 0
BG1          = $d022
BG2          = $d023
BG3          = $d024
SPMC0        = $d025          ; sprite multicolour 0
SPMC1        = $d026          ; sprite multicolour 1
SP0COL       = $d027          ; sprite 0 colour (sprite n: $d027 + n)
SCREEN       = $0400          ; the screen after power-on
COLRAM       = $d800          ; Color RAM: 1,000 nybbles
CIA1PRA      = $dc00          ; joystick port 2 (bits 0-4, 0 = pressed)
CIA1ICR      = $dc0d
CIA2PRA      = $dd00          ; bits 0-1: the VIC-II's bank, inverted
CHROUT       = $ffd2
