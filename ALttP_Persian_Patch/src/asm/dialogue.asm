lorom

!formsOut = $7F11E0
!nameBytes = $7F11EC
!dialogueGlass = $7F11EE
!glassScratch = $7F11F0
!glassEven = $00EE
!glassOdd = $00BB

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

org $8ED1F9
    jml InitializeDialogueGlass
org $8ED03C
    jml ScrollDialogueGlass
org $8ED387
    dw $39FE             ; The last interior frame column uses the extra tile.
org $808D03
    dw $07F0             ; Upload one tile beyond the 126 text tiles.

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
    jsr PrepareDialogueName
    jsr FindMessage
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
    ldy.w #2
    lda [$00],y
    sta $0A
    stz $0E
    bmi .padding_done
    lda.l !nameBytes
    bne .has_name_width
    lda.w #2             ; Keep one blank cell if the slot has no name.
.has_name_width:
    eor.w #$FFFF
    sec
    adc.w #12
    asl
    asl
    asl
    sta $0E              ; Empty columns in the reserved name field.
.padding_done:
    lda $04
    clc
    adc $0E
    sta $0C              ; Leftmost destination column after closing the gap.

    ldx.w $0722
    lda.l LineOffsets,x
    sta $06
    lda.w $0724
    beq .clear_row
    jmp .draw_column
.clear_row:

    ; Reset this line once. Some scripts explicitly reuse an occupied row.
    lda.w #$0150
    sta.w $0724          ; Next column starts just to the left of this offset.
    ldx $06
    ldy.w #$02A0
    stz $08
    lda.l !dialogueGlass
    and.w #1
    beq .clear
    lda.w #!glassEven^!glassOdd
    sta $08
    lda.w #!glassEven
.clear:
    sta.l $7F0000,x
    eor $08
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
    lda $0A
    bpl .name_field
    jmp .static
.name_field:
    sec
    sbc.w $0724
    bcc .static
    pha
    clc
    adc $0E
    cmp.w #96
    bcs .suffix
    pla
    lsr
    lsr
    lsr
    tax
    lda.l !formsOut,x
    jsr CopyDynamicColumn
    bra .column_done

.suffix:
    pla
    lda.w $0724
    sec
    sbc $0E
    bra .offset
.static:
    lda.w $0724
.offset:
    pha
    lsr
    lsr
    lsr
    lsr
    clc
    adc.w #4
    tay
    lda [$00],y
    and.w #$00FF
    cmp.w #4
    bcs .bitmap
    sta $08
    and.w #1
    beq .low_digit
    ; The original selector addresses a packed BCD nibble, odd = high.
    lda $08
    lsr
    tax
    lda.w $1CF2,x
    lsr
    lsr
    lsr
    lsr
    bra .digit
.low_digit:
    lda $08
    lsr
    tax
    lda.w $1CF2,x
.digit:
    and.w #15
    cmp.w #10
    bcc .valid_digit
    lda.w #0
.valid_digit:
    clc
    adc.w #$0170
    tax
    pla
    txa
    jsr CopyDynamicColumn
    bra .column_done
.bitmap:
    pla
    sec
    sbc $04
    asl                  ; Each column contains two interleaved tiles.
    clc
    adc.w #26
    tay
    jsr CopyColumn
.column_done:
    lda.w $0724
    cmp $0C
    beq .complete
    lda.w $1CD6
    and.w #$00FF
    bne .delay
    jmp .draw_column      ; Speed zero displays the entire line in this frame.

.complete:
    stz.w $0720
    stz.w $0724
    inc.w $1CD9          ; Leave the token active until the last column.
.delay:
    sep #$30
    jml $8ECAD8

CopyDynamicColumn:
    asl
    asl
    asl
    asl
    asl
    tay
    lda $00
    pha
    lda $02
    pha
    lda.w #NameDialogueTiles
    sta $00
    lda.w #NameDialogueTiles>>16
    sta $02
    jsr CopyColumn
    pla
    sta $02
    pla
    sta $00
    rts


CopyColumn:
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
    jmp CopyTile

CopyTile:
    lda.l !dialogueGlass
    and.w #1
    bne .glass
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

.glass:
    lda.w #4
    sta $08
.pair:
    lda [$00],y
    sta.l !glassScratch               ; Hold glyph bits while masking the tint.
    xba
    eor.w #$00FF
    and.w #!glassEven
    ora.l !glassScratch
    sta.l $7F0000,x
    inx
    inx
    iny
    iny
    lda [$00],y
    sta.l !glassScratch
    xba
    eor.w #$00FF
    and.w #!glassOdd
    ora.l !glassScratch
    sta.l $7F0000,x
    inx
    inx
    iny
    iny
    dec $08
    bne .pair
    rts

; Use the dialogue's existing BG3 palette and priority. A sparse pattern
; of clear pixels shows the scene through the tint without changing the
; scene's PPU color math or the lantern's window registers.
InitializeDialogueGlass:
    phb
    lda.b #$7F
    pha
    plb
    lda.b #0
    sta.l !dialogueGlass
    lda.l $000010
    cmp.b #$0E           ; Gameplay messaging, including the save prompt.
    bne .clear
    lda.l $001CD4
    cmp.b #2             ; Leave intentionally unframed text unframed.
    bcs .clear
    lda.b #1
    sta.l !dialogueGlass
    rep #$30
    ldx.w #$07EC
.fill:
    lda.w #!glassEven
    sta.w $0000,x
    lda.w #!glassOdd
    sta.w $0002,x
    dex
    dex
    dex
    dex
    bpl .fill
    jml $8ED223
.clear:
    rep #$30
    stz.w $07E0
    stz.w $07E2
    stz.w $07E4
    stz.w $07E6
    stz.w $07E8
    stz.w $07EA
    stz.w $07EC
    stz.w $07EE
    jml $8ED200         ; Native zero fill and message bookkeeping.

ScrollDialogueGlass:
    lda.l !dialogueGlass
    and.w #1
    bne .tint
    lda.w #0
    bra .start
.tint:
    lda.l $001CDF
    and.w #1
    beq .even
    lda.w #!glassOdd
    bra .start
.even:
    lda.w #!glassEven
.start:
    ldx.w #$07DE
.row:
    sta.w $0000,x
    pha
    txa
    sec
    sbc.w #16
    tax
    pla
    cpx.w #$068E
    bne .row
    jml $8ED07B

LineOffsets:
    dw $0000,$02A0,$0540

org $A08800
DialogueTable:
    incbin "table.bin"

incsrc "hud.asm"
incsrc "names.asm"
incsrc "menus.asm"
incsrc "screens.asm"
