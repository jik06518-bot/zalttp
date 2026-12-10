lorom

; Verified hook sites in the headerless USA 1.0 image.
org $8EC4E2
    jml LoadMessage
    nop
org $8EC984
    jml DispatchMessage
    nop
org $8ECAB8
    jml DrawMessage
    nop

org $A08000

; A and X are 16-bit. For a translated dialogue ID, return its record
; address in A, and the index into the 4-byte pointer table in X.
; Zero is an untranslated ID. Keep the table in the code bank.
FindMessage:
    lda.w $1CF0
    cmp.w #397
    bcs .missing
    asl
    asl
    tax
    lda.l DialogueTable,x
    rts
.missing:
    lda.w #0
    rts

LoadMessage:
    rep #$30
    jsr FindMessage
    beq .original
    sta $04
    lda.l DialogueTable+2,x
    sta $06
    lda [$04]            ; First word in the record points at its script.
    sta $04
    jml $8EC4F8         ; Continue through the stock command preprocessor.
.original:
    lda.w $1CF0
    jml $8EC4E7

DispatchMessage:
    rep #$30
    jsr FindMessage
    beq .original
    jml $8EC9DD         ; Skip Latin wrapping, retain the command dispatcher.
.original:
    lda.w $1CDD
    jml $8EC989

DrawMessage:
    rep #$30
    jsr FindMessage
    bne .translated
    sep #$20
    ldx.w $1CD9
    jml $8ECABD

.translated:
    sta $00
    lda.l DialogueTable+2,x
    sta $02

    ldx.w $1CD9
    lda.l $7F1200,x
    and.w #$00FF
    asl
    inc
    inc
    tay
    lda [$00],y          ; Read this token's per-message line pointer.
    sta $00
    lda [$00]            ; Leftmost occupied column, expressed in bytes.
    sta $04

    ldx.w $0722
    lda.l LineOffsets,x
    sta $06
    lda.w $0724
    bne .draw_column

    ; Reset this line once. Some scripts explicitly reuse an occupied row.
    lda.w #$0150
    sta.w $0724          ; Next column starts just to the left of this offset.
    ldx $06
    ldy.w #$02A0
    lda.w #0
.clear:
    sta.l $7F0000,x
    inx
    inx
    dey
    dey
    bne .clear

.draw_column:
    lda.w $0724
    sec
    sbc.w #16
    sta.w $0724
    sec
    sbc $04
    asl                  ; Each column contains two interleaved tiles.
    inc
    inc
    tay
    lda.w $0724
    clc
    adc $06
    tax
    phx
    jsr CopyTile
    pla
    clc
    adc.w #$0150
    tax
    jsr CopyTile

    lda.w $0724
    cmp $04
    beq .complete
    lda.w $1CD6
    and.w #$00FF
    beq .draw_column     ; Speed zero displays the entire line in this frame.
    bra .delay

.complete:
    stz.w $0720
    stz.w $0724
    inc.w $1CD9          ; Leave the token active until the last column.
.delay:
    sep #$30
    jml $8ECAD8

CopyTile:
    lda.w #8
    sta $08
.loop:
    lda [$00],y
    sta.l $7F0000,x
    inx
    inx
    iny
    iny
    dec $08
    bne .loop
    rts

LineOffsets:
    dw $0000,$02A0,$0540

org $A08800
DialogueTable:
    incbin "table.bin"

incsrc "hud.asm"
