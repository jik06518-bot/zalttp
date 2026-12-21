; Native file select keeps the original character grid movement and save
; checksum. Store logical Persian IDs in unused name-word values $100–$120.
!nameWord = $7003D9
!blankName = $00A9
!firstPersian = $0100
!lastPersian = $0120
!nameTile = $1A00       ; BG3 name top at $200, bottom 128 tiles later.

org $8CCE06
    jsl UploadFileMenuTiles
org $80E552
    jml UploadKeyboardTiles
org $80937F
    db NameScreenStripes&$FF
org $809388
    db (NameScreenStripes>>8)&$FF
org $809391
    db NameScreenStripes>>16
org $8CDA4D
    jml NavigatePersianKeyboard
org $8EC5B3
    jml LoadNativeName
    nop
    nop
org $8CD168
    jml DrawCopySourceName
    nop
org $8CD2CC
    jml DrawCopyTargetName
org $8CD643
    jml DrawFileName
    nop

org $A0A000
UploadKeyboardTiles:
    rep #$30
    lda.w #KeyboardTiles
    ldx.w #$7B00
    ldy.w #$0A00
    jsr UploadFileGraphics
    sep #$30
    plb
    rtl

UploadFileMenuTiles:
    php
    rep #$30
    lda.w #NameTiles
    ldx.w #$0000        ; BG3 tile $200 wraps to $0000 in the file screens.
    ldy.w #NameTilesEnd-NameTiles
    jsr UploadFileGraphics
    lda.w #FileLabelTiles
    ldx.w #$0800        ; BG3 tile $300.
    ldy.w #FileLabelTilesEnd-FileLabelTiles
    jsr UploadFileGraphics
    lda.w #KeyboardTiles+$0A00
    ldx.w #$0E00        ; Remaining keyboard tiles at $3C0.
    ldy.w #KeyboardTilesEnd-KeyboardTiles-$0A00
    jsr UploadFileGraphics
    lda.w #FileDigitTiles
    ldx.w #$7738
    ldy.w #48
    jsr UploadFileGraphics
    lda.w #FileDigitTiles+48
    ldx.w #$77B8
    ldy.w #48
    jsr UploadFileGraphics
if !redux
    lda.w #SkinTiles
    ldx.w #$7B00
if !extended
    ldy.w #$0100        ; Static L/R prompt, caption streams separately.
else
    ldy.w #SkinTilesEnd-SkinTiles
endif
    jsr UploadFileGraphics
endif
    plp
    jml $1BEF96|!romMirror ; File-picker palette upload.

; A = ROM address, X = VRAM address, Y = length. Force blank is active.
UploadFileGraphics:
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
    lda.b #$C0
    sta.w $4304
    lda.b #1
    sta.w $420B
    rep #$20
    plb
    rts

NavigatePersianKeyboard:
    stz.w $0630           ; Disable horizontal carousel movement.
    stz.w $0631
    lda $F4
    and.b #$0F
    bne .direction
    lda $F0               ; Held buttons repeat after a short delay.
    and.b #$0F
    bne .held
    stz.w $0B13
    bra .draw
.held:
    inc.w $0B13
    ldx.w $0B13
    cpx.b #19
    bcc .draw
    dex
    cpx.b #24
    bcc .draw
    ldx.b #18
    stx.w $0B13
.direction:
    lsr
    bcs .right
    lsr
    bcs .left
    lsr
    bcs .down
    dec.w $0B15
    bra .vertical
.down:
    inc.w $0B15
.vertical:
    lda.w $0B15
    and.b #3
    sta.w $0B15
    bra .draw
.right:
    inc.w $0B10
    bra .horizontal
.left:
    dec.w $0B10
.horizontal:
    lda.w $0B10
    and.b #31
    sta.w $0B10
.draw:
if !full
    jsl NameKeyFocus
else
    lda.w $0B10
    and.b #7
    tax
    lda.l KeyboardCursorX,x
    sta.w $0800
    ldx.w $0B15
    lda.l KeyboardCursorY,x
    sta.w $0801
    lda.b #$29
    sta.w $0802
    lda.b #$0C
    sta.w $0803
    stz.w $0A20
endif
    jml NameButtonInput

KeyboardCursorX:
    db 197,29,53,77,101,125,149,173
KeyboardCursorY:
    db 123,147,171,195

NameButtonInput:
    lda $F4
    bit.b #$10
    bne .submit
    lda $F6
    and.b #$C0          ; Only A and X add characters.
    bne .append
    lda $F4
    bit.b #$80          ; B deletes the previous character.
    bne .delete
    rtl
.submit:
    jml $8CDBB1         ; Original empty-name validation and save routine.
.append:
    sta $0C
    rep #$30
    jsr FindNameEnd
    cpy.w #12
    bcc .room
    sep #$30
    lda.b #$3C
    sta.w $012E
    rtl
.room:
    stx $0E
    sep #$20
    lda $0C
    bit.b #$80
    beq .space
    rep #$20
    lda.w $0B10
    and.w #7
    eor.w #7
    inc
    and.w #7
    sta $00
    lda.w $0B15
    and.w #3
    asl
    asl
    asl
    ora $00
    bra .put
.space:
    cpy.w #0
    bne .allow_space
    sep #$30
    rtl
.allow_space:
    rep #$20
    lda.w #32
.put:
    ora.w #!firstPersian
    ldx $0E
    sta.l !nameWord,x
    iny
    iny
    bra .redraw
.delete:
    rep #$30
    jsr FindNameEnd
    cpy.w #0
    beq .return
    dex
    dex
    dey
    dey
    lda.w #!blankName
    sta.l !nameWord,x
.redraw:
    tya
    lsr
if !full == 0
    cmp.w #6
    bcc .cursor
    dec
.cursor:
endif
    sep #$20
    sta.w $0B12
    lda.b #$2B
    sta.w $012E
    rep #$20
    ldx.w $0200
    jsr ShapeName
if !full
    jsl NamePreview
else
    lda.w #$8461          ; Upper and lower halves at $6184/$61A4.
    sta.w $1002
    lda.w #$1700          ; 12 horizontal tiles per stripe.
    sta.w $1004
    sta.w $1020
    lda.w #$A461
    sta.w $101E
    lda.w #$18A9
    ldx.w #0
.clear:
    sta.w $1006,x
    sta.w $1022,x
    inx
    inx
    cpx.w #24
    bne .clear
    ldx.w #0
    ldy.w #22
.preview:
    lda.l !formsOut,x
    clc
    adc.w #!nameTile
    sta.w $1006,y
    clc
    adc.w #$0080
    sta.w $1022,y
    dey
    dey
    inx
    inx
    cpx.w #12
    bne .preview
    lda.w #$FFFF
    sta.w $103A
endif
    sep #$20
    lda.b #1
    sta $14
.return:
    sep #$30
    rtl

FindNameEnd:
    ldx.w $0200
    ldy.w #0
.scan:
    lda.l !nameWord,x
    cmp.w #!blankName
    beq .end
    inx
    inx
    iny
    iny
    cpy.w #12
    bne .scan
.end:
    rts

DrawFileName:
    jsr CheckPersianSlot
    bcc .stock
    lda.w #$002A
    jsr DrawNameStripe
    jml $8CD662
.stock:
    lda.w #6
    sta $02
    jml $8CD648

DrawCopySourceName:
    jsr CheckPersianSlot
    bcc .stock
    lda.w #$0014
    jsr DrawNameStripe
    jml $8CD187
.stock:
    lda.w #6
    sta $02
    jml $8CD16D

DrawCopyTargetName:
    jsr CheckPersianSlot
    bcc .stock
    iny
    iny
    iny
    iny
    lda.w #$0014
    jsr DrawNameStripe
    jml $8CD2E6
.stock:
    lda.l !nameWord,x
    jml $8CD2D0

CheckPersianSlot:
    lda.l !nameWord,x
    cmp.w #!firstPersian
    bcc .return
    cmp.w #!lastPersian+1
    bcs .not_persian
    sec
    rts
.not_persian:
    clc
.return:
    rts

; A = distance to lower stripe, X = SRAM slot, Y = top stripe offset.
DrawNameStripe:
    pha
    lda $00
    pha
    lda $04
    pha
    jsr ShapeName
    pla
    sta $04
    pla
    sta $00
    pla
    sta $0C
    tya
    clc
    adc.w #10
    tay
    ldx.w #0
.loop:
    lda.l !formsOut,x
    clc
    adc.w #!nameTile
    sta.w $1002,y
    tya
    pha
    clc
    adc $0C
    tay
    lda.l !formsOut,x
    clc
    adc.w #!nameTile+$0080
    sta.w $1002,y
    pla
    tay
    dey
    dey
    inx
    inx
    cpx.w #12
    bne .loop
    rts

; X = SRAM slot offset. Output is six form IDs in logical order, padded
; with zero. Preserve X/Y. Scratch: $00–$0D and six words at !formsOut.
ShapeName:
    phx
    phy
    stx $00
    stz $02               ; Source offset in bytes.
    stz $04               ; Destination offset in bytes.
    stz $08               ; Can the preceding letter join to the left?
    lda.w #0
    ldx.w #10
.clear:
    sta.l !formsOut,x
    dex
    dex
    bpl .clear
.next:
    lda $02
    cmp.w #12
    bcc .read
    jmp .done
.read:
    clc
    adc $00
    tax
    lda.l !nameWord,x
    sec
    sbc.w #!firstPersian
    cmp.w #33
    bcs .done
    sta $0A               ; Logical letter ordinal.
    stz $0C               ; Right-join bit of the next letter.
    lda $02
    cmp.w #10
    beq .select
    lda.l !nameWord+2,x
    sec
    sbc.w #!firstPersian
    cmp.w #33
    bcs .select
    tay
    bne .peek
    lda $0A
    cmp.w #26             ; A lam followed by alef shares a single tile.
    bne .peek
    lda.w #33
    sta $0A
    inc $02
    inc $02
    bra .select
.peek:
    tyx
    lda.l NameClasses,x
    and.w #1
    sta $0C
.select:
    ldx $0A
    lda.l NameClasses,x
    and.w #3
    sta $06
    and $08
    sta $08               ; Connected on the right, bit 0 of form.
    lda $06
    and.w #2
    beq .form
    lda $0C
    asl
    ora $08
    sta $08
.form:
    lda $0A
    asl
    asl
    ora $08
    tax
    lda.l NameForms,x
    and.w #$00FF
    ldx $04
    sta.l !formsOut,x
    lda $06
    lsr
    sta $08               ; The former left-join bit is now the next right bit.
    inc $02
    inc $02
    inc $04
    inc $04
    jmp .next
.done:
    lda $04
    sta.l !nameBytes
    ply
    plx
    rts

; Read the selected SRAM slot for a translated message. For an older
; Latin save, read the six stock tile codes and reverse the visual
; order into the same right-to-left output buffer.
GetNameSlot:
    lda.l $701FFE
    cmp.w #4
    beq .slot2
    cmp.w #6
    beq .slot3
    ldx.w #0
    rts
.slot3:
    ldx.w #$0A00
    rts
.slot2:
    ldx.w #$0500
    rts

; The stock English font cannot render the Persian atlas. Give still
; untranslated dialogue a length-preserving Latin approximation.
LoadNativeName:
    rep #$30
    jsr GetNameSlot
    jsr CheckPersianSlot
    bcc .stock
    inc.w $1CDD
    stx $00
    stz $02
    ldy.w $1CD9
.next:
    lda $00
    clc
    adc $02
    tax
    lda.l !nameWord,x
    sec
    sbc.w #!firstPersian
    cmp.w #33
    bcs .done
    tax
    lda.l NameRomanization,x
    and.w #$00FF
    tyx
    sep #$20
    sta.l $7F1200,x
    rep #$20
    iny
    inc $02
    inc $02
    lda $02
    cmp.w #12
    bcc .next
.done:
    sty.w $1CD9
    sep #$20
    jml $8EC638
.stock:
    lda.l $701FFE
    jml $8EC5B9

PrepareDialogueName:
    jsr GetNameSlot
    lda.l !nameWord,x
    cmp.w #!firstPersian
    bcc .legacy
    cmp.w #!lastPersian+1
    bcs .legacy
    jmp ShapeName
.legacy:
    stx $00
    ldx.w #10
    lda.w #0
.clear:
    sta.l !formsOut,x
    dex
    dex
    bpl .clear
    lda.w #10
    sta $02
    stz $04
    lda.w #0
    sta.l !nameBytes
.trim:
    lda $02
    clc
    adc $00
    tax
    lda.l !nameWord,x
    cmp.w #!blankName
    bne .decode
    dec $02
    dec $02
    bpl .trim
    rts
.read_next:
    lda $02
    clc
    adc $00
    tax
    lda.l !nameWord,x
.decode:
    and.w #$00FF
    pha
    and.w #$000F
    sta $06
    pla
    lsr
    and.w #$00F0
    ora $06
    cmp.w #$0076
    bcc .special
    sec
    sbc.w #$0042
    bra .glyph
.special:
    cmp.w #$005F
    beq .upper_i
    cmp.w #$0060
    beq .lower_i
    cmp.w #$0061
    bne .glyph
    lda.w #$003E
    bra .glyph
.upper_i:
    lda.w #8
    bra .glyph
.lower_i:
    lda.w #$22
.glyph:
    cmp.w #$005F
    bcc .append
    lda.w #$0059
.append:
    ora.w #$0100
    ldx $04
    sta.l !formsOut,x
    inc $04
    inc $04
    lda $04
    sta.l !nameBytes
    dec $02
    dec $02
    bpl .read_next
    rts

NameRomanization:
    db 0,1,15,19,18,9,2,7,10,3,25,17,25,25,18,18
    db 18,25,19,25,0,6,5,16,10,6,11,12,13,21,7,24,$59
NameClasses:
    incbin "name_classes.bin"
NameForms:
    incbin "name_forms.bin"
assert pc() <= $A0C000
org $A0C000
NameDialogueTiles:
    incbin "name_dialogue_tiles.bin"

org $C08000
NameTiles:
    incbin "name_tiles.bin"
NameTilesEnd:
KeyboardTiles:
    incbin "keyboard_tiles.bin"
KeyboardTilesEnd:
FileLabelTiles:
    incbin "file_tiles.bin"
FileLabelTilesEnd:
FileDigitTiles:
    incbin "file_digits.bin"
NameScreenStripes:
    incbin "name_screen.bin"
assert pc() <= $C0B000
if !redux
org $C0C000
SkinTiles:
    incbin "skin_tiles.bin"
SkinTilesEnd:
assert pc() <= $C0D400  ; L/R prompt and 19 streamed captions
endif
