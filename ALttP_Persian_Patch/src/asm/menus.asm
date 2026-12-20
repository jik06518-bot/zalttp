; Native NMI tilemap transfer, and the two pause-panel heading stores.
org $808CB0
    jml UploadPauseAtlas
    nop
    nop
if !redux == 0
!itemCell = $122C
org $8DE46C
    jml DrawPauseItemsTitle
    nop #8
org $8DE7A8
    jml DrawPauseActionsTitle
    nop #8
else
!itemCell = $16D0
org $8DE443
    dw $2D80           ; Inventory banner, eighteen tiles from $180.
org $87FF1C
    dw $25BC           ; Keep Redux's blinking timer separator.
org $87FF29
    dw $25B2,$25B3,$25B4,$25B5,$25B6,$25B7,$25B8,$25B9,$25BA,$25BB
org $8DE65B
    jsl ExpandItemCaption
    nop #2
org $8DE66A
    dw $174E
org $8DE670
    dw $1770
endif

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
if !redux == 0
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
else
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
endif
    lda.b #1
    sta.w $420B
    stz.w $2116
    stz.w $0710
    jml $808CE3
.item:
    rep #$30
if !redux == 0
    jsr DrawPauseEquipmentTop
else
    jsr DrawReduxHeadings
endif
    sep #$10
    lda.w !itemCell
    and.w #$FFC0
    cmp.w #$2700
    bne .no_item
    lda.w !itemCell
    and.w #$003F
    xba
    clc
    adc.w #PauseItemTiles
    sta.w $4302
if !redux == 0
    lda.w #$25F0
    sta.w $122C
else
    jsr DrawReduxItem
endif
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

if !redux == 0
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
else
; The bottom caption in Redux spans one row of sixteen tiles. Use two
; rows of eight in its center for connected Persian, keeping the icons clear.
ExpandItemCaption:
    sta.w $1710,x
    lda.w #$2CF2
    sta.w $1750,x
    lda.w #$2CF0
    sta.w $170E
    lda.w #$6CF0
    sta.w $1730
    rtl

DrawReduxHeadings:
    lda.w $13EC
    cmp.w #$255F        ; PENDANTS
    beq .pendants
    cmp.w #$2552        ; CRYSTALS
    bne .done
    lda.w #$25A2
    bra .draw
.pendants:
    lda.w #$2592
.draw:
    ldx.w #0
.copy:
    sta.w $13EC,x
    clc
    adc.w #8
    sta.w $142C,x
    sec
    sbc.w #7
    inx
    inx
    cpx.w #16
    bcc .copy
.done:
    rts

DrawReduxItem:
    ldx.b #0
    lda.w #$24F5
.clear:
    sta.w $16D0,x
    sta.w $16E8,x
    inx
    inx
    cpx.b #8
    bcc .clear
    ldx.b #0
    lda.w #$25F0
.copy:
    sta.w $16D8,x
    clc
    adc.w #8
    sta.w $1718,x
    sec
    sbc.w #7
    inx
    inx
    cpx.b #16
    bcc .copy
    rts
endif
PauseLabelTiles:
    incbin "pause_tiles.bin"
PauseLabelTilesEnd:

org $BF8000
PauseItemTiles:
    incbin "pause_items.bin"
