; Native graphics loaders call these wrappers while forced blank.
org $8CC15D
    jsl LoadPersianBootLogo
org $8CC21E
    jsl LoadPersianTitle
org $8CC341
    jsl LoadPersianCopyright
org $8AE12C
    jsl LoadPersianDungeonMap
org $8AE1A4
    jml DrawPersianDungeonLevel

org $BE8000
LoadPersianBootLogo:
    jsl $028000|!romMirror
    php
    rep #$30
    pha
    phx
    phy
    lda.w #BootArt
    ldx.w #$4800
    ldy.w #256
    jsr UploadScreenTiles
    rep #$20
    lda.w #BootArt+256
    ldx.w #$4900
    ldy.w #256
    jsr UploadScreenTiles
    rep #$20
    ply
    plx
    pla
    plp
    rtl

LoadPersianTitle:
    jsl $00E19B|!romMirror
    php
    rep #$30
    pha
    phx
    phy
    lda.w #TitleArt
    ldx.w #$3000        ; BG1 base $2000, tile $100, 4bpp.
    ldy.w #TitleArtEnd-TitleArt
    jsr UploadScreenTiles
    rep #$20
    ply
    plx
    pla
    plp
    rtl

LoadPersianCopyright:
    jsl $00E384|!romMirror
    php
    rep #$30
    pha
    phx
    phy
    lda.w #CopyrightArt
    ldx.w #$4400        ; OBJ base $4000, tile $40, 4bpp.
    ldy.w #CopyrightArtEnd-CopyrightArt
    jsr UploadScreenTiles
    rep #$20
    ply
    plx
    pla
    plp
    rtl

LoadPersianDungeonMap:
    jsl $00E19B|!romMirror
    php
    rep #$30
    pha
    phx
    phy
    lda.w #DungeonMapArt
    ldx.w #$7C00        ; BG3 tile $180, 2bpp.
    ldy.w #DungeonMapArtEnd-DungeonMapArt
    jsr UploadScreenTiles
    rep #$20
    lda.w #DungeonFloorArt
    ldx.w #$51C0        ; The map shares these glyphs with its OBJ tiles.
    ldy.w #DungeonFloorArtEnd-DungeonFloorArt
    jsr UploadScreenTiles
    rep #$20
    ply
    plx
    pla
    plp
    rtl

UploadPersianCounters:
    php
    rep #$30
    pha
    phx
    phy
    lda.w #CounterArt
    ldx.w #$7480        ; BG3 tile $90, 2bpp.
    ldy.w #CounterArtEnd-CounterArt
    jsr UploadScreenTiles
    rep #$20
    ply
    plx
    pla
    plp
    rtl

UploadPersianHudSymbols:
    php
    rep #$30
    pha
    phx
    phy
    lda.w #HudSymbols
if !redux
    ldx.w #$7BE0        ; $17C–$17F. Redux uses $AB for its inventory.
else
    ldx.w #$7BF0        ; HUD glyphs $17E–$17F, outside the pause atlas.
endif
    ldy.w #HudSymbolsEnd-HudSymbols
    jsr UploadScreenTiles
    rep #$20
    ply
    plx
    pla
    plp
    rtl

; A = ROM address in this bank, X = VRAM word address, Y = length.
UploadScreenTiles:
    phb
    phk
    plb
    sta.w $4302
    stx.w $2116
    sty.w $4305
    lda.w #$1801
    sta.w $4300
    sep #$20
    lda.b #$80
    sta.w $2115
    lda.b #$BE
    sta.w $4304
    lda.b #1
    sta.w $420B
    plb
    rts

BootArt:
    incbin "boot_logo.bin"
TitleArt:
    incbin "title_tiles.bin"
TitleArtEnd:
CopyrightArt:
    incbin "copyright_tiles.bin"
CopyrightArtEnd:
DungeonMapArt:
    incbin "dungeon_map_tiles.bin"
DungeonMapArtEnd:
DungeonFloorArt:
    incbin "dungeon_map_floors.bin"
DungeonFloorArtEnd:
CounterArt:
    incbin "counter_tiles.bin"
CounterArtEnd:
HudSymbols:
if !redux
    incbin "hud.bin"    ; Upload after decompression at $7800.
endif
    incbin "hud_symbols.bin"
HudSymbolsEnd:
assert pc() <= $BEA000

org $82865A
    jsl LoadPersianEpilogueTiles
org $82874F
    jsl LoadPersianEpilogueTiles
org $8EBD8E
    jsl PreloadPersianCreditRow
    nop
org $8EC303
    jml LoadPersianEpilogue
org $8EBE50
    jml AddPersianCreditRow
org $8EBEBA
    dw $0003           ; Place the statistics column to the left of the names.
org $8EC38C
    jsl WarmUpPersianCredits
org $8CCA86
    jsl LoadPersianEndArt

org $BEA000
DrawPersianDungeonLevel:
    phb
    phk
    plb
    lda.w $040C
    lsr
    tax
    lda.l $8AE196,x
    bmi .done
    rep #$30
    and.w #$FF
    tay
    ldx.w #30
.copy:
    lda.l DungeonLevelPacket,x
    sta.w $1002,x
    dex
    dex
    bpl .copy
    tyx
    lda.l $8AE176,x
    sta.w $1008
    lda.l $8AE186,x
    sta.w $1018
    sep #$30
    lda.b #$FF
    sta.w $1022
    lda.b #1
    sta.b $14
.done:
    inc.w $020D
    plb
    rtl

DungeonLevelPacket:
    incbin "dungeon_level.bin"

LoadPersianEpilogue:
    phb
    pea.w $BEBE
    plb
    plb
    rep #$30
    lda.b $11
    and.w #$001E
    tax
    lda.w CreditsScenes,x
    clc
    adc.w #CreditsScenes
    tay
    lda.w $0000,y
    sta.b $00
    tya
    clc
    adc.w $0002,y
    adc.w #4
    tay
    ldx.w #0
.copy:
    lda.w $0000,y
    sta.w $1002,x
    iny
    iny
    inx
    inx
    cpx.b $00
    bcc .copy
    stx.w $1000
    sep #$30
    lda.b #$FF
    sta.w $1002,x
    lda.b #1
    sta.b $14
    plb
    jml $8EC37B

LoadPersianEpilogueTiles:
    jsl $00E19B|!romMirror
    php
    rep #$30
    pha
    phx
    phy
    lda.b $11
    and.w #$001E
    tax
    lda.l CreditsScenes,x
    clc
    adc.w #CreditsScenes
    tax
    lda.l $BE0002,x
    tay
    txa
    clc
    adc.w #4
    ldx.w #$7C00
    jsr UploadScreenTiles
    rep #$20
    ply
    plx
    pla
    plp
    rtl

; The stock ticker has already queued the old row's erase stripe.
AddPersianCreditRow:
    phb
    jsr GetCreditRecord
    beq .done
    lda.w $0000,y
    sec
    sbc.w $0002,y
    sec
    sbc.w #2
    sta.b $00           ; Tilemap stripe bytes after its address word.
    tya
    clc
    adc.w $0002,y
    adc.w #4
    tay
    lda.w $0000,y
    xba
    clc
    adc.b $C8
    xba
    sta.w $1002,x
.copy:
    iny
    iny
    inx
    inx
    lda.w $0000,y
    sta.w $1002,x
    dec.b $00
    dec.b $00
    bne .copy
    inx
    inx
.done:
    plb
    jml $8EBE95

; Upload the upcoming row in small batches on frames without a tilemap update.
PreloadPersianCreditRow:
    lda.b #1
    sta.w $0710
    lda.b $1A
    and.b #3
    cmp.b #1
    bne .return
    lda.b $14
    bne .return
    phb
    php
    rep #$30
    lda.b $EA
    and.w #7
    beq .done
    dec
    asl
    tax
    lda.l CreditChunkOffsets,x
    sta.b $06
    lda.b $CA
    inc
    cmp.w #394
    bcs .done
    asl
    tay
    jsr GetCreditRecord
    beq .done
    lda.w $0002,y
    sec
    sbc.w #4
    sec
    sbc.b $06
    beq .done
    bcc .done
    cmp.w #64
    bcc .short
    lda.w #64
.short:
    sta.b $04
    dec
    xba
    sta.w $1004
    lda.b $06
    lsr
    clc
    sta.b $00
    lda.w $0004,y
    xba
    adc.b $00
    xba
    sta.w $1002
    tya
    clc
    adc.b $06
    adc.w #8
    tay
    ldx.w #0
.copy:
    lda.w $0000,y
    sta.w $1006,x
    iny
    iny
    inx
    inx
    cpx.b $04
    bcc .copy
    sep #$20
    lda.b #$FF
    sta.w $1006,x
    lda.b #1
    sta.b $14
.done:
    plp
    plb
.return:
    rtl

CreditChunkOffsets:
    dw 0,64,128,192,256,320,384

; Return the record address in Y and its bank in DBR, or set Z if absent.
GetCreditRecord:
    cpy.w #240           ; 120 rows in the first table.
    bcs .last
    pea.w $BEBE
    plb
    plb
    lda.w CreditsRollFirst,y
    beq .done
    clc
    adc.w #CreditsRollFirst
    tay
    rts
.last:
    pea.w $BFBF
    plb
    plb
    lda.w CreditsRollLast-240,y
    beq .done
    clc
    adc.w #CreditsRollLast
    tay
.done:
    rts

; Use the fade-in frames to load the first row and statistic digits.
WarmUpPersianCredits:
    lda.b $1A
    and.b #$0F
    cmp.b #1
    bne .animate
    lda.b $14
    bne .animate
    lda.b $13
    beq .animate
    cmp.b #15
    bcs .animate
    phb
    phk
    plb
    rep #$30
    and.w #$FF
    dec
    asl
    tax
    lda.w CreditsWarmup,x
    beq .done
    clc
    adc.w #CreditsWarmup
    tay
    lda.w $0000,y
    sta.b $04
    iny
    iny
    ldx.w #0
.copy:
    lda.w $0000,y
    sta.w $1002,x
    iny
    iny
    inx
    inx
    cpx.b $04
    bcc .copy
    sep #$20
    lda.b #$FF
    sta.w $1002,x
    lda.b #1
    sta.b $14
.done:
    sep #$30
    plb
.animate:
    jml $0CCBA2|!romMirror

LoadPersianEndArt:
    jsl $00E384|!romMirror
    php
    rep #$30
    pha
    phx
    phy
    lda.w #EndArt
    ldx.w #$5000        ; Secondary OBJ table, tiles $00–$07.
    ldy.w #256
    jsr UploadScreenTiles
    rep #$20
    lda.w #EndArt+256
    ldx.w #$5100        ; Second row of the large OBJ tiles.
    ldy.w #256
    jsr UploadScreenTiles
    rep #$20
    ply
    plx
    pla
    plp
    rtl

CreditsWarmup:
    incbin "credits_warmup.bin"
EndArt:
    incbin "end_tiles.bin"

assert pc() <= $BEAA00
org $BEAA00
CreditsScenes:
    incbin "credits_scenes.bin"
CreditsRollFirst:
    incbin "credits_roll_first.bin"
assert pc() <= $BEFFFF

org $BFA000
CreditsRollLast:
    incbin "credits_roll_last.bin"
assert pc() <= $BFFFFF
