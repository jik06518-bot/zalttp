; A global preference outside all three $500-byte save slots and their
; backups. Ignore uninitialized SRAM and selections from larger builds.
!skinPref = $701FE0
!skinCountWord = $CC8F04
!skinBanks = $CC8F06
!skinColors = $CC9000

; Keep the copy and erase entries by the fairy, left of the preview.
org $8CE2E9
    db $C2
org $8CE305
    db $E2
org $8CE321
    db $02
org $8CE33D
    db $22

org $808A01
    jsl SkinDMA
    nop
org $8CCF31
    jsl SkinPicker
org $9BF03E
    jsl FileArmor
    jmp $F05B
org $9BF063
    jsl FileGloves
    nop #2
org $9BEE0B
    jsl GameArmor
    jmp $EE1B
org $9BEE29
    jsl GameGloves
org $8ED72E
    jsl GameArmor
    jmp $D73C

org $CC8000
; Return a checked index in 16-bit A.
SkinIndex:
    lda.l !skinPref
    eor.w #$A500
    cmp.l !skinCountWord
    bcc .valid
    lda.w #0
.valid:
    rts

; All six player tile transfers share one source bank. Keep A8 and X16.
SkinDMA:
    phx
    rep #$20
    jsr SkinIndex
    tax
    sep #$20
    lda.l !skinBanks,x
    plx
    sta.w $4304
    rtl

; Convert a byte offset in one armor table to the selected 128-byte record.
SkinOffset:
    pha
    jsr SkinIndex
    xba
    lsr
    clc
    adc $01,s
if !full
    jsl Costume
else
    tax
endif
    pla
    rts

GameArmor:
    rep #$30
    phb
    pea.w $7E7E
    plb
    plb
    jsr SkinOffset
    ldy.w #0
.loop:
    lda.l !skinColors,x
    sta.w $C4E2,y
    sta.w $C6E2,y
    inx
    inx
    iny
    iny
    cpy.w #30
    bcc .loop
    plb
    ; Match the original 15-color copy starting at CGRAM byte $01E2.
    ; $88:D3F6 returns to the ancilla loop at $88:8338 with 8-bit X.
    ; It must see X=0, not the low byte of a costume table pointer.
    ldx.w #$0200
    ldy.w #$FFFF
    rtl

GameGloves:
    ; The displaced LDA long,X leaves the index untouched.
    phx
    txa
    jsr SkinOffset
    lda.l !skinColors+120,x
    plx
    rtl

; Native file palette routine has already saved the destination X.
FileArmor:
    phx
    jsr SkinOffset
    txy
    plx
    lda.w #15
    sta $0E
.loop:
    phx
    tyx
    lda.l !skinColors,x
    plx
    sta.l $7EC402,x
    sta.l $7EC602,x
    iny
    iny
    inx
    inx
    dec $0E
    bne .loop
    rtl

FileGloves:
    phx
    dec
    asl
    jsr SkinOffset
    lda.l !skinColors+120,x
    plx
    rtl

SkinPicker:
    rep #$30
    jsr SkinIndex
    tax
    lda $F6
    and.w #$0030
    cmp.w #$0010
    beq .right
    cmp.w #$0020
    bne .draw
    dex
    bpl .store
    lda.l !skinCountWord
    dec
    tax
    bra .store
.right:
    inx
    txa
    cmp.l !skinCountWord
    bcc .store
    ldx.w #0
.store:
    txa
    ora.w #$A500
    sta.l !skinPref
    sep #$30
    jsl $9BEF96
    sep #$30
    inc $15
    rep #$30
    jsr SkinIndex
    tax
.draw:
    ; Append a BG3 label to the native file-list transfer.
if !extended
    ; Reuse sixteen BG3 tiles for every caption. A single 256-byte stripe
    ; follows the four tilemap rows, leaving the legacy name font intact.
    txa
    xba
    tax
    lda.w #$807B
    sta.w $114E
    lda.w #$FF00
    sta.w $1150
    ldy.w #0
.caption:
    lda.l SkinTiles+$0100,x
    sta.w $1152,y
    inx
    inx
    iny
    iny
    cpy.w #$0100
    bcc .caption
    lda.w #$1970
else
    txa
    asl #4
    clc
    adc.w #$1970
endif
    sta $04
    lda.w #$D362
    sta.w $10FE
    lda.w #$F362
    sta.w $1112
    lda.w #$1363
    sta.w $1126
    lda.w #$3363
    sta.w $113A
    lda.w #$0F00
    sta.w $1100
    sta.w $1114
    sta.w $1128
    sta.w $113C
    ldx.w #0
    ldy.w #$1960
.tiles:
    tya
    sta.w $1102,x
    clc
    adc.w #8
    sta.w $1116,x
    lda $04
    sta.w $112A,x
    clc
    adc.w #8
    sta.w $113E,x
    inc $04
    iny
    inx
    inx
    cpx.w #16
    bcc .tiles
    ; Show the player even with three empty slots.
    lda.w #$022C
    sta.w $0100
    lda.w #$B382
    sta.w $0980
    lda.w #$3000
    sta.w $0982
    lda.w #$BB82
    sta.w $0984
    lda.w #$7002
    sta.w $0986
    lda.w #$0202
    sta.w $0A80
    sep #$30
    lda.b #$FF
if !extended
    sta.w $1252
else
    sta.w $114E
endif
    ldy.b #2
    lda $F6
    rtl
assert pc() <= $CC8F00
