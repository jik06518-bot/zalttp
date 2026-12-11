; Native NMI tilemap transfer, and the two pause-panel heading stores.
org $808CB0
    jml UploadPauseAtlas
    nop
    nop
org $8DE46C
    jml DrawPauseItemsTitle
    nop #8
org $8DE7A8
    jml DrawPauseActionsTitle
    nop #8

org $A0F000
UploadPauseAtlas:
    lda $10
    cmp.b #$0E          ; Gameplay menu module.
    beq .menu
    jmp .stock
.menu:
    lda $11
    cmp.b #1            ; Start inventory, separately from map and save.
    beq .inventory
    jmp .stock
.inventory:
    lda.w $0200
    cmp.b #1            ; Only the first NMI, while the panel is off-screen.
    bne .item

    ; Replace that frame's empty map transfer with the 2bpp font DMA.
    ; The next stage writes the full inventory tilemap before it scrolls in.
    rep #$20
    lda.w #$0080
    sta.w $2115
    lda.w #$7A80        ; Reclaim the obsolete English inventory glyphs.
    sta.w $2116
    lda.w #$1801
    sta.w $4300
    lda.w #PauseLabelTiles
    sta.w $4302
    lda.w #$0200
    sta.w $4305
    sep #$20
    lda.b #PauseLabelTiles>>16
    sta.w $4304
    lda.b #1
    sta.w $420B
    rep #$20
    lda.w #$7C00
    sta.w $2116
    lda.w #PauseLabelTiles+$0200
    sta.w $4302
    lda.w #PauseLabelTilesEnd-PauseLabelTiles-$0200
    sta.w $4305
    sep #$20
    lda.b #1
    sta.w $420B
    stz.w $2116
    stz.w $0710
    jml $808CE3
.item:
    rep #$30
    jsr DrawPauseEquipmentTop
    sep #$10
    lda.w $122C          ; Top-left cell of the current item's text box.
    and.w #$FFC0
    cmp.w #$2700
    bne .no_item
    lda.w $122C
    and.w #$003F
    xba
    clc
    adc.w #PauseItemTiles
    sta.w $4302
    lda.w #$25F0
    sta.w $122C
    lda.w #$0080
    sta.w $2115
    lda.w #$7F80
    sta.w $2116
    lda.w #$1801
    sta.w $4300
    lda.w #256
    sta.w $4305
    sep #$20
    lda.b #PauseItemTiles>>16
    sta.w $4304
    lda.b #1
    sta.w $420B
    bra .stock
.no_item:
    sep #$20
.stock:
    ldx.w $0116
    lda.w $9888,x
    jml $808CB6

DrawPauseItemsTitle:
    lda.w #$3CF9
    sta.w $1146
    sta.w $1148
    phx
    ldx.w #10
.loop:
    lda.l PauseTitles,x
    cmp.w #$24F5
    beq .lower
    sta.w $115A,x
.lower:
    lda.l PauseTitles+12,x
    sta.w $119A,x
    dex
    dex
    bpl .loop
    plx
    jml $8DE478

DrawPauseActionsTitle:
    lda.w #$24F9
    sta.w $1546
    sta.w $1548
    phx
    ldx.w #10
.loop:
    lda.l PauseTitles+24,x
    cmp.w #$24F5
    beq .lower
    sta.w $155A,x
.lower:
    lda.l PauseTitles+36,x
    sta.w $159A,x
    dex
    dex
    bpl .loop
    plx
    jml $8DE7B4

DrawPauseEquipmentTop:
    ldx.w #14
.equipment:
    lda.l PauseTitles+48,x
    cmp.w #$24F5
    beq .check_dungeon
    sta.w $156C,x        ; Reserve the right part of the border for the title.
.check_dungeon:
    lda.w $040C
    and.w #$00FF
    cmp.w #$00FF
    beq .next
    lda.l PauseTitles+64,x
    sta.w $166C,x        ; Replace the separator with the upper title row.
.next:
    dex
    dex
    bpl .equipment
    rts

PauseTitles:
    incbin "pause_titles.bin"
PauseLabelTiles:
    incbin "pause_tiles.bin"
PauseLabelTilesEnd:

org $BF8000
PauseItemTiles:
    incbin "pause_items.bin"
