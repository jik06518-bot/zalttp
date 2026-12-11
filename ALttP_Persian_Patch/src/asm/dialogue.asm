lorom

!formsOut = $7F11E0
!nameBytes = $7F11EC
!dialogueGlass = $7F11EE
!columnInk = $7F11F0
!glassMathTable = $7F11C0
!glassSubTable = $7F11D0
!glassColor = $00FF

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

org $808220
    jml InstallDialogueColorMath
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
    lda.l !dialogueGlass
    and.w #1
    beq .clear
    lda.w #!glassColor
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
    lda.l !columnInk
    and.w #$FF00
    beq .silent
    sep #$20
    lda.w $012F
    bne .voice_done
    lda.b #$0C            ; The stock VWF character sound.
    sta.w $012F
.voice_done:
    rep #$20
.silent:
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
    lda.w #0
    sta.l !columnInk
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
    beq .mask
    lda.w #!glassColor
.mask:
    sta $08
.loop:
    lda [$00],y
    pha
    ora.l !columnInk
    sta.l !columnInk
    lda $01,s
    xba
    eor.w #$00FF
    and $08
    ora $01,s           ; Preserve both ink planes of the source tile.
    sta.l $7F0000,x
    pla
    inx
    inx
    iny
    iny
    txa
    and.w #15
    bne .loop
    rts

; The window is a solid BG3 color. The NMI blends it with the scene
; on scanlines where the native PPU color math is available.
InitializeDialogueGlass:
    phb
    lda.b #$7F
    pha
    plb
    lda.b #0
    sta.l !dialogueGlass
    lda.l $001CD4
    cmp.b #2            ; Native window type 2 intentionally has no border.
    bcs .clear
    jsr DialogueGlassAvailable
    bcc .clear
    lda.b #1
    sta.l !dialogueGlass
    rep #$30
    ldx.w #$07EE
    lda.w #!glassColor
.fill:
    sta.w $0000,x
    dex
    dex
    bpl .fill
    jml $8ED223
.clear:
    rep #$30
    ldx.w #$07EE
    lda.w #0
    bra .fill

ScrollDialogueGlass:
    lda.l !dialogueGlass
    and.w #1
    beq .start
    lda.w #!glassColor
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

; Check the game's color math before filling the box and before applying
; the effect. When native lighting uses the compositor, keep the game's
; clear interior and preserve its palette and screen layers.
DialogueGlassAvailable:
    lda $10
    cmp.b #$0E
    bne .unavailable
    lda $11
    cmp.b #2
    beq .message
    cmp.b #$0B
    bne .unavailable
.message:
    lda $9B
    and.b #$30
    bne .unavailable
    lda $99
    and.b #$F0
    bne .unavailable
    lda $9A
    and.b #$3F
    beq .available
    lda $99
    and.b #2
    beq .fixed
    lda $1D
    and.b #$1F
    bne .unavailable
.fixed:
    lda $9C
    ora $9D
    ora $9E
    and.b #$1F
    bne .unavailable
.available:
    lda $EA
    ora $EB
    bne .unavailable
    lda.l $001CD3
    cmp.b #$61
    beq .top
    cmp.b #$62
    bne .unavailable
    lda.b #88
    sec
    rts
.top:
    lda.b #16
    sec
    rts
.unavailable:
    clc
    rts

; Run after the stock PPU register flush. Two unused HDMA channels
; temporarily put the gameplay layers on the subscreen and enable
; half-add for BG3 in the band occupied by the dialogue interior.
InstallDialogueColorMath:
    lda.l !dialogueGlass
    beq .stock
    jsr DialogueGlassAvailable  ; A contains the scanlines before the panel, less 64.
    bcc .stock
    sta.l !glassMathTable+3
    sta.l !glassSubTable+2
    jmp ConfigureDialogueHdma
.stock:
    lda $9B
    sta.w $420C
    jml $808225

ConfigureDialogueHdma:
    lda.b #64
    sta.l !glassMathTable
    sta.l !glassSubTable
    sta.l !glassMathTable+9
    sta.l !glassSubTable+6
    lda.b #48
    sta.l !glassMathTable+6
    sta.l !glassSubTable+4
    lda $99
    sta.l !glassMathTable+1
    sta.l !glassMathTable+4
    sta.l !glassMathTable+10
    lda $9A
    sta.l !glassMathTable+2
    sta.l !glassMathTable+5
    sta.l !glassMathTable+11
    lda.b #$02
    sta.l !glassMathTable+7
    lda.b #$44
    sta.l !glassMathTable+8
    lda $1D
    sta.l !glassSubTable+1
    sta.l !glassSubTable+3
    sta.l !glassSubTable+7
    lda $1C
    and.b #$13
    sta.l !glassSubTable+5
    lda.b #0
    sta.l !glassMathTable+12
    sta.l !glassSubTable+8

    rep #$20
    lda.w #$2D00         ; Channel 4: TS, one register.
    sta.w $4340
    lda.w #!glassSubTable
    sta.w $4342
    lda.w #$3001         ; Channel 5: CGWSEL and CGADSUB.
    sta.w $4350
    lda.w #!glassMathTable
    sta.w $4352
    sep #$20
    lda.b #$7F
    sta.w $4344
    sta.w $4354
    lda $9B
    ora.b #$30
    sta.w $420C
    jml $808225

LineOffsets:
    dw $0000,$02A0,$0540

assert pc() <= $A08800
org $A08800
DialogueTable:
    incbin "table.bin"

incsrc "hud.asm"
incsrc "names.asm"
incsrc "menus.asm"
incsrc "screens.asm"
