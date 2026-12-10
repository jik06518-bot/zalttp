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
    lda.w #$7C00
    sta.w $2116
    lda.w #$1801
    sta.w $4300
    lda.w #PauseLabelTiles
    sta.w $4302
    lda.w #PauseLabelTilesEnd-PauseLabelTiles
    sta.w $4305
    sep #$20
    lda.b #PauseLabelTiles>>16
    sta.w $4304
    lda.b #1
    sta.w $420B
    stz.w $2116
    stz.w $0710
    jml $808CE3
.item:
    rep #$20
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
    lda.l PauseTitles
    sta.w $119E
    lda.l PauseTitles+2
    sta.w $11A0
    lda.l PauseTitles+4
    sta.w $11A2
    lda.l PauseTitles+6
    sta.w $11A4
    jml $8DE478

DrawPauseActionsTitle:
    lda.w #$24F9
    sta.w $1546
    sta.w $1548
    lda.l PauseTitles+8
    sta.w $155E
    lda.l PauseTitles+10
    sta.w $1560
    lda.l PauseTitles+12
    sta.w $1562
    lda.l PauseTitles+14
    sta.w $1564
    jml $8DE7B4

PauseTitles:
    incbin "pause_titles.bin"
PauseLabelTiles:
    incbin "pause_tiles.bin"
PauseLabelTilesEnd:

org $BF8000
PauseItemTiles:
    incbin "pause_items.bin"
