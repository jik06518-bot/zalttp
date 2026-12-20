; Load the Persian HUD lettering, digits and symbols around the native
; graphics transfers. LoadDefaultGraphics runs during forced blank.
org $80E334
    jml UploadLifeLabel
    nop

; Use the main HUD digits for the transient floor and Super Bomb counters.
org $8AFCE0
    dw $2491,$2492,$2493,$2494,$2495,$2496,$2497,$2498,$2499,$2490,$007F
    dw $007F,$007F,$007F,$007F,$007F,$007F,$007F,$007F,$007F,$007F,$007F
org $8AFD25
    jsl DrawFloorNumberBackground
    nop #20
org $8AFD3E
    dw $0002           ; Use the same right-hand cell for every floor number.
org $8AFD70
    nop #2             ; The basement branch already has the right-hand index.

if !redux == 0
org $8DFC18
    dw $2491
org $8DFC1F
    dw $257F           ; One readable fraction across the original three cells.
org $8DFC26
    dw $2492
else
; Redux moves hearts to the left and gives the magic meter a blue
; upgrade. Add the Persian labels beside those native indicators.
org $8DFE79
    dw $257C,$257D
org $8DFC50
    jsl DrawReduxMagicFraction
; The death sequence uploads through $7BFF. Leave the last four BG3
; tiles ($17C–$17F) intact while the HUD is still on screen.
org $809057
    dw $07C0
endif

org $89F461
    jsl LoadPersianGameOverArt
org $88F5FC
    db $F0             ; Hide the old lower 8×8 sprite in each column.
org $88F618
    db 2               ; Draw the upper sprite as a full 16×16 tile pair.

org $89F680
    db $EB             ; Place the fairy beside the right-aligned options.
org $89F699
    db $38

org $A09000
UploadLifeLabel:
    php
    rep #$30
    pha
    phx
if !redux == 0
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
endif
    jsl UploadPersianCounters
    rep #$30
    lda.w #$7800         ; Next stock decompression destination.
    sta.w $2116
    plx
    pla
    plp
    ldy.b #$69
    phk
    pea.w .last_upload-1
    pea.w $E339         ; The stock RTS reaches the RTL just past PLB.
    jml $80E33B
.last_upload:
    jsl UploadPersianHudSymbols
    plb
    rtl

if !redux
DrawReduxMagicFraction:
    lda.l $7EF37B
    and.w #$00FF
    beq .done
    lda.w #$2491
    sta.l $7EC79C
    lda.w #$257F
    sta.l $7EC79E
    lda.w #$2492
    sta.l $7EC7A0
.done:
    rtl
endif

; The floor handler updates the same tiles when the counter expires.
; Fill its empty cells, and show a minus only on basement floors.
DrawFloorNumberBackground:
    lda.w #$007F
    sta.l $7EC7F4
    sta.l $7EC832
    sta.l $7EC834
    lda.w $00A4
    and.w #$0080
    beq .above
    lda.w #$257E
    bra .left
.above:
    lda.w #$007F
.left:
    sta.l $7EC7F2
    rtl

LoadPersianGameOverArt:
    jsl $00E3FA|!romMirror
    php
    rep #$30
    pha
    phx
    ldx.w #0
.copy:
    lda.l GameOverArt,x
    sta.l $7F1000,x     ; The native half-slot NMI uploads all 32 tiles.
    inx
    inx
    cpx.w #GameOverArtEnd-GameOverArt
    bcc .copy
    plx
    pla
    plp
    rtl

if !redux == 0
LifeLabel:
    incbin "hud.bin"
endif
GameOverArt:
    incbin "game_over_tiles.bin"
GameOverArtEnd:
assert pc() <= $A0A000
