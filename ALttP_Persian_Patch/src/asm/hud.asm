; Replace only the BG3 LIFE lettering after the stock 0x6B graphics
; upload. Then continue with the last stock upload at its normal VRAM
; destination. LoadDefaultGraphics runs while the screen is blanked.
org $80E334
    jml UploadLifeLabel
    nop

org $A09000
UploadLifeLabel:
    php
    rep #$30
    pha
    phx
    lda.w #$7558         ; VRAM word address for BG3 tile $AB.
    sta.w $2116
    ldx.w #0
.copy:
    lda.l LifeLabel,x
    sta.w $2118
    inx
    inx
    cpx.w #32
    bne .copy
    jsl UploadPersianCounters
    rep #$30
    lda.w #$7800         ; Next stock decompression destination.
    sta.w $2116
    plx
    pla
    plp
    ldy.b #$69
    pea.w $E338          ; Stock upload's RTS resumes at PLB / RTL.
    jml $80E33B

LifeLabel:
    incbin "hud.bin"
