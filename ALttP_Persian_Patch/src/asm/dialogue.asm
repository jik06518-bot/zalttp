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
    beq .original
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

    ldx.w $0722
    lda.l LineOffsets,x
    tax
    ldy.w #0
.copy:
    lda [$00],y
    sta.l $7F0000,x
    inx
    inx
    iny
    iny
    cpy.w #$02A0         ; 21 × 2 tiles × 16 bytes.
    bne .copy
    stz.w $0720
    inc.w $1CD9
    sep #$30
    jml $8ECAD8         ; Restore typewriter delay and return in the stock bank.
.original:
    sep #$20
    ldx.w $1CD9
    jml $8ECABD

LineOffsets:
    dw $0000,$02A0,$0540

org $A08800
DialogueTable:
    incbin "table.bin"

incsrc "hud.asm"
